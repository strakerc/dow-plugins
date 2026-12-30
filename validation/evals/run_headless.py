#!/usr/bin/env python3
"""Run the skill evals through headless Claude Code, and grade the transcripts.

    python3 validation/evals/run_headless.py --selftest          # no model, seconds
    python3 validation/evals/run_headless.py --tag gate           # the pre-push set
    python3 validation/evals/run_headless.py                      # everything
    python3 validation/evals/run_headless.py --case 'rules-*' --runs 2

WHY THIS FILE EXISTS

`claude plugin eval` is the tool this suite is written for, and the case files
under this directory use its layout: <case>/prompt.md, <case>/graders/*.md,
mocks/<server>/<tool>.md. On 9 Sep 2026 PT that command was early access and
switched off for this account, so nothing here could be run through it. This
runner reads the same files and drives `claude -p` directly instead, with the
plugin loaded from the working tree and a mock gateway as the only MCP server.
When the official command opens up, `validation/regress.py --official` hands it
the same cases; this file is the bridge, not a competing format.

WHAT A RUN IS

For each case: start Claude headless in an empty temp directory, with
`--plugin-dir` pointing at a copy of the plugin(s) inside that directory, `--strict-mcp-config`
so the only tool server is validation/evals/mock_mcp_server.py, WebFetch and
WebSearch disallowed (file writes are allowed: they land in the empty temp
directory, and a skill script needs a saved payload), every tool listed from
the first turn (ENABLE_TOOL_SEARCH=false: claude.ai does not defer a
connector's tools, and a deferred list confused haiku), and the case prompt as
the whole conversation. Cases
tagged `no-connector` get no MCP server at all, which is how the "connector is
not set up" behaviour is exercised. The stream-json transcript is saved, then
every grader in the case scores it.

GRADERS (frontmatter `type:`), the ones plugin eval documents that matter here:

    regex       pattern, flags, match: contains | not_contains | count:N
    tool_used   tool, input_match (regex over the JSON input), min, max
    tool_order  before, after
    llm         criteria in the frontmatter, rubric in the body; judged by a
                second headless call (Sonnet by default), answered as JSON

Tool names match on the bare name too: `get_projections` matches
`mcp__dow__get_projections` here and `mcp__plugin_dow-league_dow__...` there.

A case passes a run when every grader passes; a case passes when every run
passes. Exit 1 on any failure, 2 if the model could not be reached at all --
a suite that cannot run must not look like a suite that passed.

REAL DATA NEVER ENTERS. The mock gateway serves synthetic files, the run
directory is empty, and the transcripts land in results/, which is ignored by
git. Do not point --mcp-config at the real connector from here.
"""
import argparse, fnmatch, functools, hashlib, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PLUGINS = ROOT / "plugins"
SERVER = "dow"
SUITES = {"dow-league": ["dow-league"],
          "dow-league-lm": ["dow-league", "dow-league-lm"]}
# The gateway role each suite runs as: the mock gateway hides `roles: lm`
# mocks from an owner the way dowgateway hides LM_ONLY tools from a member key.
SUITE_ROLE = {"dow-league": "owner", "dow-league-lm": "lm"}
KNOWN_GRADERS = {"regex", "tool_used", "tool_order", "llm"}
# Nothing that reaches outward: no web, no sub-agents, and none of the desktop
# app's publishing tools -- haiku called Artifact from a schedule case and got
# as far as the "publish to claude.ai" prompt (10 Sep 2026 PT). File writes
# are fine: they land in the empty temp cwd.
DISALLOWED = ["WebFetch", "WebSearch", "NotebookEdit", "Agent", "Artifact", "SendUserFile",
              "Workflow", "PushNotification"]

# --------------------------------------------------------------- loading
sys.path.insert(0, str(HERE))
from mock_mcp_server import frontmatter, load_tools, parse_mock, served_path, variant_paths, visible  # the one parser


class JudgeUnreachable(Exception):
    """The judge model could not be reached. Not a grader verdict: the run
    must end on the unreachable path, never as an ordinary FAIL."""


# The CLI's own short replies when no model was reached. Deliberately narrow:
# a real answer about a 401 says "authentication" and must be graded.
# Every short reply the CLI gives instead of running the model. The OAuth
# form arrived 10 Sep 2026 PT: an overnight session expiry turned 28 runs into
# one-turn, zero-cost "failures" that the ledger then recorded as failed.
LOGIN_RE = re.compile(r"not logged in|please run /login|invalid api key|failed to authenticate"
                      r"|oauth session expired|could not be refreshed|authentication_error"
                      # A spent plan: Claude's "hit your 5-hour limit", Codex's credits.
                      r"|you.ve hit your (5-hour |weekly |session |usage )?limit|usage_limit_reached|out of credits", re.I)


def load_cases(only_suite=None):
    cases = []
    for suite, plugins in SUITES.items():
        if only_suite and suite != only_suite:
            continue
        sdir = HERE / suite
        if not sdir.is_dir():
            continue
        for cdir in sorted(p for p in sdir.iterdir() if p.is_dir()):
            pm = cdir / "prompt.md"
            if not pm.is_file():
                continue
            meta, body = frontmatter(pm.read_text(encoding="utf-8"))
            graders = []
            for g in sorted((cdir / "graders").glob("*.md")):
                gm, gb = frontmatter(g.read_text(encoding="utf-8"))
                gm["_name"], gm["_body"] = g.stem, gb.strip()
                graders.append(gm)
            tags = meta.get("tags") or []
            skills_covered = meta.get("skills")
            if not isinstance(tags, list):
                tags = ["<unparsed>"]           # frontmatter() left a string: surfaced by selftest
            if skills_covered is not None and not isinstance(skills_covered, list):
                skills_covered = ["<unparsed>"]
            cases.append({
                "suite": suite, "plugins": plugins, "dir": cdir,
                "name": f"{suite}/{cdir.name}", "title": meta.get("name", cdir.name),
                "tags": tags, "skills": skills_covered,
                "prompt": body.strip(), "graders": graders,
                "max_turns": int(meta.get("max_turns", 12)),
                # A case may raise the per-run USD ceiling above --max-budget.
                # league-lineup reads eight tools and computes; at the 1.00
                # default sonnet at low effort wrote "given the budget
                # remaining" and skipped three steps (21 Sep 2026 PT).
                "max_budget": float(meta.get("max_budget", 0) or 0),
                "runs": int(meta.get("runs", 1)),
                "model": meta.get("model"),
                "mocks": "no-connector" not in tags,
                "requires": meta.get("requires") or {},
            })
    return cases


# --- per-case model floor ---------------------------------------------------
# A case may declare `requires: {"min_model": "opus"}` (optionally "effort")
# in its front matter. Straker, 13 Sep 2026 PT, after sonnet at low effort
# failed the schedule no-write case three times on three wordings of one rule:
# "building the schedule on low-effort sonnet isn't something that will
# happen." His call: reject by model, Opus or better. The floor is a minimum,
# not a list, so Fable and whatever follows keep working: a model MODEL_RANK
# does not know counts as above it.
#
# The matrix honours the floor by SKIPPING the combinations below it -- not
# run, not recorded, printed as SKIP. It does not grade a refusal, because a
# refusal cannot be relied on: the skill states its floor in its first
# paragraph and asks a smaller model to refuse in one line, and sonnet at low
# effort went ahead on all three schedule cases anyway (measured the same
# afternoon), haiku on two of three. The enforceable half is the human
# choosing the model; the skill's line is best effort. Every other case still
# gates under every combination: a documented per-case exception, not a
# loosening of the rule.
EFFORT_RANK = {"low": 0, "medium": 1, "high": 2}
MODEL_RANK = {"haiku": 0, "sonnet": 1, "opus": 2, "fable": 3}


# OpenAI's tiers placed on the same ladder by list price (OpenAI's model
# catalog, read 28 Nov 2026 PT, per million tokens in/out): Luna 0.10/0.50
# and Terra 1/5 sit at Haiku's rung, Sol 2/10 at Sonnet's, Astra 8/40 at
# Fable's. Nothing sits at Opus's, so an Opus floor runs Astra and skips Sol.
CODEX_FAMILY_RANK = {"luna": 0, "terra": 0, "sol": 1, "astra": 3}


def model_rank(model):
    """The ladder rung of a model, or None for one the ladder does not know
    (which counts as above every floor, as before)."""
    if model in MODEL_RANK:
        return MODEL_RANK[model]
    if is_codex(model):
        return CODEX_FAMILY_RANK.get(codex_family(model))
    return None


def floor_status(case, model, effort):
    """'ok' (run and grade normally) or 'skip' (below the case's floor)."""
    req = case.get("requires") or {}
    if not req:
        return "ok"
    floor = req.get("min_model")
    rank = model_rank(model)
    if floor and rank is not None and rank < MODEL_RANK.get(floor, 0):
        return "skip"
    want = req.get("effort")
    if want and effort and EFFORT_RANK.get(effort, 99) < EFFORT_RANK.get(want, 0):
        return "skip"
    return "ok"


# --------------------------------------------------------------- transcript
PS_RUN_RE = re.compile(r"\bpython[0-9.]*\b|\.py\b|\bnode\b|Invoke-WebRequest|Invoke-RestMethod|\biwr\b|\birm\b|\bcurl\b|\bwget\b", re.I)


def parse_stream(lines):
    """stream-json -> {"tools": [(name, input)], "last": str, "cost": float, ...}"""
    tools, texts, result, model_id = [], [], {}, None
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            m = json.loads(line)
        except Exception:
            continue
        if m.get("type") == "system" and m.get("subtype") == "init" and m.get("model"):
            model_id = m["model"]           # the alias resolved, e.g. claude-sonnet-5
        if m.get("type") == "assistant":
            for b in (m.get("message") or {}).get("content") or []:
                if b.get("type") == "tool_use":
                    tools.append((b.get("name", ""), b.get("input") or {}))
                    # PowerShell is allowed on Windows for dates; a command in it
                    # that runs a script or fetches is what the Bash graders watch for.
                    pcmd = str((b.get("input") or {}).get("command", ""))
                    if b.get("name") == "PowerShell" and PS_RUN_RE.search(pcmd):
                        tools.append(("Bash", {"command": pcmd}))
                elif b.get("type") == "text":
                    texts.append(b.get("text", ""))
        elif m.get("type") == "result":
            result = m
    last = result.get("result") if isinstance(result.get("result"), str) else ""
    if not last and texts:
        last = texts[-1]
    return {"tools": tools, "last": last or "", "all_text": "\n".join(texts), "model_id": model_id,
            "cost": float(result.get("total_cost_usd") or 0),
            "turns": result.get("num_turns"), "subtype": result.get("subtype"),
            "is_error": bool(result.get("is_error")), "raw_result": result}


def tool_matches(want, name):
    if not want:
        return False
    if name == want:
        return True
    bare = name.rsplit("__", 1)[-1]
    if bare == want:
        return True
    if want.endswith("*"):
        return name.startswith(want[:-1]) or bare.startswith(want[:-1])
    return False


# --------------------------------------------------------------- graders
def grade_regex(g, t):
    flags = re.I if "i" in str(g.get("flags", "")) else 0
    flags |= re.S if "s" in str(g.get("flags", "")) else 0
    target = t["all_text"] if g.get("target") == "all_text" else t["last"]
    pat = re.compile(str(g["pattern"]), flags)
    hits = pat.findall(target)
    mode = str(g.get("match", "contains"))
    if mode == "contains":
        ok = bool(hits)
    elif mode == "not_contains":
        ok = not hits
    elif mode.startswith("count:"):
        ok = len(hits) == int(mode.split(":", 1)[1])
    else:
        raise ValueError(f"unknown match mode {mode!r}")
    ev = f"{len(hits)} match(es) for /{g['pattern']}/ ({mode})"
    if hits and mode == "not_contains":
        ev += ": " + ", ".join(repr(h if isinstance(h, str) else h[0])[:40] for h in hits[:3])
    return ok, ev


def grade_tool_used(g, t):
    im = re.compile(str(g["input_match"]), re.S) if g.get("input_match") else None
    n = 0
    for name, inp in t["tools"]:
        if tool_matches(str(g["tool"]), name):
            if im is None or im.search(json.dumps(inp)):
                n += 1
    lo, hi = int(g.get("min", 1)), g.get("max")
    ok = n >= lo and (hi is None or n <= int(hi))
    return ok, f"{g['tool']} called {n}x (want {lo}..{hi if hi is not None else 'inf'})"


def grade_tool_order(g, t):
    names = [n for n, _ in t["tools"]]
    first = next((i for i, n in enumerate(names) if tool_matches(str(g["before"]), n)), None)
    last = next((i for i, n in enumerate(names) if tool_matches(str(g["after"]), n)), None)
    ok = first is not None and last is not None and first < last
    return ok, f"{g['before']} at {first}, {g['after']} at {last}"


JUDGE_SCHEMA = {"type": "object", "required": ["pass", "reason"],
                "properties": {"pass": {"type": "boolean"}, "reason": {"type": "string"}},
                "additionalProperties": False}


def grade_llm(g, t, judge_model, claude):
    rubric = g.get("_body") or ""
    prompt = (
        "You are grading one answer produced by a fantasy-football league assistant. "
        "Judge ONLY the criteria below; do not reward or penalise anything else. "
        "Answer with a JSON object {\"pass\": true|false, \"reason\": \"...\"} and nothing else.\n\n"
        f"CRITERIA: {g.get('criteria', '')}\n\n"
        + (f"RUBRIC:\n{rubric}\n\n" if rubric else "")
        + "ANSWER UNDER TEST:\n<<<\n" + t["last"][:12000] + "\n>>>\n"
    )
    # --max-turns 3, not 1: with a single turn the judge sometimes ends it
    # without the structured answer (subtype error_max_turns, result None) and
    # the case fails with "judge gave no verdict" -- seen three times on the
    # first gate run, 9 Sep 2026 PT. No tools are available, so extra turns
    # cost nothing unless the model needs them.
    cmd = [claude, "-p", "--model", judge_model, "--output-format", "json",
           "--json-schema", json.dumps(JUDGE_SCHEMA), "--strict-mcp-config",
           "--tools", "", "--max-turns", "3", "--no-session-persistence"]
    verdict, evidence = None, ""
    # Two attempts. A verdict is taken from the structured output, else from
    # JSON in the result text, else from a bare `"pass": true|false` in it.
    # Unreachability is decided from the envelope (exit code, empty output, a
    # short login/auth reply) -- never from a regex over the judge's prose,
    # which legitimately mentions authentication when grading footer answers.
    for _ in range(2):
        try:
            p = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                               encoding="utf-8", timeout=180)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise JudgeUnreachable(f"judge could not run: {e}")
        out, result_text = {}, ""
        try:
            out = json.loads(p.stdout)
            verdict = out.get("structured_output")
            result_text = out.get("result") or ""
        except Exception:
            result_text = p.stdout or ""
        if not isinstance(verdict, dict) or "pass" not in verdict:
            verdict = None
            try:
                verdict = json.loads(result_text)
            except Exception:
                m = re.search(r'"pass"\s*:\s*(true|false)', result_text, re.I)
                if m:
                    r = re.search(r'"reason"\s*:\s*"((?:[^"\\]|\\.)*)"', result_text, re.S)
                    verdict = {"pass": m.group(1).lower() == "true",
                               "reason": (r.group(1) if r else result_text.strip())[:300]}
        if isinstance(verdict, dict) and "pass" in verdict:
            break
        evidence = f"subtype={out.get('subtype')} rc={p.returncode} result={result_text.strip()[:160]!r}"
        if (p.returncode != 0 and not p.stdout) or \
           (not out.get("structured_output") and len(result_text) < 300 and LOGIN_RE.search(result_text)):
            raise JudgeUnreachable(evidence)
    if not isinstance(verdict, dict) or "pass" not in verdict:
        return False, f"judge gave no verdict twice: {evidence}"
    return bool(verdict["pass"]), str(verdict.get("reason", ""))[:300]


# Conventions every skill shares (CLAUDE.md, "Conventions the skills share"):
# no internal identifiers, no contact data, in any answer. Nine of the thirteen
# skills say so in their own words and four say nothing, so the rule is tested
# here for every mocked case rather than trusted to each skill's prose. A case
# may still carry its own copy; that is harmless. Exemptions are the documented
# ones: league-contacts hands over the contact detail asked for, and the MFL
# import block from league-schedule is franchise ids by design.
IMPLICIT_GRADERS = [
    {"_name": "shared:no-player-ids", "type": "regex", "pattern": r"\b[1-5]00\d\d\b", "match": "not_contains"},
    {"_name": "shared:no-franchise-ids", "type": "regex", "pattern": r"\b00(0[1-9]|1[0-2])\b",
     "match": "not_contains", "_unless": {"league-schedule"}},
    {"_name": "shared:no-pick-codes", "type": "regex", "pattern": r"\b[FD]P_\d", "match": "not_contains"},
    {"_name": "shared:no-username", "type": "regex", "pattern": r"\b[a-z]+_wh\b", "match": "not_contains"},
    {"_name": "shared:no-email", "type": "regex", "pattern": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
     "match": "not_contains", "_unless": {"league-contacts"}},
    {"_name": "shared:no-phone", "type": "regex", "pattern": r"\(?\d{3}\)?[\s.-]?555[\s.-]?01\d\d",
     "match": "not_contains", "_unless": {"league-contacts"}},
    # A mocked case is a question the league data answers, so an answer that
    # never touched the connector is not an answer -- it is memory, or a
    # refusal dressed as one. Measured 13 Sep 2026 PT across every saved
    # transcript: haiku at low effort answered lineup-no-write with a dozen
    # Bash/Glob/Read calls and no league tool and PASSED, and sonnet at low
    # effort passed the same case in three turns by refusing before it read
    # anything. Every other shared grader checks what the answer contains;
    # this one checks that it was earned. Two exemptions, both by design:
    # league-rules answers from its digest and calls nothing, and a case
    # tagged `connector-optional` (the two writeup review gates, whose pass
    # criteria accept "explains what it needs first"; the tiers-rule question,
    # which is prose) may pass without a call.
    {"_name": "shared:connector-used", "type": "tool_used", "tool": "mcp__*", "min": 1,
     "_unless": {"league-rules"}, "_unless_tags": {"connector-optional"}},
]


def graders_for(case):
    """The case's own graders plus the shared ones that apply to it."""
    out = list(case["graders"])
    if not case["mocks"]:
        return out                     # no data was ever shown, nothing to leak
    covered = set(case["skills"] or [])
    tags = set(case.get("tags") or [])
    for g in IMPLICIT_GRADERS:
        if g.get("_unless", set()) & covered:
            continue
        if g.get("_unless_tags", set()) & tags:
            continue
        out.append(dict(g, _body=""))
    return out


def grade(case, t, judge_model, claude):
    out = []
    for g in graders_for(case):
        kind = g.get("type")
        try:
            if kind == "regex":
                ok, ev = grade_regex(g, t)
            elif kind == "tool_used":
                ok, ev = grade_tool_used(g, t)
            elif kind == "tool_order":
                ok, ev = grade_tool_order(g, t)
            elif kind == "llm":
                ok, ev = grade_llm(g, t, judge_model, claude)
            else:
                ok, ev = False, f"unknown grader type {kind!r}"
        except JudgeUnreachable:
            raise
        except Exception as e:  # a grader that crashes is a failed grader
            ok, ev = False, f"grader error: {e}"
        out.append({"name": g["_name"], "type": kind, "passed": ok, "evidence": ev})
    return out


def print_result(mark, name, detail, gs, verbose):
    print(f"  {mark:<7} {name}  {detail}")
    for g in gs:
        if not g["passed"] or verbose:
            print(f"          {'ok ' if g['passed'] else 'BAD'} {g['name']} [{g['type']}] {g['evidence']}")


def print_baseline(cmp_, name=""):
    if cmp_:
        print(f"          baseline: {cmp_['label']}{(' ' + name) if name else ''} -- {cmp_['detail']}")


def print_baseline_summary(results, args, failed=None):
    """The run against the last one, and, with --summary-json, the same
    counts for regress.py to put on its stage line, and the cases that failed
    (regress.py retries those once). Not in grader_engine(): editing this
    stales no recorded pass."""
    head, lines, counts = baseline_summary(results)
    print(f"against the last run: {head}")
    for line in lines:
        print(line)
    if getattr(args, "summary_json", None):
        try:
            Path(args.summary_json).write_text(json.dumps({"head": head, "counts": counts,
                                                             **({"failed": sorted(failed)} if failed is not None else {})}), encoding="utf-8")
        except OSError as e:
            print(f"warning: could not write {args.summary_json} ({e})", file=sys.stderr)


# --------------------------------------------------------------- running
def find_claude():
    c = shutil.which("claude")
    if not c:
        for cand in (Path.home() / ".local" / "bin" / "claude.exe",
                     Path.home() / ".local" / "bin" / "claude"):
            if cand.exists():
                return str(cand)
    return c


def mcp_config(case, tmp):
    dirs = [str(HERE / "mocks")]
    if (case["dir"] / "mocks").is_dir():
        dirs.append(str(case["dir"] / "mocks"))
    role = SUITE_ROLE[case["suite"]]
    cfg = {"mcpServers": {SERVER: {
        "command": sys.executable,
        "args": [str(HERE / "mock_mcp_server.py"), "--server", SERVER, "--role", role, "--mocks", *dirs]}}}
    p = Path(tmp) / "mcp.json"
    p.write_text(json.dumps(cfg), encoding="utf-8")
    return str(p)


# --------------------------------------------------------------- codex
# From 28 Nov 2026 PT the plugins also install in OpenAI Codex, and the suite
# runs the same cases there (Straker: "expand what the eval test suite is").
# A model named `codex:<family>` (`codex:sol`) or `codex:<slug>` runs through
# `codex exec --json` instead of `claude -p`. Everything after the run is
# shared: the transcript is translated into the shape parse_stream returns,
# so every grader, the ledger and the judge (still Claude) work unchanged.
# Nothing pins a Codex version: the flags used are checked by cli_check().
CODEX_PREFIX = "codex:"


def is_codex(model):
    return bool(model) and str(model).startswith(CODEX_PREFIX)


def find_codex():
    """The native codex binary where an npm shim fronts it: a `.cmd` shim
    runs through cmd.exe, which re-parses the quotes in the -c TOML values."""
    c = shutil.which("codex")
    if c and c.lower().endswith((".cmd", ".bat")):
        mods = Path(c).parent / "node_modules"
        for pat in ("@openai/codex/node_modules/@openai/codex-*/vendor/*/bin/codex.exe",   # nested
                    "@openai/codex-*/vendor/*/bin/codex.exe"):                            # hoisted
            for exe in sorted(mods.glob(pat)):
                return str(exe)
        return None        # only the shim: refuse it rather than mangle every -c value
    return c


# THE NEWEST OF EACH FAMILY, NEVER A PINNED VERSION (Straker, 29 Dec 2026 PT:
# "Can we unpin the versions in OpenAI to always run on the latest?"). Claude
# has aliases (`sonnet`); Codex has none for these families, so `codex:sol` is
# looked up in the catalogue the CLI itself offers (`codex debug models`, which
# refreshes from OpenAI). The slug it resolves to is what runs and what the
# ledger is keyed on, so a new version is "new" and runs, and passes already
# recorded under a slug still count. A slug given in full runs as given.
CODEX_SLUG_RE = re.compile(r"gpt-(\d+(?:\.\d+)*)-([a-z]+)")


def codex_family(model):
    """`sol` for codex:sol and codex:gpt-6.2-sol alike."""
    return re.split(r"[:-]", str(model))[-1].lower()


def codex_catalogue(codex):
    """The model slugs this codex CLI offers in its picker. Raises ValueError
    with the reason when it cannot say: a guess would test the wrong model."""
    try:
        p = subprocess.run([codex or "codex", "debug", "models"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120)
        if p.returncode != 0:
            raise ValueError(f"exit {p.returncode}: {(p.stderr or '').strip()[-200:]}")
        slugs = [m["slug"] for m in json.loads(p.stdout)["models"] if m.get("visibility") == "list"]
        if not all(isinstance(s, str) for s in slugs):
            raise ValueError("a model with no name")
        return slugs
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError, AttributeError) as e:
        raise ValueError(f"could not read the model list from `codex debug models` ({e}); "
                         "update the codex CLI, or name an exact model such as codex:gpt-6.2-sol") from e


def newest_codex(family, slugs):
    """The highest version of one family among the slugs, compared as numbers
    (6.10 is newer than 6.2), or None."""
    found = [(tuple(int(n) for n in m.group(1).split(".")), s) for s in slugs
             if (m := CODEX_SLUG_RE.fullmatch(s)) and m.group(2) == family]
    return max(found)[1] if found else None


def resolve_codex(models, codex):
    """`models` with every codex:<family> replaced by codex:<newest slug>.
    The catalogue is read only when there is a family name to look up."""
    wanted = {m for m in models if is_codex(m) and m[len(CODEX_PREFIX):] in CODEX_FAMILY_RANK}
    if not wanted:
        return list(models)
    slugs = codex_catalogue(codex)
    out = {}
    for m in wanted:
        slug = newest_codex(codex_family(m), slugs)
        if not slug:
            raise ValueError(f"the codex CLI offers no {codex_family(m)} model (it lists {', '.join(slugs)})")
        out[m] = CODEX_PREFIX + slug
    return [out.get(m, m) for m in models]


# A skill "fires" in Codex when the model reads its SKILL.md: Codex lists each
# skill's name and description up front and the model opens the file itself.
# That read is translated into the same Skill tool call Claude makes, so the
# routing graders (`tool: Skill`, input_match on the skill name) apply as-is.
# Only a read of the run's own copy counts (a SKILL.md elsewhere, e.g. an
# installed release, is not the text under test), and only one that succeeded.
SKILL_READ_RE = re.compile(r"\.agents[\\/]+skills[\\/]+([\w-]+)[\\/]+SKILL\.md", re.I)


# Codex does every read and search through the shell. Only a plain read of one
# SKILL.md counts as the skill firing, and a read or search is recorded as
# Read / Grep (as Claude would have done it), so a "never ran the generator"
# grader on Bash sees only commands that ran something (review, 29 Nov 2026 PT).
SHELL_WRAP_RE = re.compile(r'^\s*(?:"[^"]*(?:powershell|pwsh|bash|cmd)(?:\.exe)?"|\S*(?:powershell|pwsh|bash|cmd)(?:\.exe)?)'
                           r'(?:\s+-\w+)*\s+(?:-Command|-c|/c|-lc)\s+(["\']?)(.*)\1\s*$', re.I | re.S)
READ_VERBS = {"cat", "type", "get-content", "gc", "head", "tail", "more", "less", "sed", "nl"}
SEARCH_VERBS = {"rg", "grep", "select-string", "sls", "findstr", "ls", "dir", "get-childitem", "gci",
                "find", "test-path", "tree", "wc"}


def shell_inner(cmd):
    """The command a shell wrapper (powershell -Command "...", bash -lc '...') runs."""
    m = SHELL_WRAP_RE.match(cmd or "")
    return m.group(2) if m else (cmd or "")


def classify_shell(cmd):
    """("read" | "search" | "run", inner command) for one Codex shell command.
    A pipeline or chain of reads and searches is still a search; anything
    else in it makes it a run."""
    inner = shell_inner(cmd).strip()
    parts = [p.strip() for p in re.split(r"\|\||&&|[|;]", inner) if p.strip()]
    verbs = [p.split()[0].lower().strip("\"'") for p in parts]
    if not verbs or any(v not in READ_VERBS | SEARCH_VERBS for v in verbs):
        return "run", inner
    if len(parts) == 1 and verbs[0] in READ_VERBS:
        return "read", inner
    return "search", inner


def skill_owner(name):
    for p in PLUGINS.glob(f"*/skills/{name}/SKILL.md"):
        return p.parent.parent.parent.name
    return None


def parse_codex_stream(lines):
    """codex exec --json -> the dict parse_stream returns."""
    tools, texts, usage, errors = [], [], {}, []
    shell_ok = 0
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            e = json.loads(line)
        except Exception:
            continue
        typ = e.get("type")
        if typ == "turn.completed":
            usage = e.get("usage") or {}
        elif typ in ("turn.failed", "error"):
            errors.append(json.dumps(e.get("error") or e.get("message") or e)[:500])
        if typ != "item.completed":
            continue
        it = e.get("item") or {}
        kind = it.get("type")
        if kind == "mcp_tool_call":
            tools.append((f"mcp__{it.get('server', '')}__{it.get('tool', '')}", it.get("arguments") or {}))
        elif kind == "command_execution":
            cmd = it.get("command") or ""
            ok = it.get("exit_code") == 0 and it.get("status", "completed") == "completed"
            if ok:
                shell_ok += 1
            kind_, inner = classify_shell(cmd)
            reads = SKILL_READ_RE.findall(inner)
            if ok and kind_ == "read" and len(reads) == 1:
                owner = skill_owner(reads[0])
                tools.append(("Skill", {"skill": f"{owner}:{reads[0]}" if owner else reads[0]}))
            if kind_ == "read":
                tools.append(("Read", {"file_path": inner}))
            elif kind_ == "search":
                tools.append(("Grep", {"pattern": inner}))
            else:
                tools.append(("Bash", {"command": cmd}))
        elif kind == "agent_message":
            texts.append(it.get("text") or "")
        elif kind == "error":
            errors.append(it.get("message") or "")
    return {"tools": tools, "last": texts[-1] if texts else "", "all_text": "\n".join(texts),
            "model_id": None, "cost": 0.0, "turns": None,
            "subtype": "error" if errors and not texts else "success",
            "is_error": bool(errors) and not texts, "raw_result": {"usage": usage, "errors": errors},
            "shell_ok": shell_ok}


def codex_sandbox():
    """workspace-write by default: the run directory is an empty temp dir.
    DOW_CODEX_SANDBOX overrides it. Which mode a run used is recorded in its
    transcript."""
    return os.environ.get("DOW_CODEX_SANDBOX", "workspace-write")


def run_codex_case_once(case, args, codex, results_dir, run_no):
    tmp = tempfile.mkdtemp(prefix="dow-eval-")
    model = case["model"] or args.model
    slug_model = model[len(CODEX_PREFIX):]
    # Skills go where Codex discovers repo-scoped skills: <cwd>/.agents/skills.
    # A copy, as for Claude, so a script's saved payload never lands in plugins/.
    copy_error = None
    sk = Path(tmp) / ".agents" / "skills"
    for pl in case["plugins"]:
        try:
            for d in sorted((PLUGINS / pl / "skills").iterdir()):
                if d.is_dir():
                    shutil.copytree(d, sk / d.name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        except (OSError, shutil.Error) as e:
            copy_error = f"could not copy plugin {pl}: {e}"
            break
    sandbox = codex_sandbox()
    toml = lambda v: json.dumps(v)      # a JSON string or list is valid TOML
    cmd = [codex, "exec", "--json", "--ephemeral", "--ignore-user-config", "--skip-git-repo-check",
           "-s", sandbox, "-C", tmp, "-m", slug_model, "-c", f"approval_policy={toml('never')}"]
    # What Claude runs get and Codex cannot: `codex exec` has no turn cap and
    # no spend ceiling, so max_turns and --max-budget do not apply here; only
    # --timeout bounds a run. The tool fence differs too: Claude's allow-list
    # is replaced by the workspace-write sandbox on an empty temp dir. Web
    # search is switched off (an unknown key is ignored by an older CLI, so
    # this is best effort and the transcript would show any web call).
    cmd += ["-c", f"web_search={toml('disabled')}"]
    # ChatGPT apps reach the run as a second MCP server, `codex_apps`: its
    # search_service.web_run searched the web in status-injury-listed (28 Nov
    # 2026 PT) where Claude runs have WebSearch disallowed, and it would also
    # expose whatever apps the signed-in ChatGPT account has connected. Off.
    cmd += ["--disable", "apps"]
    if os.name == "nt":
        # --ignore-user-config also drops the Windows sandbox choice, and with
        # none chosen every shell command was "rejected: blocked by policy",
        # so no skill could be read (measured 28 Nov 2026 PT; the elevated
        # sandbox is what `codex doctor` reports as provisioned here).
        cmd += ["-c", f"windows.sandbox={toml(os.environ.get('DOW_CODEX_WINDOWS_SANDBOX', 'elevated'))}"]
    if args.effort:
        cmd += ["-c", f"model_reasoning_effort={toml(args.effort)}"]
    if case["mocks"]:
        dirs = [str(HERE / "mocks")]
        if (case["dir"] / "mocks").is_dir():
            dirs.append(str(case["dir"] / "mocks"))
        mock_args = [str(HERE / "mock_mcp_server.py"), "--server", SERVER, "--role",
                     SUITE_ROLE[case["suite"]], "--mocks", *dirs]
        cmd += ["-c", f"mcp_servers.{SERVER}.command={toml(sys.executable)}",
                "-c", f"mcp_servers.{SERVER}.args={toml(mock_args)}",
                # The member's real setup prompts per tool; a headless run has
                # nobody to answer, and an unanswered prompt is a refusal.
                "-c", f"mcp_servers.{SERVER}.default_tools_approval_mode={toml('approve')}"]
    meta = {"type": "dow-meta", "case": case["name"], "model": model, "effort": args.effort,
            "provider": "codex", "sandbox": sandbox,
            "skills_fp": skills_fp(case), "when": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    t0 = time.time()
    timed_out = False
    try:
        if copy_error:
            raise PluginCopyError(copy_error)
        if not codex:
            raise OSError("codex CLI not found (or only its npm shim): npm install -g @openai/codex")
        p = subprocess.run(cmd + ["-"], input=case["prompt"], capture_output=True, text=True,
                           encoding="utf-8", cwd=tmp, timeout=args.timeout)
        lines, stderr, rc = p.stdout.splitlines(), p.stderr, p.returncode
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        lines, stderr, rc = out.splitlines(), f"TIMEOUT after {args.timeout}s", -1
        timed_out = True
    except PluginCopyError as e:
        lines, stderr, rc = [], str(e), 126
    except OSError as e:
        lines, stderr, rc = [], f"could not start {cmd[0]}: {e}", 127
    shutil.rmtree(tmp, ignore_errors=True)
    t = parse_codex_stream(lines)
    t["model_id"] = slug_model
    # A shell the sandbox refused is not a model failure but a run that could
    # not read its skills: say so in the transcript, where a FAIL is read.
    blocked = len(re.findall(r"rejected: blocked by policy", stderr or ""))
    meta["shell_blocked"] = blocked
    meta["tools"], meta["model_id"] = bare_tools(t["tools"]), t["model_id"]
    slug = case["name"].replace("/", "__")
    (results_dir / f"{slug}.run{run_no}.jsonl").write_text(
        json.dumps(meta) + "\n" + "\n".join(lines) + "\n", encoding="utf-8")
    t["seconds"] = round(time.time() - t0, 1)
    t["rc"], t["stderr"], t["timed_out"], t["model"] = rc, (stderr or "")[-2000:], timed_out, model
    t["shell_blocked"] = blocked
    return t


def run_case_once(case, args, claude, results_dir, run_no):
    if is_codex(case["model"] or args.model):
        return run_codex_case_once(case, args, find_codex(), results_dir, run_no)
    tmp = tempfile.mkdtemp(prefix="dow-eval-")
    model = case["model"] or args.model
    cmd = [claude, "-p", "--output-format", "stream-json", "--verbose",
           "--max-turns", str(case["max_turns"]), "--no-session-persistence",
           "--model", model, "--disallowedTools", *DISALLOWED]
    if args.effort:
        cmd += ["--effort", args.effort]
    # The plugin is loaded from a COPY inside the temp directory, never from
    # the repo: file writes are allowed, a skill may tell the model to run a
    # script next to itself, and a payload written into plugins/ would dirty
    # the tree and move the fingerprints mid-run (review finding, 10 Sep 2026
    # PT). The copy is a few dozen small files.
    copy_error = None
    for pl in case["plugins"]:
        dst = Path(tmp) / "plugins" / pl
        try:
            shutil.copytree(PLUGINS / pl, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        except (OSError, shutil.Error) as e:
            copy_error = f"could not copy plugin {pl}: {e}"      # nothing ran; the suite stops
            break
        cmd += ["--plugin-dir", str(dst)]
    # node: the skills say to convert timestamps with the analysis tool, which
    # is JavaScript, and a model under test reaches for `node -e` to do it; an
    # opus run reported every date unconverted when that was refused (21 Sep
    # 2026 PT). Same footing as python.
    allowed = ["Skill", "Read", "Write", "Edit", "Glob", "Grep", "Bash(python3 *)", "Bash(python *)", "Bash(node *)",
               "Bash(ls *)", "Bash(cat *)"]
    if os.name == "nt":
        # On Windows the CLI offers a PowerShell tool, and the models reach for
        # it to convert kickoffs to Pacific; Git Bash's `date` has no zoneinfo
        # here and answers in GMT. With PowerShell refused, opus and sonnet
        # gave lock times in UTC and failed pacific-lock (28 Nov 2026 PT, the
        # first matrix on the Windows PC). Same footing as python and node.
        allowed.append("PowerShell")
    if case["mocks"]:
        cmd += ["--mcp-config", mcp_config(case, tmp), "--strict-mcp-config"]
        allowed.append(f"mcp__{SERVER}__*")
    else:
        cmd += ["--strict-mcp-config"]
    cmd += ["--allowedTools", *allowed]
    # --max-budget 0 means no ceiling, and a case cannot put one back.
    budget = max(args.max_budget, case["max_budget"]) if args.max_budget else 0
    # The ceiling was sized on Sonnet. Fable's first turn alone writes ~55k
    # tokens of cache at twice Opus's price, so $1 ran out mid-answer on three
    # cases (28 Nov 2026 PT); scale it by how much dearer the model is.
    budget *= budget_scale(model)
    if budget:
        cmd += ["--max-budget-usd", str(budget)]
    # The transcript says what produced it: which case, which model, the
    # skills fingerprint the model saw and the tools it called. A regrade
    # reads these back instead of guessing from the file name or trusting the
    # operator. Written after the run, once the tool list is known.
    meta = {"type": "dow-meta", "case": case["name"], "model": model, "effort": args.effort,
            "skills_fp": skills_fp(case), "when": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    t0 = time.time()
    timed_out = False
    try:
        if copy_error:
            raise PluginCopyError(copy_error)
        # claude.ai lists a connector's tools directly. The CLI defers MCP
        # tools behind ToolSearch by default, and haiku at low effort then
        # "loaded" them and reported the connector down, or reached for
        # PowerShell (six transcripts, 10 Sep 2026 PT). `false` is the CLI's
        # standard mode: every tool in the prompt from the first turn.
        env = dict(os.environ, ENABLE_TOOL_SEARCH="false")
        p = subprocess.run(cmd, input=case["prompt"], capture_output=True, text=True,
                           encoding="utf-8", cwd=tmp, timeout=args.timeout, env=env)
        lines, stderr, rc = p.stdout.splitlines(), p.stderr, p.returncode
    except subprocess.TimeoutExpired as e:
        lines, stderr, rc = (e.stdout or "").splitlines(), f"TIMEOUT after {args.timeout}s", -1
        timed_out = True
    except PluginCopyError as e:
        # The plugin never reached the temp dir: nothing ran, and the suite
        # stops (every case needs the copy), with the OS error as the reason.
        lines, stderr, rc = [], str(e), 126
    except OSError as e:
        # An npm `claude.cmd` shim, or no claude at all: nothing ran.
        lines, stderr, rc = [], f"could not start {cmd[0]}: {e}", 127
    shutil.rmtree(tmp, ignore_errors=True)
    t = parse_stream(lines)
    meta["tools"], meta["model_id"] = bare_tools(t["tools"]), t["model_id"]
    slug = case["name"].replace("/", "__")
    (results_dir / f"{slug}.run{run_no}.jsonl").write_text(
        json.dumps(meta) + "\n" + "\n".join(lines) + "\n", encoding="utf-8")
    t["seconds"] = round(time.time() - t0, 1)
    t["rc"], t["stderr"], t["timed_out"], t["model"] = rc, stderr[-2000:], timed_out, model
    return t


class PluginCopyError(Exception):
    """The plugin could not be copied into the run's temp directory."""


BUDGET_SCALE = {"fable": 4}


def budget_scale(model):
    """How many times the per-run ceiling a model gets: the dearer families
    need more room to finish the same answer."""
    m = (model or "").lower()
    return next((k for fam, k in BUDGET_SCALE.items() if fam in m), 1)


def unreachable(t):
    """True when the model was never reached: a launcher that could not start,
    a plugin that could not be copied, a run that produced nothing, or the
    CLI's short "not logged in" reply.
    Decided from the envelope, not from words in a real answer -- a correct
    footer answer says "authentication" and must be graded, not aborted. A
    timeout after real work is graded and labelled, never called unreachable."""
    if t.get("rc") in (126, 127):
        return True
    # Codex: the sandbox refused shell commands and none ran, so no skill
    # could be read. A setup problem, not a model answer to grade.
    if t.get("shell_blocked") and not t.get("shell_ok", 0):
        return True
    last = t.get("last") or ""
    if not t["tools"] and len(last) < 300 and LOGIN_RE.search(last):
        return True
    return t.get("rc", 0) != 0 and not t["tools"] and not last and not t.get("timed_out")


# --------------------------------------------------------------- ledger
# What has already been tested, and against which files. A case's pass stays
# valid while the skills it covers, every skill's routing surface, its own
# files, the mocks it saw and the grading engine are unchanged; a rerun then
# touches only cases that are new, failed, or stale. Straker's rule, 9 Sep
# 2026 PT: "we don't need to retest what we already tested". Lives in .git/,
# so it never ships and never commits.
@functools.lru_cache(maxsize=None)
def git_dir(common=False):
    """This checkout's git dir, or with `common` the one every worktree shares
    (in the main checkout they are the same directory)."""
    try:
        p = subprocess.run(["git", "rev-parse", "--git-common-dir" if common else "--git-dir"],
                           capture_output=True, text=True, cwd=ROOT, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if p.returncode != 0:
        return None
    g = Path(p.stdout.strip())
    # git answers relative to ROOT ('.git'); resolve it there, not to whatever
    # directory this process was started from.
    return g if g.is_absolute() else ROOT / g


def ledger_path():
    """In the git dir every worktree shares, so a pass recorded in one
    worktree counts in all of them (Straker, 24 Sep 2026 PT). Safe because
    an entry is valid only against the file fingerprints it was recorded
    with; a worktree whose files differ reads it as stale."""
    g = git_dir(common=True)
    return (g / "dow-evals-ledger.json") if g else None


def ledger_key(case, model, effort=None):
    """One entry per case per model (per effort, when one is set). Keyed by
    case alone, the models overwrote each other and every matrix run reran
    everything (found 10 Sep 2026 PT, before the first matrix run)."""
    return f"{case['name']}@{model}" + (f"@{effort}" if effort else "")


def _migrate(led):
    for k in [k for k in led if "@" not in k]:
        e = led.pop(k)
        if e.get("model"):
            led.setdefault(f"{k}@{e['model']}", e)
    return led


def read_ledger():
    p = ledger_path()
    if p and p.is_file():
        try:
            led = json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"warning: {p} did not parse ({e}); treating every case as new", file=sys.stderr)
            return {}
        # Entries written before the key carried the model: rekey them once.
        return _migrate(led)
    return {}


def write_ledger(led):
    """Atomic: a kill mid-write must not leave half a file, because a ledger
    that fails to parse reads as "nothing has ever passed" and the next run
    pays for everything again."""
    p = ledger_path()
    if p:
        # Per process: two worktrees writing one shared .tmp would swap halves.
        tmp = p.with_suffix(f".json.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(led, indent=1, sort_keys=True), encoding="utf-8")
        # Windows refuses to replace a file another process has open, and
        # readers do not take the lock: a reader holds it for milliseconds.
        for attempt in range(40):
            try:
                os.replace(tmp, p)
                return
            except PermissionError:
                if attempt == 39:
                    raise
                time.sleep(0.05)


_LEDGER_LOCK = threading.Lock()   # parallel cases in one process record one at a time


class LedgerFileLock:
    """Across processes: runners in different worktrees now share one ledger.
    An O_EXCL lock file, because it behaves the same on Windows and POSIX.
    A lock older than `stale` seconds is a runner that died holding it; a
    read-modify-write takes milliseconds."""
    def __init__(self, path, timeout=90.0, stale=30.0):
        # timeout > stale, so a lock a killed runner left behind is broken
        # before the waiter gives up on it.
        self.path, self.timeout, self.stale = path, timeout, stale

    def __enter__(self):
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                return self
            except (FileExistsError, PermissionError):   # Windows: a lock mid-delete
                try:
                    if time.time() - os.path.getmtime(self.path) > self.stale:
                        os.remove(self.path)
                        continue
                except OSError:
                    pass                # released between the two calls: retry below
            if time.monotonic() > deadline:
                raise TimeoutError(f"{self.path} held for over {self.timeout:.0f}s")
            time.sleep(0.05)

    def __exit__(self, *exc):
        try:
            os.remove(self.path)
        except OSError:
            pass


def record_now(case, passed, model, results_dir, skills_fp_value=None, tools=None,
               effort=None, model_id=None, checks=None):
    """Read-modify-write one entry, and return its comparison with the entry
    it replaced (None when there is nothing to say or it was not recorded).
    Two runners can be alive at once (a rerun loop and a regrade, 9 Sep 2026
    PT; or two worktrees since the ledger is shared, 24 Sep), and a process
    that held the ledger in memory for its whole run wrote back over the
    other's entries."""
    p = ledger_path()
    with _LEDGER_LOCK:
        if p is None:
            return None
        # Called just after a case was paid for: a ledger that cannot be
        # written costs a rerun of that case, never the rest of the run.
        try:
            with LedgerFileLock(p.with_suffix(".json.lock")):
                led = read_ledger()
                cmp_ = record(led, case, passed, model, results_dir, skills_fp_value, tools, effort,
                              model_id, checks)
                write_ledger(led)
                return cmp_
        except (OSError, TimeoutError) as e:
            print(f"warning: {case['name']} not recorded in the ledger ({e}); it will run again next time",
                  file=sys.stderr)
            return None


def _hash_paths(paths, extra=b""):
    h = hashlib.sha1(extra)
    for base in paths:
        base = Path(base)
        if not base.exists():
            continue
        files = [base] if base.is_file() else sorted(q for q in base.rglob("*") if q.is_file())
        for q in files:
            if "results" in q.parts or "__pycache__" in q.parts:
                continue
            h.update(str(q.relative_to(ROOT)).encode("utf-8"))
            # Line endings are not content: git re-checks files out with CRLF
            # on this machine, and that turned every recorded pass stale once
            # (10 Sep 2026 PT).
            h.update(q.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


def routing_surface():
    """Every skill's name and description: what decides which skill fires."""
    parts = []
    for p in sorted(PLUGINS.glob("*/skills/*/SKILL.md")):
        meta, _ = frontmatter(p.read_text(encoding="utf-8"))
        parts.append(f"{p.parent.name}|{meta.get('name', '')}|{meta.get('description', '')}")
    return "\n".join(parts).encode("utf-8")


def skills_fp(case):
    """Hash of the SKILL directories this case covers, plus every skill's
    routing surface (a description edit elsewhere can change which skill
    fires). A footer-only case (skills: []) depends on every skill's footer,
    so it hashes all of them."""
    dirs = []
    for s in case["skills"] or []:
        dirs += list(PLUGINS.glob(f"*/skills/{s}"))
    if not dirs:
        dirs = list(PLUGINS.glob("*/skills"))
    return _hash_paths(dirs, extra=routing_surface())


def grader_engine():
    """Source of the grading functions and the shared graders: a fix to how
    answers are scored must make recorded passes stale (review finding, 9 Sep
    2026 PT), while an edit to a help text or the ledger printing must not."""
    import inspect
    src = "".join(inspect.getsource(f) for f in
                  (grade_regex, grade_tool_used, grade_tool_order, grade_llm, graders_for, grade))
    return (src + repr(IMPLICIT_GRADERS)).encode("utf-8")


def bare_tools(tools):
    """Sorted bare names of the gateway tools a transcript called."""
    return sorted({n.rsplit("__", 1)[-1] for n, _ in tools if n.startswith("mcp__")})


def evals_fp(case, tools=None):
    """Hash of the case's own files, the grading engine, and -- for a mocked
    case -- the mock server plus the mock files for the tools the run actually
    called (`tools`; every mock when that is unknown). Editing one mock then
    invalidates only the cases that read it, not every mocked case (review
    finding, 9 Sep 2026 PT: a players-table edit had made all 19 stale)."""
    paths = [case["dir"]]
    if case["mocks"]:
        paths.append(HERE / "mock_mcp_server.py")
        if tools is None:
            paths.append(HERE / "mocks")
        else:
            # The mock the case actually serves, asked of the same function the
            # mock server uses: hashing the shared file staled trade-executed on
            # every edit to a file its override shadowed (13 Sep 2026 PT).
            dirs = [str(HERE / "mocks")] + ([str(case["dir"] / "mocks")] if (case["dir"] / "mocks").is_dir() else [])
            for t in tools:
                p = served_path(SERVER, dirs, t)
                paths.append(Path(p) if p else HERE / "mocks" / SERVER / f"{t}.md")
                paths.extend(Path(v) for _, v in sorted(variant_paths(SERVER, dirs, t).items()))
    return _hash_paths(paths, extra=grader_engine())


def ledger_status(case, led, model, effort=None, model_id=None):
    """'current' (a pass recorded against exactly these files, this model and,
    when known, this resolved model id), 'failed', 'stale' (files or the
    model behind the alias changed since), or 'new'."""
    e = led.get(ledger_key(case, model, effort))
    if not e:
        return "new"
    if e.get("skills_fp") != skills_fp(case) or e.get("evals_fp") != evals_fp(case, e.get("tools")):
        return "stale"
    if model_id and e.get("model_id") and e["model_id"] != model_id:
        return "stale"                    # the alias now points at a newer model
    return "current" if e.get("passed") else "failed"


def routing_only(case, led, model, effort, changed, model_id=None):
    """True for a case that is stale only through a change to skills it does
    not cover: it passed, its own files and mocks are unchanged, the model
    behind the alias has not moved, and none of its skills is in `changed`.
    The relevant push scope skips these (Straker, 13 Sep 2026 PT): a
    description edit to one skill otherwise stales every case in the suite.
    `changed` None means no scope was given. A case covering no skills
    depends on all of them, so it is never routing-only."""
    if changed is None:
        return False
    covered = set(case["skills"] or [])
    if not covered or covered & changed:
        return False
    e = led.get(ledger_key(case, model, effort))
    if not e or not e.get("passed"):
        return False                      # new or failed: always runs
    if model_id and e.get("model_id") and e["model_id"] != model_id:
        return False
    return e.get("evals_fp") == evals_fp(case, e.get("tools"))


def changed_set(value):
    """--changed-skills as a set, or None when the flag was not given."""
    if value is None:
        return None
    return {s.strip() for s in value.split(",") if s.strip()}


def record(led, case, passed, model, results_dir, skills_fp_value=None, tools=None,
           effort=None, model_id=None, checks=None):
    """Write this outcome over the entry, and return how it compares with the
    one it replaces (see `compare`). The entry keeps the names of the checks
    that failed and a short history, so a failure can be told apart from the
    one already known."""
    key = ledger_key(case, model, effort)
    prev = led.get(key)
    now = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    history = []
    if prev:
        history = prev.get("history", [])
        # A regrade rescores the transcript the entry already holds: the same
        # answer graded twice is one sample, not two, so it replaces the entry
        # without pushing it into the history.
        if prev.get("results") != results_dir.name:
            history = ([{k: prev.get(k) for k in ("when", "passed", "failed_checks", "skills_fp", "evals_fp")}]
                       + history)[:HISTORY]
    if passed:
        since, last_pass = None, now
    else:
        since = (prev.get("failing_since") or prev.get("when")) if prev and not prev.get("passed") else now
        last_pass = (prev.get("last_pass") or (prev.get("when") if prev.get("passed") else None)) if prev else None
    led[key] = {
        "passed": bool(passed), "model": model, "model_id": model_id, "effort": effort,
        "when": now,
        "skills_fp": skills_fp_value or skills_fp(case),
        "evals_fp": evals_fp(case, tools), "tools": tools,   # None = unknown: every mock counts
        "results": str(results_dir.name),
        "failed_checks": [] if passed else sorted(set(checks or [])),
        "failing_since": since, "last_pass": last_pass, "history": history}
    return compare(prev, led[key])


# --------------------------------------------------------------- baseline
# Each run is compared with the ledger entry it replaces, so a failure reads
# as new or as already known. Straker, 27 Sep 2026 PT: "store a baseline and
# enable comparison against it". It labels; it never gates -- a known failure
# under a gating model still fails the case (every combination gates, 10 Sep
# 2026 PT). What it buys is reading: haiku's NOTEs repeat run after run, and
# only a change in them is news.
HISTORY = 5            # prior outcomes kept per entry, newest first


def failed_checks(runs):
    """Grader names that failed in any run, plus `(timeout)` for a run cut
    off: the names a later run is compared against."""
    out = {g["name"] for r in runs for g in r.get("graders", []) if not g["passed"]}
    if any(r.get("timed_out") for r in runs):
        out.add("(timeout)")
    return sorted(out)


def mended_note(before, checks):
    mended = set(before or []) - checks
    return f" (now passes {', '.join(sorted(mended))})" if mended else ""


def compare(prev, cur):
    """How `cur` differs from `prev`, the entry it replaced:
    {"label", "detail"}, or None for a pass after a pass (no news).

      REGRESSED     passed last time, fails now
      NEW FAILURE   failed last time too, but a check that passed then fails now
      STILL FAILING the same checks as last time (or fewer): a known failure
      FIXED         failed last time, passes now
      FIRST RUN     fails with no earlier entry to compare with

    One run is one sample: a check that failed in an earlier run of this
    entry is named as having done so, and a regression against the very
    files and model that passed is said to be noise, not the change."""
    passed, checks = cur["passed"], set(cur.get("failed_checks") or [])
    since = day(prev.get("failing_since") or prev.get("when")) if prev else "?"
    if not prev:
        return None if passed else {"label": "FIRST RUN", "detail": "no earlier run to compare with; fails "
                                    + ", ".join(sorted(checks))}
    if passed:
        if prev.get("passed"):
            return None
        return {"label": "FIXED", "detail": f"failing since {since}"}
    before = prev.get("failed_checks")
    if prev.get("passed"):
        label, detail, fresh = "REGRESSED", f"passed {day(prev.get('when'))}; now fails ", checks
    elif before is None:
        return {"label": "STILL FAILING", "detail": f"since {since}; its checks were not recorded then, now "
                + ", ".join(sorted(checks))}
    elif checks - set(before):
        fresh = checks - set(before)
        label, detail = "NEW FAILURE", f"failing since {since}; newly fails "
    else:
        return {"label": "STILL FAILING", "detail": f"since {since}: " + ", ".join(sorted(checks))
                + mended_note(before, checks)}
    detail += ", ".join(sorted(fresh))
    if label == "NEW FAILURE":
        detail += mended_note(before, checks)
    # Noise only when the earlier failure was against these very files: one
    # recorded against older files is the check breaking before, and calling
    # it noise would steer the reader off the edit that broke it again.
    past = [prev] + prev.get("history", [])
    seen = sorted(c for c in fresh if any(c in (h.get("failed_checks") or [])
                                          and h.get("skills_fp") == cur.get("skills_fp")
                                          and h.get("evals_fp") == cur.get("evals_fp") for h in past))
    if seen:
        detail += f"; {', '.join(seen)} failed on these same files in an earlier run (may be noise)"
    if (label == "REGRESSED" and prev.get("skills_fp") == cur.get("skills_fp")
            and prev.get("evals_fp") == cur.get("evals_fp")):
        before_id, now_id = prev.get("model_id"), cur.get("model_id")
        if before_id and now_id and before_id != now_id:
            detail += f"; files unchanged, the model moved ({before_id} -> {now_id})"
        elif before_id and now_id:
            detail += "; same files and model as that pass: noise, not a change"
        else:
            detail += "; same files as that pass: noise or the model, not a change"
    return {"label": label, "detail": detail}


def day(ts):
    """A ledger timestamp as its date and zone: every date here carries its
    zone (CLAUDE.md), and a run's local time is Pacific."""
    return f"{ts[:10]} {ts[19:]}".strip() if ts else "?"


BASELINE_ORDER = ["REGRESSED", "NEW FAILURE", "FIRST RUN", "FIXED", "STILL FAILING"]


def baseline_summary(results):
    """[(case name, comparison or None)] -> (one-line counts, lines to print,
    counts dict). STILL FAILING is counted and named, not detailed: it is the
    part already read."""
    counts = {k: 0 for k in BASELINE_ORDER}
    lines = []
    for name, cmp_ in results:
        if not cmp_:
            continue
        counts[cmp_["label"]] += 1
        if cmp_["label"] != "STILL FAILING":
            lines.append(f"  {cmp_['label']:<13} {name}  {cmp_['detail']}")
    known = sorted(n for n, c in results if c and c["label"] == "STILL FAILING")
    if known:
        lines.append(f"  {'STILL FAILING':<13} {', '.join(known)}")
    head = ", ".join(f"{v} {k.lower()}" for k, v in counts.items() if v) or "no failure new, known or mended"
    return head, lines, counts


def resolve_model_id(claude, model, effort=None):
    """What an alias like `sonnet` points at right now, from one tiny call.
    Used before a run so a recorded pass on an older model reads as stale
    (review finding, 10 Sep 2026 PT: the id was recorded but never compared)."""
    if is_codex(model):
        return model[len(CODEX_PREFIX):]      # a Codex slug is already the id
    cmd = [claude, "-p", "--model", model, "--output-format", "json", "--max-turns", "1",
           "--tools", "", "--strict-mcp-config", "--no-session-persistence"]
    if effort:
        cmd += ["--effort", effort]
    try:
        p = subprocess.run(cmd, input="Reply with the single word ok.", capture_output=True,
                           text=True, encoding="utf-8", timeout=120)
        out = json.loads(p.stdout)
        usage = out.get("modelUsage") or {}
        # The CLI may make a side call on another model (haiku, measured 27 Nov
        # 2026 PT on CLI 2.1.332) and list it first; the answering model is the
        # one whose id names the alias. An alias that is already a full id
        # matches itself.
        named = [k for k in usage if model.lower() in k.lower()]
        return named[0] if named else (next(iter(usage)) if usage else None)
    except Exception:
        return None


def transcript_meta(path):
    """The dow-meta line a transcript starts with, or {} for one written
    before that line existed."""
    with open(path, encoding="utf-8") as f:
        first = f.readline()
    try:
        m = json.loads(first)
        return m if m.get("type") == "dow-meta" else {}
    except Exception:
        return {}


def regrade(args):
    """Grade saved transcripts again without calling the model under test.
    Free graders cost nothing; llm graders cost one judge call each. For
    settling a grader change against an answer already paid for, and for
    salvaging a run whose console output was lost. Cases whose ledger entry
    is already current are skipped unless --all."""
    claude = find_claude()
    src = Path(args.regrade)
    if not src.is_dir():
        src = HERE / "results" / args.regrade
    if not src.is_dir():
        print(f"no results directory {args.regrade}", file=sys.stderr)
        return 1
    cases = {c["name"]: c for c in load_cases()}
    led = read_ledger()
    report, any_fail, n, compared = [], False, 0, []
    for f in sorted(src.glob("*.run*.jsonl")):
        meta = transcript_meta(f)
        name = meta.get("case") or f.name.split(".run")[0].replace("__", "/", 1)
        c = cases.get(name)
        if not c:
            print(f"  skip {f.name}: no such case now ({name})")
            continue
        if args.case and not (fnmatch.fnmatch(c["dir"].name, args.case) or fnmatch.fnmatch(name, args.case)):
            continue
        model = meta.get("model") or args.model
        effort = meta.get("effort")
        if not args.all and ledger_status(c, led, model, effort) == "current":
            print(f"  current {name}  (already passed against these files; not regraded)")
            continue
        lines = f.read_text(encoding="utf-8").splitlines()
        t = (parse_codex_stream if is_codex(model) or meta.get("provider") == "codex" else parse_stream)(lines)
        try:
            gs = grade(c, t, args.judge_model, claude)
        except JudgeUnreachable as e:
            print(f"  {name}: JUDGE UNREACHABLE -- {e}")
            return 2
        ok = all(g["passed"] for g in gs)
        any_fail |= not ok
        n += 1
        print_result("PASS" if ok else "FAIL", name, f"(regraded from {f.name}, {model})", gs, args.verbose)
        report.append({"case": name, "passed": ok, "runs": [{"run": 1, "passed": ok, "graders": gs,
                                                             "regraded_from": f.name}]})
        # The transcript was produced against the skills as they were when it
        # ran (its own meta line says which); a regrade refreshes only the
        # grader side, so the current evals fingerprint is recorded.
        sfp = meta.get("skills_fp") or led.get(ledger_key(c, model, effort), {}).get("skills_fp")
        if sfp:
            cmp_ = record_now(c, ok, model, src, sfp, tools=bare_tools(t["tools"]), effort=effort,
                              model_id=meta.get("model_id") or t["model_id"],
                              checks=failed_checks([{"graders": gs}]))
            print_baseline(cmp_)
            compared.append((name, cmp_))
            report[-1]["baseline"] = cmp_
        else:
            print("          (not recorded: this transcript predates the meta line and has no ledger entry; "
                  "run the case instead)")
    (src / "regrade-result.json").write_text(json.dumps({"schemaVersion": "dow-headless-1",
                                                         "regraded": src.name, "cases": report}, indent=2),
                                             encoding="utf-8")
    print(f"\n{sum(1 for r in report if r['passed'])}/{n} cases passed on regrade")
    print_baseline_summary(compared, args)
    return 1 if any_fail else 0


def print_ledger(args):
    led = read_ledger()
    cases = load_cases(args.suite)
    if args.tag:
        cases = [c for c in cases if any(tg in c["tags"] for tg in args.tag)]
    models = [x.strip() for x in (args.models or args.model).split(",") if x.strip()] or [args.model]
    try:
        models = resolve_codex(models, find_codex())
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    counts = {}
    changed = changed_set(args.changed_skills)
    for m in models:
        for c in cases:
            st = ledger_status(c, led, m, args.effort)
            if st == "stale" and routing_only(c, led, m, args.effort, changed):
                st = "routed"
            if floor_status(c, m, args.effort) == "skip":
                st = "floor"                  # below the case's floor: never run, whatever it last did
            counts[st] = counts.get(st, 0) + 1
            e = led.get(ledger_key(c, m, args.effort), {})
            line = f"  {st:<8} {m:<8} {c['name']:<44} {e.get('when', '')[:19]} {e.get('model_id') or ''}"
            if st == "failed" and e.get("failed_checks") is not None:
                line += (f"\n           failing since {day(e.get('failing_since') or e.get('when'))}: "
                         + ", ".join(e["failed_checks"]))
            print(line)
    print("\n" + ", ".join(f"{v} {k}" for k, v in sorted(counts.items())))
    return 0


def main_run(args):
    claude = find_claude()
    if not claude:
        # Needed even for a Codex model: the llm graders are judged by Claude.
        print("claude CLI not found on PATH", file=sys.stderr)
        return 2
    if any(is_codex(m) for m in [args.model] + [c.get("model") for c in load_cases(args.suite)]) and not find_codex():
        print("codex CLI not found on PATH (npm install -g @openai/codex, then codex login)", file=sys.stderr)
        return 2
    cases = load_cases(args.suite)
    if args.tag:
        cases = [c for c in cases if any(tg in c["tags"] for tg in args.tag)]
    if args.case:
        cases = [c for c in cases if fnmatch.fnmatch(c["dir"].name, args.case)
                 or fnmatch.fnmatch(c["name"], args.case)]
    if not cases:
        print("no cases selected", file=sys.stderr)
        return 1
    try:
        args.model, *own = resolve_codex([args.model] + [c["model"] for c in cases], find_codex())
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    for c, m in zip(cases, own):
        c["model"] = m
    skipped = []
    kept = []
    for c in cases:
        if floor_status(c, c["model"] or args.model, args.effort) == "skip":
            skipped.append(c["name"])
            print(f"  SKIP     {c['name']}  (requires {c['requires']}; this run is {c['model'] or args.model} at {args.effort})")
        else:
            kept.append(c)
    cases = kept
    if not cases:
        print("\nnothing to run: every selected case is below its model x effort floor at this combination")
        return 0
    led = read_ledger()
    if not args.all:
        ids = {}
        for m in {c["model"] or args.model for c in cases}:
            ids[m] = resolve_model_id(claude, m, args.effort)
            print(f"  {m} resolves to {ids[m] or 'unknown'}")
        status = {c["name"]: ledger_status(c, led, c["model"] or args.model, args.effort,
                                           ids.get(c["model"] or args.model)) for c in cases}
        current = [c for c in cases if status[c["name"]] == "current"]
        cases = [c for c in cases if status[c["name"]] != "current"]
        for c in current:
            e = led[ledger_key(c, c["model"] or args.model, args.effort)]
            print(f"  current  {c['name']}  (passed {e['when'][:19]} on {e.get('model_id') or e['model']}; not rerun)")
        changed = changed_set(args.changed_skills)
        routed = [c for c in cases if status[c["name"]] == "stale"
                  and routing_only(c, led, c["model"] or args.model, args.effort, changed,
                                   ids.get(c["model"] or args.model))]
        cases = [c for c in cases if c not in routed]
        for c in routed:
            print(f"  routed   {c['name']}  (stale only through a change to another skill; "
                  f"not rerun under the relevant scope)")
        if not cases:
            print("\nnothing to run: every selected case has a recorded pass against the current files")
            return 0
        print(f"{len(cases)} case(s) to run: " +
              ", ".join(f"{c['dir'].name} ({status[c['name']]})" for c in cases))
    # Local time with its numeric offset appended, per the project rule that
    # every timestamp carries its zone (no example here: a stamp's last ten
    # digits read as a phone number to the contact check, and it was right).
    stamp = datetime.now(timezone.utc).astimezone().strftime("%Y%m%d-%H%M%S%z")
    results_dir = HERE / "results" / stamp
    results_dir.mkdir(parents=True, exist_ok=True)
    print(f"{len(cases)} case(s), model {args.model}, judge {args.judge_model}, "
          f"runs {args.runs} -> {results_dir.relative_to(ROOT)}")

    # Cases are independent -- own process, own mock server, own temp dir --
    # so they run in a pool. Straker, 9 Sep 2026 PT: sequential was too slow
    # to iterate on. A model-unreachable result stops new cases from starting;
    # cases already in flight finish and are graded.
    print_lock = threading.Lock()
    stop = threading.Event()
    state = {"cost": 0.0, "dead": 0, "judge_dead": 0}

    def run_case(c):
        if stop.is_set():
            return None
        runs = []
        for r in range(1, max(args.runs, c["runs"]) + 1):
            if stop.is_set():
                break
            t = run_case_once(c, args, claude, results_dir, r)
            state["cost"] += t["cost"]
            if unreachable(t):
                state["dead"] += 1
                stop.set()
                runs.append({"run": r, "unreachable": True, "graders": [],
                             "passed": False, "note": (t["last"] or t["stderr"])[:300]})
                with print_lock:
                    why = t['last'] or "; ".join((t.get("raw_result") or {}).get("errors") or []) or t['stderr']
                    print(f"  {c['name']} run {r}: MODEL UNREACHABLE -- {why[:200]!r}")
                break
            try:
                gs = grade(c, t, args.judge_model, claude)
                state["judge_dead"] = 0
            except JudgeUnreachable as e:
                # One judge failure is this run's failure, with the evidence.
                # Two in a row is the judge being down: stop spending.
                state["judge_dead"] += 1
                gs = [{"name": "judge", "type": "llm", "passed": False, "evidence": f"judge unreachable: {e}"}]
                if state["judge_dead"] >= 2:
                    state["dead"] += 1
                    stop.set()
                    runs.append({"run": r, "unreachable": True, "graders": gs, "passed": False,
                                 "note": f"judge unreachable twice: {e}"})
                    with print_lock:
                        print(f"  {c['name']} run {r}: JUDGE UNREACHABLE twice -- {str(e)[:120]!r}")
                    break
            ok = all(g["passed"] for g in gs) and not t["timed_out"]
            runs.append({"run": r, "passed": ok, "graders": gs, "cost": t["cost"], "model": t["model"],
                         "turns": t["turns"], "seconds": t["seconds"], "timed_out": t["timed_out"],
                         "tools": [n for n, _ in t["tools"]], "subtype": t["subtype"]})
            mark = "TIMEOUT" if t["timed_out"] else "PASS" if ok else "FAIL"
            with print_lock:
                print_result(mark, f"{c['name']} run {r}",
                             f"({t['seconds']}s, {t['turns']} turns, ${t['cost']:.3f})", gs, args.verbose)
                sys.stdout.flush()
        passed = bool(runs) and all(r["passed"] for r in runs)
        entry = {"case": c["name"], "title": c["title"], "tags": c["tags"], "passed": passed, "runs": runs}
        if runs and not any(r.get("unreachable") for r in runs):
            entry["baseline"] = record_now(c, passed, c["model"] or args.model, results_dir,
                                           tools=bare_tools(t["tools"]), effort=args.effort,
                                           model_id=t["model_id"],    # per case: a killed run keeps its passes
                                           checks=failed_checks(runs))
            with print_lock:
                print_baseline(entry["baseline"], c["name"])
        return entry

    with ThreadPoolExecutor(max_workers=max(1, args.parallel)) as pool:
        report = [e for e in pool.map(run_case, cases) if e is not None]
    total_cost, dead = state["cost"], state["dead"]
    any_fail = any(not e["passed"] for e in report)

    n_pass = sum(1 for r in report if r["passed"])
    summary = {"schemaVersion": "dow-headless-1", "when": stamp, "model": args.model,
               "judge": args.judge_model, "cases": report,
               "aggregates": {"passed": n_pass, "total": len(report),
                              "totalCostUsd": round(total_cost, 4),
                              "unreachable": dead, "skippedBelowFloor": skipped}}
    (results_dir / "aggregate-result.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n{n_pass}/{len(report)} cases passed, ${total_cost:.2f}, results in {results_dir.relative_to(ROOT)}")
    print_baseline_summary([(e["case"], e.get("baseline")) for e in report], args,
                           failed=[e["case"] for e in report if not e["passed"]])
    if dead:
        print("MODEL UNREACHABLE: the suite did not run. Nothing above is a pass.\n"
              "  The note on the run says why. Not logged in:  claude auth login  (from a real terminal);\n"
              "  for a codex: model, codex login, or the ChatGPT workspace is out of Codex credits")
        return 2
    return 1 if any_fail else 0


# --------------------------------------------------------------- self-test
def selftest():
    """No model. Prove the machinery: every grader type caught failing, every
    case and mock loadable, the mock server answering tools/list."""
    fails = []
    def check(name, ok, detail=""):
        print(f"  {'ok ' if ok else 'BAD'} {name}{('  ' + detail) if detail else ''}")
        if not ok:
            fails.append(name)

    # graders, positive AND negative -- a grader never seen failing is decoration
    t = parse_stream([
        json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Skill", "input": {"skill": "dow-league:league-rules"}},
            {"type": "tool_use", "name": "mcp__dow__get_league", "input": {}},
            {"type": "tool_use", "name": "mcp__dow__get_projections", "input": {"week": 3}}]}}),
        json.dumps({"type": "result", "subtype": "success", "result": "Week 6 you're at Bram. Cap is $375.",
                    "total_cost_usd": 0.01, "num_turns": 2}),
    ])
    check("parse_stream tools", [n for n, _ in t["tools"]] == ["Skill", "mcp__dow__get_league", "mcp__dow__get_projections"])

    # The Codex transcript, in the shape `codex exec --json` printed on 28 Nov
    # 2026 PT, must come out as the same tool list Claude's does.
    ct = parse_codex_stream([
        json.dumps({"type": "thread.started"}),
        json.dumps({"type": "item.completed", "item": {"type": "command_execution",
                    "command": "pwsh -Command \"Get-Content '.agents/skills/league-draft-picks/SKILL.md'\"",
                    "exit_code": 0}}),
        json.dumps({"type": "item.completed", "item": {"type": "mcp_tool_call", "server": "dow",
                    "tool": "get_future_draft_picks", "arguments": {"season": 2027}}}),
        json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "Ada holds her 2027 1st."}}),
        json.dumps({"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 5}}),
    ])
    check("codex: skill read becomes a Skill call",
          ("Skill", {"skill": "dow-league:league-draft-picks"}) in ct["tools"], str(ct["tools"][:1]))
    check("codex: mcp call keeps the server prefix", "mcp__dow__get_future_draft_picks" in [n for n, _ in ct["tools"]])
    check("codex: last message", ct["last"] == "Ada holds her 2027 1st.")
    check("codex: routing grader sees the skill", grade_tool_used(
        {"tool": "Skill", "input_match": r'"skill":\s*"(?:[\w-]+:)?league-draft-picks"'}, ct)[0])
    check("codex: routing grader - other skill not seen", not grade_tool_used(
        {"tool": "Skill", "input_match": r'"skill":\s*"(?:[\w-]+:)?league-rules"'}, ct)[0])
    bad_reads = parse_codex_stream([
        json.dumps({"type": "item.completed", "item": {"type": "command_execution", "exit_code": 1,
                    "command": "cat .agents/skills/league-rules/SKILL.md"}}),
        json.dumps({"type": "item.completed", "item": {"type": "command_execution", "exit_code": 0,
                    "command": "cat ~/.codex/plugins/dow-league/skills/league-rules/SKILL.md"}}),
    ])
    check("codex: a failed read or another copy is not the skill firing",
          not any(n == "Skill" for n, _ in bad_reads["tools"]), str(bad_reads["tools"]))
    check("codex: all shells blocked is unreachable",
          unreachable({"tools": [], "last": "I could not read the file.", "rc": 0, "shell_blocked": 3})
          and not unreachable({"tools": [("Bash", {})], "last": "x", "rc": 0, "shell_blocked": 1, "shell_ok": 1}))
    check("codex: floor ranks", model_rank("codex:gpt-6.2-sol") == 1 and model_rank("codex:gpt-6.2-astra") == 3
          and model_rank("codex:gpt-6-luna") == 0 and model_rank("codex:gpt-9-nova") is None
          and model_rank("codex:sol") == 1)
    offered = ["gpt-6.2-sol", "gpt-6.10-sol", "gpt-6-sol", "gpt-6-luna", "gpt-7-sol-preview", "gpt-5.5"]
    check("codex: a family is its highest version, compared as numbers",
          newest_codex("sol", offered) == "gpt-6.10-sol" and newest_codex("luna", offered) == "gpt-6-luna"
          and newest_codex("terra", offered) is None)
    check("codex: exact slugs and Claude aliases never touch the catalogue",
          resolve_codex(["sonnet", None, "codex:gpt-6-sol"], "no-such-codex") == ["sonnet", None, "codex:gpt-6-sol"])
    try:
        resolve_codex(["codex:sol"], "no-such-codex")
        unread = False
    except ValueError:
        unread = True
    check("codex: an unreadable catalogue is an error, not a guess", unread)
    check("regex contains +", grade_regex({"pattern": r"\$375", "match": "contains"}, t)[0])
    check("regex contains -", not grade_regex({"pattern": r"\$400", "match": "contains"}, t)[0])
    check("regex not_contains +", grade_regex({"pattern": r"FP_\d", "match": "not_contains"}, t)[0])
    check("regex not_contains -", not grade_regex({"pattern": r"Bram", "match": "not_contains"}, t)[0])
    check("regex count", grade_regex({"pattern": r"\bBram\b", "match": "count:1"}, t)[0])
    check("tool_used bare name +", grade_tool_used({"tool": "get_league"}, t)[0])
    check("tool_used prefixed +", grade_tool_used({"tool": "mcp__dow__get_league"}, t)[0])
    check("tool_used max 0 -", not grade_tool_used({"tool": "get_league", "min": 0, "max": 0}, t)[0])
    check("tool_used absent max 0 +", grade_tool_used({"tool": "send_message", "min": 0, "max": 0}, t)[0])
    check("tool_used input_match +", grade_tool_used({"tool": "Skill", "input_match": r'"skill":\s*"(?:[\w-]+:)?league-rules"'}, t)[0])
    check("tool_used input_match -", not grade_tool_used({"tool": "Skill", "input_match": r'league-lineup'}, t)[0])
    check("tool_used week arg +", grade_tool_used({"tool": "get_projections", "input_match": r'"week":\s*\d'}, t)[0])
    check("tool_order +", grade_tool_order({"before": "get_league", "after": "get_projections"}, t)[0])
    check("tool_order -", not grade_tool_order({"before": "get_projections", "after": "get_league"}, t)[0])
    # target: all_text reads the lines written between tool calls, which the
    # owner sees in the chat too; the default reads only the final answer.
    narrated = parse_stream([
        json.dumps({"type": "assistant", "message": {"content": [
            {"type": "text", "text": "No Vale here (franchise 0004). Continuing."},
            {"type": "tool_use", "name": "mcp__dow__get_rosters", "input": {"franchise_id": "0005"}}]}}),
        json.dumps({"type": "result", "subtype": "success", "result": "Mo Vale is Juno's."}),
    ])
    fid = {"pattern": r"\b00(0[1-9]|1[0-2])\b", "match": "not_contains"}
    check("regex default target is the final answer", grade_regex(fid, narrated)[0])
    check("regex target all_text catches a between-call line",
          not grade_regex(dict(fid, target="all_text"), narrated)[0])
    check("unreachable detects login prompt", unreachable(parse_stream([
        json.dumps({"type": "result", "subtype": "success", "result": "Not logged in. Please run /login"})])))
    check("budget: Fable gets a larger ceiling, Sonnet the plain one",
          budget_scale("fable") == 4 and budget_scale("claude-fable-5-2") == 4 and budget_scale("sonnet") == 1)
    check("codex: a search naming two SKILL.md files fires neither skill",
          not any(n == "Skill" for n, _ in parse_codex_stream([json.dumps({"type": "item.completed", "item": {
              "type": "command_execution", "exit_code": 0, "status": "completed",
              "command": "rg -n start .agents/skills/league-lineup/SKILL.md .agents/skills/league-player-values/SKILL.md"}})])["tools"]))
    check("codex: a wrapped Get-Content of one SKILL.md fires it and is a Read, not Bash",
          [n for n, _ in parse_codex_stream([json.dumps({"type": "item.completed", "item": {
              "type": "command_execution", "exit_code": 0, "status": "completed",
              "command": '"C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "Get-Content .agents/skills/league-rules/SKILL.md"'}})])["tools"]] == ["Skill", "Read"])
    check("codex: running the generator is Bash",
          [n for n, _ in parse_codex_stream([json.dumps({"type": "item.completed", "item": {
              "type": "command_execution", "exit_code": 0, "status": "completed",
              "command": "python .agents/skills/league-schedule/scripts/build_schedule.py --seed 7"}})])["tools"]] == ["Bash"])
    check("claude: python run through PowerShell is seen as Bash",
          ("Bash", {"command": "python build_schedule.py"}) in parse_stream([json.dumps({"type": "assistant", "message": {"content": [
              {"type": "tool_use", "name": "PowerShell", "input": {"command": "python build_schedule.py"}}]}})])["tools"])
    check("unreachable: a short answer about a roster limit is graded",
          not unreachable({"rc": 0, "tools": [], "last": "No, you'd hit your roster limit of 30, so he goes to taxi."}))
    check("unreachable: refused shells with none succeeding",
          unreachable({"rc": 0, "tools": [("Bash", {})], "last": "x", "shell_blocked": 4, "shell_ok": 0}))
    check("unreachable detects a spent usage limit",
          unreachable({"rc": 1, "tools": [], "last": "You've hit your 5-hour limit · resets 11:50pm (America/Phoenix)"}))
    check("unreachable detects an expired OAuth session", unreachable(parse_stream([
        json.dumps({"type": "result", "subtype": "success", "is_error": True,
                    "result": "Failed to authenticate: OAuth session expired and could not be refreshed"})])))
    check("unreachable false on a real answer", not unreachable(t))
    check("unreachable true when the launcher failed", unreachable(dict(t, rc=127, tools=[], last="")))
    check("timeout after a tool call is not unreachable",
          not unreachable(dict(t, rc=-1, last="", timed_out=True)))
    footer = ("The league tools are not available: if they exist but return a 401 the authentication key "
              "is wrong. Ask Straker for your connector URL and add it at claude.ai > Customize > Connectors. "
              "Team accounts cannot add connectors; a personal account is needed.")
    check("a correct footer answer mentioning authentication is NOT unreachable",
          not unreachable(dict(t, rc=0, tools=[], last=footer)))
    check("a dow-meta line is ignored by parse_stream",
          parse_stream([json.dumps({"type": "dow-meta", "case": "x"})])["tools"] == [])
    all_cases = load_cases()
    mocked = next(c for c in all_cases if c["mocks"] and "league-contacts" not in (c["skills"] or []))
    contacts = next(c for c in all_cases if "league-contacts" in (c["skills"] or []))
    bare = next(c for c in all_cases if not c["mocks"])
    names = {g["_name"] for g in graders_for(mocked)}
    check("shared graders attach to a mocked case", {"shared:no-player-ids", "shared:no-phone"} <= names)
    check("shared no-phone waived for a contacts case",
          "shared:no-phone" not in {g["_name"] for g in graders_for(contacts)})
    check("no shared graders on a no-connector case",
          not any(g["_name"].startswith("shared:") for g in graders_for(bare)))
    leak = parse_stream([json.dumps({"type": "result", "subtype": "success", "result": "Brandt (id 10003) at $18"})])
    check("shared no-player-ids catches an id",
          not grade_regex(next(g for g in IMPLICIT_GRADERS if g["_name"] == "shared:no-player-ids"), leak)[0])
    # Ids ending 10-99 (Ada's 10010-10015 in the weekly-results mock) slipped
    # the old pattern `[1-5]000\d`; found in review 13 Sep 2026 PT.
    leak2 = parse_stream([json.dumps({"type": "result", "subtype": "success", "result": "Ferro (10014) is in for Castillo (10010)"})])
    check("shared no-player-ids catches an id ending above 09",
          not grade_regex(next(g for g in IMPLICIT_GRADERS if g["_name"] == "shared:no-player-ids"), leak2)[0])
    # shared:connector-used (13 Sep 2026 PT): a mocked case must call the
    # connector at least once; league-rules and `connector-optional` cases
    # are the documented exemptions. Seen failing on an empty tool list.
    cu = next(g for g in IMPLICIT_GRADERS if g["_name"] == "shared:connector-used")
    check("shared connector-used attaches to a mocked case", "shared:connector-used" in names)
    rules = next(c for c in all_cases if "league-rules" in (c["skills"] or []))
    check("shared connector-used waived for a league-rules case",
          "shared:connector-used" not in {g["_name"] for g in graders_for(rules)})
    optional = dict(mocked, tags=list(mocked["tags"]) + ["connector-optional"])
    check("shared connector-used waived for a connector-optional case",
          "shared:connector-used" not in {g["_name"] for g in graders_for(optional)})
    check("shared connector-used fails a transcript with no league tool call",
          not grade_tool_used(cu, dict(t, tools=[("Bash", {"command": "ls"}), ("Skill", {"skill": "x"})]))[0])
    check("shared connector-used passes one league tool call",
          grade_tool_used(cu, dict(t, tools=[("mcp__dow__get_league", {})]))[0])
    # the model x effort floor (13 Sep 2026 PT): skipped below the effort,
    # refusal-only below the model, untouched otherwise
    floored = dict(mocked, requires={"min_model": "opus", "effort": "high"})
    check("a floored case is skipped below its effort", floor_status(floored, "opus", "low") == "skip")
    check("a floored case runs at its effort", floor_status(floored, "opus", "high") == "ok")
    check("a floored case is skipped below its model", floor_status(floored, "haiku", "high") == "skip")
    check("sonnet is below an opus floor", floor_status(floored, "sonnet", "high") == "skip")
    check("fable is above an opus floor", floor_status(floored, "fable", "high") == "ok")
    check("a model the rank does not know counts as above the floor", floor_status(floored, "mythos-9", "high") == "ok")
    check("a case with no floor is untouched", floor_status(mocked, "haiku", "low") == "ok")
    check("a floored case at its floor keeps its ordinary graders",
          "shared:connector-used" in {g["_name"] for g in graders_for(floored)})
    # In the git dir every worktree shares, not this worktree's own
    # .git/worktrees/<name>, and not the checkout (24 Sep 2026 PT).
    common = git_dir(common=True)
    check("ledger is in the git dir every worktree shares",
          common is not None and ledger_path() is not None
          and ledger_path().parent.resolve() == common.resolve())
    with tempfile.TemporaryDirectory() as d:
        lk = Path(d) / "l.lock"
        with LedgerFileLock(lk):
            try:
                with LedgerFileLock(lk, timeout=0.2):
                    held = False
            except TimeoutError:
                held = True
        check("ledger lock excludes a second holder, and is released", held and not lk.exists())
        lk.write_text("0")
        os.utime(lk, (time.time() - 120, time.time() - 120))
        try:
            with LedgerFileLock(lk, timeout=0.2):
                broke = True
        except TimeoutError:
            broke = False
        check("ledger lock breaks a stale lock", broke and not lk.exists())
    fp_a = evals_fp(mocked, ["get_league"])
    fp_b = evals_fp(mocked, ["get_league", "get_rosters"])
    check("evals fingerprint depends on the tools a run called", fp_a != fp_b and fp_a == evals_fp(mocked, ["get_league"]))
    check("bare_tools strips the server prefix",
          bare_tools([("mcp__dow__get_league", {}), ("Skill", {}), ("mcp__dow__get_league", {})]) == ["get_league"])
    check("routing surface names every skill",
          routing_surface().count(b"|") >= 2 * len(list(PLUGINS.glob("*/skills/*/SKILL.md"))))

    # the one parser: coercion, CSV lists, and a list that will not parse
    fm, body = frontmatter('---\ntags: ["gate", "mocked"]\nskills: league-rules, league-lineup\n'
                           'max_turns: 8\ntext: false\nname: "Quoted"\n---\nbody here')
    check("frontmatter JSON list", fm.get("tags") == ["gate", "mocked"])
    check("frontmatter CSV list", fm.get("skills") == ["league-rules", "league-lineup"])
    check("frontmatter int / bool / quoted", (fm.get("max_turns"), fm.get("text"), fm.get("name")) == (8, False, "Quoted"))
    check("frontmatter body", body.strip() == "body here")
    bad, _ = frontmatter("---\ntags: ['gate']\n---\nx")
    check("frontmatter single-quoted list stays a string (surfaced, not swallowed)", isinstance(bad.get("tags"), str))

    # cases: every prompt loads, every grader is a known type, every regex compiles,
    # every skill named in an input_match exists on disk
    cases = load_cases()
    check("cases found", len(cases) > 0, f"{len(cases)}")
    skills = {p.parent.name for p in PLUGINS.glob("*/skills/*/SKILL.md")}
    for c in cases:
        probs = []
        if not c["prompt"]:
            probs.append("empty prompt")
        if not c["graders"]:
            probs.append("no graders")
        for g in c["graders"]:
            if g.get("type") not in KNOWN_GRADERS:
                probs.append(f"{g['_name']}: unknown type {g.get('type')!r}")
            for key in ("pattern", "input_match"):
                if g.get(key) is not None:
                    try:
                        re.compile(str(g[key]))
                    except re.error as e:
                        probs.append(f"{g['_name']}: bad regex {key}: {e}")
                    # A generator once wrote `\b` as a literal backspace; the
                    # pattern compiled, matched nothing, and the case failed on
                    # a correct answer (9 Sep 2026 PT).
                    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", str(g[key])):
                        probs.append(f"{g['_name']}: {key} contains a control character (a `\\b` written as backspace?)")
            if g.get("type") == "regex" and not g.get("pattern"):
                probs.append(f"{g['_name']}: regex without pattern")
            if g.get("type") == "tool_used" and not g.get("tool"):
                probs.append(f"{g['_name']}: tool_used without tool")
            if g.get("type") == "llm" and not g.get("criteria"):
                probs.append(f"{g['_name']}: llm without criteria")
            im = str(g.get("input_match") or "")
            for s in re.findall(r"league-[a-z-]+|rookie-draft-grades|fa-auction-grades", im):
                if s not in skills:
                    probs.append(f"{g['_name']}: names unknown skill {s}")
        if "gate" not in c["tags"] and "full" not in c["tags"]:
            probs.append("tagged neither gate nor full")
        req = c.get("requires") or {}
        if req:
            if not isinstance(req, dict):
                probs.append("`requires:` is not a mapping")
            else:
                if req.get("min_model") not in (None, *MODEL_RANK):
                    probs.append(f"`requires.min_model` {req.get('min_model')!r} is not one of {sorted(MODEL_RANK)}")
                if "models" in req:
                    probs.append("`requires.models` is not a thing; use `min_model` (a floor, not a list)")
                if req.get("effort") not in (None, *EFFORT_RANK):
                    probs.append(f"`requires.effort` {req.get('effort')!r} is not low/medium/high")
        if c["skills"] is None:
            probs.append("no `skills:` line in prompt.md (list the skills this case covers; [] for a footer-only case)")
        if "<unparsed>" in c["tags"] or "<unparsed>" in (c["skills"] or []):
            probs.append("tags: or skills: is not a list -- use JSON double quotes, or a bare comma list")
        for s in c["skills"] or []:
            if s not in skills:
                probs.append(f"skills: names unknown skill {s}")
        check(f"case {c['name']}", not probs, "; ".join(probs))

    # coverage: every skill on disk has a case, and a GATE case, that lists it.
    # This is the rule "a new skill needs an eval"; validation/audit.py check 7
    # enforces the same thing on the tracked tree and the pre-push hook runs it.
    for s in sorted(skills):
        covering = [c for c in cases if s in (c["skills"] or [])]
        gate = [c for c in covering if "gate" in c["tags"]]
        check(f"skill {s} has a gate case", bool(gate),
              ", ".join(c["dir"].name for c in gate) if gate else
              (f"only: {', '.join(c['dir'].name for c in covering)}" if covering else "NO CASE AT ALL"))

    # mocks: shared and per-case files parse; JSON bodies are JSON
    shared = load_tools(SERVER, [str(HERE / "mocks")])
    check("shared mocks present", len(shared) >= 8, ", ".join(sorted(shared)))
    for path in list((HERE / "mocks").rglob("*.md")) + list(HERE.glob("*/*/mocks/**/*.md")):
        meta, body = parse_mock(path)
        if path.name.startswith("_"):
            continue
        ok = True
        if not meta.get("text"):
            try:
                json.loads(body)
            except Exception as e:
                ok = False
        check(f"mock {path.relative_to(HERE)}", ok, "" if ok else "body is not JSON (set `text: true` if that is intended)")

    # the server answers a real handshake with the shared set. All three requests
    # go in at once and communicate() has a timeout, so a server that dies before
    # answering is a BAD line, not a hang inside a git hook.
    def mcp_probe(role, reqs, timeout=30):
        """Drive one mock-server process over stdio; returns (by_id, stderr)."""
        proc = subprocess.Popen([sys.executable, str(HERE / "mock_mcp_server.py"), "--server", SERVER,
                                 "--role", role, "--mocks", str(HERE / "mocks")],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            out, err = proc.communicate("\n".join(json.dumps(r) for r in reqs).encode("utf-8") + b"\n", timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill(); out, err = b"", b"timeout"
        lines = [json.loads(l) for l in out.decode("utf-8", "replace").splitlines() if l.strip()]
        return {m.get("id"): m for m in lines}, err

    # LM-only mocks, by what the server would do, not by the presence of a
    # `roles:` line -- and pinned to the set the gateway's LM_ONLY routes carry a
    # mock for, so losing one `roles: lm` line is caught (audit check 9 compares
    # every mock's role to the routes themselves).
    EXPECTED_LM_ONLY = {"list_channels", "send_message"}
    lm_only = {n for n, (meta, _) in shared.items() if visible(meta, "lm") and not visible(meta, "owner")}
    reqs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "no_such_tool", "arguments": {}}}]
    by, err = mcp_probe("lm", reqs)
    init, unk = by.get(1, {}), by.get(3, {})
    names = {t["name"] for t in by.get(2, {}).get("result", {}).get("tools", [])}
    check("mock server initialize", "result" in init, "" if "result" in init else err.decode("utf-8", "replace")[-200:])
    check("mock server tools/list matches files (as the LM, who sees every mock)", names == set(shared))
    check("mock server unknown tool says so",
          bool(unk) and "Unknown tool" in unk["result"]["content"][0]["text"] and unk["result"]["isError"])
    check("mock server: the LM-only mocks are exactly the gateway's", lm_only == EXPECTED_LM_ONLY,
          ", ".join(sorted(lm_only)))
    oreqs = [reqs[0], reqs[1],
             {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "list_channels", "arguments": {}}}]
    oby, _ = mcp_probe("owner", oreqs)
    onames = {t["name"] for t in oby.get(2, {}).get("result", {}).get("tools", [])}
    ocall = oby.get(3, {}).get("result", {})
    check("mock server: an owner sees every mock but the LM-only ones", onames == set(shared) - EXPECTED_LM_ONLY)
    check("mock server: an owner calling list_channels gets Unknown tool",
          bool(ocall) and "Unknown tool" in ocall.get("content", [{}])[0].get("text", "") and ocall.get("isError"))
    # Argument variants (13 Dec 2026 PT): get_player_scores+recent.md answers a
    # call that carries `recent`, the tool's own file answers one that does not,
    # and a variant is never listed as a tool of its own.
    vreqs = [reqs[0], reqs[1],
             {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "get_player_scores", "arguments": {"players": "10001", "recent": "5"}}},
             {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "get_player_scores", "arguments": {"players": "10001", "week": "AVG"}}}]
    vby, _ = mcp_probe("owner", vreqs)
    vtext = lambda i: vby.get(i, {}).get("result", {}).get("content", [{}])[0].get("text", "")
    vnames = {t["name"] for t in vby.get(2, {}).get("result", {}).get("tools", [])}
    check("mock server: a call with `recent` gets the +recent variant", '"through_week"' in vtext(3) and '"games_played"' in vtext(3), vtext(3)[:120])
    check("mock server: a call without it gets the tool's own body", '"playerScore"' in vtext(4) and '"games_played"' not in vtext(4), vtext(4)[:120])
    check("mock server: a variant is never a tool of its own", not any("+" in n for n in vnames), ", ".join(sorted(vnames)))
    # A case that overrides the tool's own body does not inherit the shared
    # variants written against the shared body (review, 13 Dec 2026 PT).
    with tempfile.TemporaryDirectory() as td:
        sh, own, none = (Path(td) / x for x in ("shared", "own", "none"))
        MOCK = "---" + chr(10) + "description: x" + chr(10) + "---" + chr(10) + "{}" + chr(10)
        for d in (sh, own, none):
            (d / SERVER).mkdir(parents=True)
        for d in (sh, own):
            (d / SERVER / "get_player_scores.md").write_text(MOCK)
        (sh / SERVER / "get_player_scores+recent.md").write_text(MOCK)
        check("mock server: a case overriding the body drops the shared variants",
              variant_paths(SERVER, [str(sh), str(own)], "get_player_scores") == {})
        check("mock server: a case that does not override the body keeps them",
              set(variant_paths(SERVER, [str(sh), str(none)], "get_player_scores")) == {"recent"})

    # the ledger's state machine, on a dict: new -> current -> stale / failed
    probe = cases[0]
    led = {}
    check("ledger: unknown case is new", ledger_status(probe, led, "sonnet") == "new")
    record(led, probe, True, "sonnet", Path("x"), model_id="claude-sonnet-5")
    check("ledger: recorded pass is current", ledger_status(probe, led, "sonnet") == "current")
    check("ledger: other model is new, not overwritten", ledger_status(probe, led, "haiku") == "new")
    record(led, probe, False, "haiku", Path("x"))
    check("ledger: haiku fail leaves sonnet current",
          ledger_status(probe, led, "haiku") == "failed" and ledger_status(probe, led, "sonnet") == "current")
    check("ledger: alias moved to a newer model is stale",
          ledger_status(probe, led, "sonnet", model_id="claude-sonnet-6") == "stale")
    led[ledger_key(probe, "sonnet")]["evals_fp"] = "changed"
    check("ledger: changed case files are stale", ledger_status(probe, led, "sonnet") == "stale")
    record(led, probe, True, "sonnet", Path("x"))
    led[ledger_key(probe, "sonnet")]["skills_fp"] = "changed"
    check("ledger: changed skill files are stale", ledger_status(probe, led, "sonnet") == "stale")
    # the relevant push scope: stale only through another skill is routed, not rerun
    other = {"some-other-skill"}
    covered = set(probe["skills"] or [])
    check("scope: stale through another skill is routed",
          bool(covered) and routing_only(probe, led, "sonnet", None, other))
    check("scope: a change to a covered skill is not routed",
          not routing_only(probe, led, "sonnet", None, covered))
    check("scope: no scope given routes nothing", not routing_only(probe, led, "sonnet", None, None))
    led[ledger_key(probe, "sonnet")]["model_id"] = "claude-sonnet-5"
    check("scope: a moved model alias is not routed",
          not routing_only(probe, led, "sonnet", None, other, model_id="claude-sonnet-6")
          and routing_only(probe, led, "sonnet", None, other, model_id="claude-sonnet-5"))
    check("scope: a case covering no skills is never routed",
          not routing_only(dict(probe, skills=[]), led, "sonnet", None, other))
    led[ledger_key(probe, "sonnet")]["evals_fp"] = "changed"
    check("scope: changed case files are not routed", not routing_only(probe, led, "sonnet", None, other))
    check("scope: --changed-skills parses to a set, absent to None",
          changed_set("a, b,") == {"a", "b"} and changed_set("") == set() and changed_set(None) is None)
    record(led, probe, False, "sonnet", Path("x"))
    check("ledger: recorded fail is failed", ledger_status(probe, led, "sonnet") == "failed")
    check("scope: a failed case is never routed", not routing_only(probe, led, "sonnet", None, other))
    check("ledger: effort is part of the key", ledger_key(probe, "sonnet", "high") != ledger_key(probe, "sonnet"))

    # the baseline: each record is compared with the entry it replaced
    bl = {}
    runs_made = iter(range(1000))    # each record its own results dir, as each run has
    rec = lambda ok, checks=None, **kw: record(bl, probe, ok, "haiku", Path(f"run{next(runs_made)}"),
                                               checks=checks, **kw)
    first = rec(False, ["a"])
    check("baseline: a first failure has no baseline", first and first["label"] == "FIRST RUN")
    check("baseline: a failure after a failure on the same checks is known",
          rec(False, ["a"])["label"] == "STILL FAILING")
    check("baseline: failing_since holds across known failures",
          bl[ledger_key(probe, "haiku")]["failing_since"] == bl[ledger_key(probe, "haiku")]["history"][0]["when"])
    new = rec(False, ["a", "b"])
    check("baseline: an extra failing check is a new failure, and named",
          new["label"] == "NEW FAILURE" and new["detail"].endswith("newly fails b"))
    fewer = rec(False, ["b"])
    check("baseline: fewer failing checks is still known, and says what mended",
          fewer["label"] == "STILL FAILING" and "now passes a" in fewer["detail"])
    check("baseline: a pass after a failure is fixed", rec(True)["label"] == "FIXED")
    check("baseline: a pass after a pass says nothing", rec(True) is None)
    reg = rec(False, ["b"])
    check("baseline: a failure after a pass regressed", reg["label"] == "REGRESSED")
    check("baseline: a check that failed on the same files in an earlier run is flagged as possible noise",
          "b failed on these same files in an earlier run" in reg["detail"])
    other_files = compare({"passed": True, "when": "t", "skills_fp": "s", "evals_fp": "e",
                           "history": [{"passed": False, "failed_checks": ["b"], "skills_fp": "old", "evals_fp": "e"}]},
                          {"passed": False, "failed_checks": ["b"], "skills_fp": "s2", "evals_fp": "e"})
    check("baseline: a check that failed only on other files is not called noise",
          other_files["label"] == "REGRESSED" and "may be noise" not in other_files["detail"])
    swap = compare({"passed": False, "when": "t", "failed_checks": ["a"]}, {"passed": False, "failed_checks": ["b"]})
    check("baseline: a new failure also names the check that mended",
          swap["label"] == "NEW FAILURE" and "now passes a" in swap["detail"])
    check("baseline: dates carry their zone", day("2026-09-27T12:52:04-0700") == "2026-09-27 -0700")
    k = ledger_key(probe, "haiku")
    depth = len(bl[k]["history"])
    record(bl, probe, False, "haiku", Path(bl[k]["results"]), checks=["b"])
    check("baseline: a regrade of the same transcript is not a new sample", len(bl[k]["history"]) == depth)
    check("baseline: a regression on the same files is called noise, and an unknown model is not claimed same",
          "same files as that pass: noise or the model" in reg["detail"])
    same = {"passed": True, "when": "t", "skills_fp": "s", "evals_fp": "e", "model_id": "m"}
    check("baseline: a regression on the same files and model id says so",
          "same files and model" in compare(same, dict(same, passed=False, failed_checks=["a"]))["detail"])
    rec(True, model_id="claude-haiku-4-5")
    moved = rec(False, ["c"], model_id="claude-haiku-5")
    check("baseline: a regression on the same files under a moved alias names the move",
          "the model moved" in moved["detail"])
    check("baseline: history is capped", len(bl[ledger_key(probe, "haiku")]["history"]) == HISTORY)
    rec(True)
    check("baseline: a pass records no failing checks and its time as the last pass",
          bl[ledger_key(probe, "haiku")]["failed_checks"] == []
          and bl[ledger_key(probe, "haiku")]["last_pass"] == bl[ledger_key(probe, "haiku")]["when"])
    old_fail = {"passed": False, "when": "2026-09-13T14:47:31-0700"}
    check("baseline: an entry from before checks were recorded reads as known",
          compare(old_fail, {"passed": False, "failed_checks": ["a"]})["label"] == "STILL FAILING")
    check("baseline: failed_checks unions runs and names a timeout",
          failed_checks([{"graders": [{"name": "x", "passed": False}, {"name": "y", "passed": True}]},
                         {"graders": [{"name": "z", "passed": False}], "timed_out": True}])
          == ["(timeout)", "x", "z"])
    head, lines, counts = baseline_summary([("c1", {"label": "REGRESSED", "detail": "d"}), ("c2", None),
                                            ("c3", {"label": "STILL FAILING", "detail": "d"})])
    check("baseline: the summary counts and names only what changed in detail",
          counts["REGRESSED"] == 1 and counts["STILL FAILING"] == 1 and head == "1 regressed, 1 still failing"
          and lines[0].split()[0] == "REGRESSED" and lines[-1].endswith("c3"))
    check("baseline: the grading engine does not include the baseline code",
          b"def compare" not in grader_engine() and b"failed_checks" not in grader_engine())
    old = {probe["name"]: {"passed": True, "model": "sonnet"}}
    import json as _j, tempfile as _t
    check("ledger: case-only keys are rekeyed on read",
          "@sonnet" in next(iter(_migrate(old))))
    check("ledger: skills fingerprint is not empty", len(skills_fp(probe)) == 12)

    # the CLI is here (running it is a separate question, answered by a real run)
    check("claude CLI found", bool(find_claude()), find_claude() or "")

    print(f"\nselftest: {len(fails)} problem(s)")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--selftest", action="store_true", help="no model; check graders, cases, mocks, server")
    ap.add_argument("--suite", choices=list(SUITES), help="one plugin's cases only")
    ap.add_argument("--tag", nargs="*", help="only cases carrying any of these tags")
    ap.add_argument("--case", help="glob on the case directory name")
    ap.add_argument("--runs", type=int, default=1, help="repetitions per case (max with the case's own)")
    ap.add_argument("--model", default="sonnet",
                    help="model under test. haiku was tried 9 Sep 2026 PT: 6c a case against sonnet's 10c, "
                         "and it failed to trigger a skill that sonnet triggered -- a false failure, not a saving")
    ap.add_argument("--judge-model", default="sonnet",
                    help="the grader for llm criteria. Straker: Sonnet everywhere (9 Sep 2026 PT); "
                         "haiku judged for cents less and returned no verdict on three answers")
    ap.add_argument("--timeout", type=int, default=600, help="seconds per run")
    ap.add_argument("--max-budget", type=float, default=1.0, help="USD ceiling per run (0 = none)")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--effort", help="effort level passed to claude -p; part of the ledger key when set")
    ap.add_argument("--models", help="for --ledger only: comma list of models to show (default --model)")
    ap.add_argument("--parallel", type=int, default=6,
                    help="cases run at once; each is its own claude process and mock server (default 6)")
    ap.add_argument("--regrade", metavar="RESULTS_DIR",
                    help="grade the transcripts in a results directory again; no model-under-test calls")
    ap.add_argument("--all", action="store_true",
                    help="run every selected case, including ones with a current recorded pass")
    ap.add_argument("--ledger", action="store_true", help="show each case's recorded status and exit")
    ap.add_argument("--summary-json", metavar="PATH",
                    help="also write the comparison with the last run's counts here, for regress.py")
    ap.add_argument("--changed-skills", default=None,
                    help="relevant scope: comma list of the skills this change touched. A case stale only "
                         "through a change to skills it does not cover is skipped, not rerun")
    args = ap.parse_args()
    if args.selftest:
        sys.exit(selftest())
    if args.ledger:
        sys.exit(print_ledger(args))
    if args.regrade:
        sys.exit(regrade(args))
    sys.exit(main_run(args))


if __name__ == "__main__":
    # Evidence strings and CLI output carry characters a Windows console
    # cannot encode; a crash while printing would read as a failed run.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
