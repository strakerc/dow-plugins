#!/usr/bin/env python3
"""The regression gate for dow-plugins. Run it before /code-review, and again
against the installed copy after a push.

    python3 validation/regress.py              # free stages: seconds, no model
    python3 validation/regress.py --evals      # + the skill evals tagged gate
    python3 validation/regress.py --evals --full
    python3 validation/regress.py --official   # try `claude plugin eval` instead of the shim

STAGES, in order. Each prints PASS, FAIL or SKIP with a reason; a SKIP is
printed loudly because a check that did not run is not a check that passed.

  1 static     validation/audit.py (nine checks: the seven invariants, the
               header block, mock bodies pinned to worker versions) and
               `claude plugin validate` on the marketplace and both manifests
  2 scripts    validation/script_tests.py -- the four skill scripts on
               synthetic fixtures
  3 backtest   validation/lineup-backtest/, when its fixtures are on disk
               (they are never committed; SKIP otherwise, and say so)
  4 evals-lint validation/evals/run_headless.py --selftest -- every case and
               mock loads, every grader type seen failing, the mock gateway
               answers a handshake. No model.
  5 evals      the skill evals through headless Claude Code. Uses the plan's
               usage window, and minutes; only with --evals. `gate` tag by default, --full for
               everything; only cases not already passed against the current
               files, --all to force.

  --post-push  the after-deployment run. Pushing to main IS the deployment
               here, so what shipped is origin/main: this fetches, refuses
               unless plugins/ in the working tree is byte-identical to
               origin/main, then runs every eval case. A pass then describes
               the files owners are actually receiving, not a local draft.

  --pre-push   what .githooks/pre-push runs, once per commit being pushed: the
               free stages, then the gate evals if plugins/ differs from what
               the remote has. The runner keeps a per-case ledger in
               .git/dow-evals-ledger.json: a case's pass stays valid while the
               skills it covers, its own files and the shared mocks are
               unchanged, and only new, failed or stale cases are run. So the
               usual order (regress, /code-review, regress --evals, fix, rerun
               the failures, push) pays for each case once, and the push after
               a local merge pays nothing. --evals --all forces every case.

  SCOPE        Straker's push choice (CLAUDE.md, "The push choice"), from
               --scope or the DOW_EVAL_SCOPE environment variable, so it
               reaches the hook through `DOW_EVAL_SCOPE=relevant git push`:
               unset   every new, failed or stale case (the strict default)
               relevant  only cases covering a skill this change touched,
                         plus new and failed ones; a case stale only through
                         another skill's edit is skipped
               bypass  pre-push only: the free stages run, the evals do not
               A push never needs --no-verify, which skips the free stages too.

EXIT CODES
  0  every required stage ran and passed
  1  a stage failed
  2  the evals could not run (CLI not logged in, model unreachable)
  3  incomplete: plugins/ has changed against origin/main and --evals was
     not given. The free stages passed, but the gate for a skill change is
     the evals, and this exit stops "regress.py passed" from being said
     about a run that never asked the model anything.

Why the gate is an exit code and not a note: every bug this project has
shipped came from a check that reported clean while never running.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time, types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
# `claude plugin validate` prints symbols a Windows console cannot encode, and a
# crash while echoing a tool's output would look exactly like that tool failing.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
PY = sys.executable
CLAUDE = shutil.which("claude") or str(Path.home() / ".local" / "bin" / "claude")
sys.path.insert(0, str(Path(__file__).resolve().parent / "evals"))
from run_headless import codex_family, find_codex, is_codex, resolve_codex   # the binary and names the runner itself uses
CODEX = find_codex() or "codex"
EARLY_ACCESS = re.compile(r"^`plugin eval` is currently in early access\s*$", re.M)
# The matrix every eval run covers: models x efforts. Owners on claude.ai may
# be on any model at any effort, so the cases run under each combination, and
# EVERY combination gates: a case passes only when it passes under all of
# them, a failure under one is a failure of the case, and the fix is verified
# under all (the fingerprint makes every entry stale). Straker's standing
# rules, 10 Sep 2026 PT: "treat a failure in a single model as a failure in
# all" and "the matrix just needs to test low and high, always. not one or the
# other." claude-fable-5-1 joins the models when the weekly window allows.
# Measured the same day: sonnet passed 22/22 at default effort and 17/22 at
# low with identical prose -- effort is a real variable, which is why both
# ends are tested rather than one.
#
# REPORT_MODELS run under the same matrix and print the same per-case lines,
# but a failure under them is a NOTE, not a FAIL: it never blocks a push.
# haiku is there because, measured 10 Sep 2026 PT, it loads the skill only
# once the connector's tool descriptions name it (dowgateway 1.6.5) and then
# still misses five cases per effort that sonnet and opus pass on the same
# prose -- a capability gap, not a regression signal. Straker's fallback,
# chosen after that lever was tried: "Haiku runs and reports but does not
# gate." Move it to gating by taking it out of REPORT_MODELS.
#
# OPENAI CODEX JOINED THE MATRIX 28 Nov 2026 PT, when the plugins started
# installing in Codex too. A `codex:` model runs through `codex exec`
# (run_headless.py, "codex"). The newest model of each family Codex offers:
# Astra (OpenAI's flagship, priced like Fable), Sol (its everyday model,
# priced like Sonnet), Terra and Luna (its efficient tiers; Luna the
# cheapest). Straker's bar, the same day: "the lowest tier model is
# report-only, but the others block" -- Luna sits where haiku does. Older
# versions in Codex's picker are not tested: members pick the newest, and
# OpenAI retires the old ones from Codex on a schedule. No version is written
# here (Straker, 29 Dec 2026 PT): `codex:sol` is resolved to the newest Sol the
# codex CLI offers when a run starts (run_headless.py, resolve_codex). A new
# version has no passes yet, so its first run covers every case.
#
# PREMIUM, OPT-IN (Straker, 28 Nov 2026 PT): "Claude should run Fable as
# well. Just use the latest version (no pinned version). If cost is an issue,
# have Fable and Astra be opt-in." `fable` is the CLI alias, so it follows the
# newest Fable (claude-fable-5-2 that day). The two flagships are the costliest
# rows by far, so they run only when asked: --premium, or DOW_EVAL_PREMIUM=1
# (how it reaches the pre-push hook), and the push question asks every time.
# When they run, they gate like any other model.
CLAUDE_MODELS = "haiku,sonnet,opus"
CODEX_MODELS = "codex:sol,codex:terra,codex:luna"
PREMIUM_MODELS = "fable,codex:astra"
DEFAULT_MODELS = f"{CLAUDE_MODELS},{CODEX_MODELS}"
REPORT_MODELS = "haiku,codex:luna"
DEFAULT_EFFORTS = "low,high"
# ORDER AND FAIL-FAST. Straker, 13 Sep 2026 PT, after a day in which every red
# matrix kept running its remaining stages on combinations that were going to
# be rerun after the fix anyway: gating combinations run cheapest first
# (Claude before Codex from 13 Dec 2026 PT; see matrix_cost),
# report models last, and the matrix STOPS at the first gating stage that
# fails. Nothing is lost by stopping -- the ledger holds only passes, so the
# combinations that did not run stay unverified and run on the next --evals
# once the failure is fixed; what is saved is the rest of a matrix spent on
# rows a fix would stale. --post-push turns fail-fast off, because the point
# of that run is the record under every combination. --no-fail-fast does the
# same by hand. The cost table is relative, from per-case costs measured that
# day (sonnet low ~0.2, sonnet high ~0.35, opus low ~0.5, opus high ~0.7,
# haiku ~0.1); a model it does not know sorts last within its family.
MODEL_COST = {"haiku": 1, "sonnet": 3, "opus": 6, "fable": 12,
              # Codex runs come off the ChatGPT plan's Codex limits, not
              # dollars; ordered by OpenAI list price relative to the above.
              "codex:luna": 0.5, "codex:terra": 1.5, "codex:sol": 3, "codex:astra": 12}
EFFORT_COST = {"low": 1.0, "medium": 1.4, "high": 1.7}
GATE_MODEL = "sonnet"       # the default for a single-model run and for regrades
DEFAULT_EFFORT = "low"      # the default for a single run (--efforts '')

results = []   # (stage, status, detail)


def say(stage, status, detail=""):
    results.append((stage, status, detail))
    flag = {"PASS": "PASS", "FAIL": "FAIL", "SKIP": "SKIP  <-- did not run",
            "NOTE": "NOTE  <-- reports, does not gate"}[status]
    print(f"\n[{flag}] {stage}" + (f": {detail}" if detail else ""))


def print_summary(label):
    print("\n" + "=" * 64)
    for stage, status, detail in results:
        print(f"  {status:<4}  {stage:<22} {detail}")
    print(f"\nRESULT: {label}")


def run(cmd, timeout=3600, **kw):
    """Run a child and always return an object with returncode/stdout/stderr.

    A launcher that cannot start (an npm `claude.cmd` shim on Windows is not a
    program CreateProcess can run) or a hang must read as a failed stage, not
    a traceback out of a git hook.
    """
    print(f"$ {' '.join(str(c) for c in cmd)}")
    t0 = time.time()
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    try:
        p = subprocess.run(cmd, text=True, encoding="utf-8", errors="replace", env=env,
                           stdin=subprocess.DEVNULL, capture_output=kw.pop("capture", False),
                           timeout=timeout, **kw)
    except OSError as e:
        p = types.SimpleNamespace(returncode=127, stdout="", stderr=f"could not start {cmd[0]}: {e}")
        print(p.stderr)
    except subprocess.TimeoutExpired:
        p = types.SimpleNamespace(returncode=124, stdout="", stderr=f"timed out after {timeout}s")
        print(p.stderr)
    p.seconds = round(time.time() - t0, 1)
    return p


def git(*a):
    p = subprocess.run(["git", *a], capture_output=True, text=True, timeout=120)
    return p.returncode, p.stdout.strip()


# ------------------------------------------------------------------ stages
def stage_static():
    p = run([PY, "validation/audit.py"])
    ok = p.returncode == 0
    for target in (".", "plugins/dow-league", "plugins/dow-league-lm"):
        q = run([CLAUDE, "plugin", "validate", target], capture=True, timeout=300)
        print((q.stdout or "").strip()[-400:])
        if q.returncode != 0:
            ok = False
            print((q.stderr or "").strip()[-400:])
    say("static", "PASS" if ok else "FAIL", "audit.py and plugin validate")


def stage_scripts():
    p = run([PY, "validation/script_tests.py"], capture=True)
    tail = (p.stderr or p.stdout).strip().splitlines()[-3:]
    print("\n".join(tail))
    say("scripts", "PASS" if p.returncode == 0 else "FAIL", " / ".join(tail[-1:]))


def stage_backtest():
    d = ROOT / "validation" / "lineup-backtest"
    if not (d / "league.json").is_file():
        say("backtest", "SKIP", "fixtures absent -- see validation/lineup-backtest/README.md to regenerate")
        return
    ok = True
    # Exit codes AND the scripts' own verdict lines: both scripts exited 0 on a
    # gate failure until 9 Sep 2026 PT, and the stage read that as a pass.
    verdicts = {"backtest.py": "ALL HARD GATES PASS", "adversarial.py": "ALL ADVERSARIAL CHECKS PASS"}
    for script, verdict in verdicts.items():
        p = run([PY, script], cwd=d, capture=True)
        print("\n".join((p.stdout or "").strip().splitlines()[-4:]))
        if p.returncode != 0 or verdict not in (p.stdout or ""):
            ok = False
            print(f"  {script}: exit {p.returncode}, verdict line {'present' if verdict in (p.stdout or '') else 'MISSING'}")
    say("backtest", "PASS" if ok else "FAIL", "league-lineup back-test and adversarial run")


def stage_evals_lint():
    p = run([PY, "validation/evals/run_headless.py", "--selftest"])
    say("evals-lint", "PASS" if p.returncode == 0 else "FAIL", "cases, graders, mocks, mock gateway")


# ------------------------------------------------------- change detection
SCOPES = ("relevant", "bypass")


def changed_skills(base, head=None):
    """The skill directory names under plugins/ that differ between `base`
    and `head` (the working tree, plus untracked files, when head is None).
    None when anything else under plugins/ changed -- a manifest or a plugin
    README can affect every skill, so the relevant scope cannot narrow it."""
    rc, diff = git("diff", "--name-only", base, *([head] if head else []), "--", "plugins/")
    if rc != 0:
        return None
    files = diff.splitlines()
    if head is None:
        _, new = git("ls-files", "--others", "--exclude-standard", "--", "plugins/")
        files += new.splitlines()
    names = set()
    for f in filter(None, (x.strip() for x in files)):
        parts = f.split("/")
        if len(parts) < 5 or parts[2] != "skills":
            return None
        names.add(parts[3])
    return names


def apply_scope(args, base, head=None):
    """Set args.changed_skills for the relevant scope, and say what it chose."""
    args.changed_skills = None
    if args.scope != "relevant":
        return
    names = changed_skills(base, head) if base else None
    if names is None:
        print("note: relevant scope falls back to every stale case -- plugins/ changed outside a "
              "skill directory, or the base could not be read")
        return
    args.changed_skills = names
    print("  relevant scope: cases covering " + (", ".join(sorted(names)) or "no skill")
          + ", plus any new or failed case")


def plugins_changed():
    """Has this branch touched plugins/ since it left origin/main? Advisory,
    for the INCOMPLETE exit: merge-base isolates this branch's own work.
    (The hook asks a different question -- will the push change the remote's
    plugins/ -- and diffs the remote tip directly; see pre_push.)"""
    try:
        rc, base = git("merge-base", "HEAD", "origin/main")
        if rc != 0:
            return None
        _, diff = git("diff", "--name-only", base, "--", "plugins/")
        _, wt = git("status", "--porcelain", "--", "plugins/")
        return bool(diff.strip() or wt.strip())
    except Exception:
        return None


def working_plugins_tree():
    """Tree hash of plugins/ as it sits in the working tree, or None if dirty.
    The evals run against the working tree, so a pass can only be recorded
    for a tree that git can name."""
    rc, dirty = git("status", "--porcelain", "--", "plugins/")
    if rc != 0 or dirty:
        return None
    rc, tree = git("rev-parse", "HEAD:plugins")
    return tree if rc == 0 else None


# ---------------------------------------------------------------- evals
def run_eval_cases(args):
    """One run_headless pass for args.model at args.effort. Returns (exit code,
    the baseline line, the names of the cases that failed)."""
    cmd = [PY, "validation/evals/run_headless.py", "--model", args.model,
           "--judge-model", args.judge_model, "--runs", str(args.runs),
           "--parallel", str(args.parallel)]
    if args.effort:
        cmd += ["--effort", args.effort]   # always set: the ledger keys on it
    if not args.full:
        cmd += ["--tag", "gate"]
    if args.case:
        cmd += ["--case", args.case]
    if args.all:
        cmd.append("--all")
    elif getattr(args, "changed_skills", None) is not None:
        cmd += ["--changed-skills", ",".join(sorted(args.changed_skills))]
    # The runner compares each case with its last recorded run; its counts go
    # on this stage's line, so a NOTE says whether anything in it is news.
    fd, summary = tempfile.mkstemp(prefix="dow-baseline-", suffix=".json")
    os.close(fd)
    cmd += ["--summary-json", summary]
    try:
        p = run(cmd, timeout=6 * 3600)
        try:
            doc = json.loads(Path(summary).read_text(encoding="utf-8") or "{}")
        except (OSError, ValueError):
            doc = {}
    finally:
        try:
            os.remove(summary)
        except OSError:
            pass
    # The failed cases, as the runner wrote them; None when it wrote none
    # (it crashed, or it is an older runner), which means no retry.
    failed = doc.get("failed")
    return p.returncode, doc.get("head"), failed


# RETRY ONCE. Straker, 13 Dec 2026 PT ("add the retry of 1 logic"): the same
# prompt gives a different answer on each run and an llm grader is a model
# too, so a case that passes nine runs in ten goes red now and then, and on a
# 12-combination matrix that stopped the gate several times a day on cases
# that passed on an identical rerun. A gating stage that fails reruns its
# failed cases once (the ledger holds only passes, so the rerun is exactly
# those cases). A case that passes on the
# retry passes, and is named FLAKY on the stage line, so a case that keeps
# flaking is seen and fixed rather than retried past. A case that fails twice
# fails. --all and --post-push do not retry: a forced run reruns every case,
# and the post-push run is the record.
def stage_evals(args, gates=True):
    """One model at one effort. `gates=False` is a REPORT_MODELS run: the
    cases run and print exactly as for a gating model, but a failed case is
    a NOTE and the stage returns 0. Unreachable (2) still propagates -- the
    login is shared, so nothing else ran either."""
    rc, baseline, failed = run_eval_cases(args)
    flaky = []
    if rc == 1 and gates and not getattr(args, "all", False):
        if not failed:
            print("  note: no retry -- the runner wrote no failed-case list (it stopped early, crashed, "
                  "or selected no case)")
        else:
            # One rerun, in parallel: the ledger holds only passes, so a plain
            # rerun is exactly the failed cases (plus any case that went stale
            # meanwhile, which is right to run).
            print(f"  retrying {len(failed)} failed case(s) once: {', '.join(failed)}")
            r2, b2, f2 = run_eval_cases(args)
            if r2 == 2:
                rc = 2
            elif r2 in (0, 1) and f2 is not None:
                flaky = [n for n in failed if n not in set(f2 or [])]
                rc = r2
                if b2:
                    baseline = f"{baseline}; on the retry: {b2}" if baseline else f"on the retry: {b2}"
            else:
                # The retry ran nothing it could report (exit 0 with nothing to
                # run, a crash, a timeout): no case counts as passed on it.
                print(f"  note: the retry exited {r2} without a failed-case list; "
                      "the first run's failures stand")
                rc = r2 if r2 not in (0,) else 1
    if rc == 2:
        fix = ("`codex login`, or wait for the ChatGPT plan's Codex limits to reset"
               if str(args.model).startswith("codex:") else
               "`claude auth login` in a real terminal, or wait for the usage limit to reset")
        say("evals", "FAIL", f"model unreachable -- {fix}, then re-run")
        return 2
    label = f"evals[{args.model}@{args.effort}]" if (args.models or args.efforts) else "evals"
    detail = ("headless skill evals, " + ("all cases" if args.full else "gate tag")
              + (", forced" if args.all else
                 ", relevant scope" if getattr(args, "changed_skills", None) is not None
                 else ", stale and failed only"))
    if baseline:
        detail += f"; against the last run: {baseline}"
    if flaky:
        detail += f"; FLAKY (failed, then passed on the retry): {', '.join(flaky)}"
    if rc != 0 and not gates:
        say(label, "NOTE", detail + "; failures reported, not gating")
        return 0
    say(label, "PASS" if rc == 0 else "FAIL", detail)
    return rc


# --------------------------------------------------------------- the CLIs
# The suite depends on two CLIs and pins neither (Straker, 28 Nov 2026 PT:
# "we also don't want to be locked in to particular versions"). Instead of a
# version, each run checks that what it uses is there: the program, a login,
# and every flag the runner passes. The versions found are printed, so a
# result can be traced to the CLI that produced it. `claude` is always needed
# (it also judges the llm graders); `codex` only when a codex: model runs.
CODEX_FLAGS = ("--json", "--ephemeral", "--ignore-user-config", "--skip-git-repo-check", "--sandbox", "--cd",
               "--model", "--config", "--disable")


def cli_preflight(models):
    """[] when every CLI the models need is present, logged in and has the
    flags the runner uses; otherwise one line per problem."""
    probs = []
    p = run([CLAUDE, "--version"], capture=True, timeout=60)
    if p.returncode != 0:
        probs.append("claude CLI not runnable: install Claude Code and run `claude auth login`")
    else:
        print(f"  claude {p.stdout.strip()}")
    if any(m.startswith("codex:") for m in models):
        p = run([CODEX, "--version"], capture=True, timeout=60)
        if p.returncode != 0:
            probs.append("codex CLI not runnable: `npm install -g @openai/codex`, then `codex login`"
                         if CODEX != "codex" or not shutil.which("codex") else
                         "only the npm `codex` shim was found, not the native codex binary it wraps: "
                         "reinstall `@openai/codex` so its platform package is present")
            return probs
        print(f"  {p.stdout.strip()}")
        if run([CODEX, "login", "status"], capture=True, timeout=60).returncode != 0:
            probs.append("codex CLI is not logged in: run `codex login`")
        h = run([CODEX, "exec", "--help"], capture=True, timeout=60)
        missing = [f for f in CODEX_FLAGS if f not in (h.stdout or "")]
        if missing:
            probs.append(f"this codex CLI's `exec` lacks {', '.join(missing)}: the runner needs updating for it")
    return probs


def evals_matrix(args):
    """Every model in args.models under every effort in args.efforts, one
    ledger entry per case per combination, and every combination not in
    args.report_models gates: the worst exit code wins (2 = unreachable beats
    1 = failed). A report model's failures print as NOTE and count 0. Empty
    --models or --efforts falls back to --model / --effort alone."""
    models = [x.strip() for x in (args.models or "").split(",") if x.strip()] or [args.model]
    probs = cli_preflight(models)
    if probs:
        say("clis", "FAIL", "; ".join(probs))
        return 2                       # nothing could run: unreachable, never a pass
    named = models
    try:
        resolved = resolve_codex(named, CODEX)
    except ValueError as e:
        say("clis", "FAIL", str(e))
        return 2
    for a, b in zip(named, resolved):
        if a != b:
            print(f"  {a} is {b[len('codex:'):]}, the newest this codex CLI offers")
    models = list(dict.fromkeys(resolved))
    say("clis", "PASS", "the CLIs every model in the matrix needs are present, logged in, and carry the flags used")
    efforts = [x.strip() for x in (args.efforts or "").split(",") if x.strip()] or [args.effort]
    report = {x.strip() for x in (args.report_models or "").split(",") if x.strip()}
    # `codex:luna` covers whichever Luna runs, resolved or named in full.
    report |= {m for m in models if family_key(m) in report}
    combos = sorted(((m, e) for m in models for e in efforts), key=matrix_cost)
    # Astra runs after everything, report models included (Straker, 28 Nov 2026
    # PT: "Make sure Astra runs last so as not to burn through all of my
    # credits I have on my lower tier plan with OpenAI"). A fail-fast stop
    # anywhere earlier then never reaches it.
    # Fable too, "again at the end" (same evening): the opt-in flagships last.
    last = {m for m in models if "astra" in m.lower() or "fable" in m.lower()}
    gating = [c for c in combos if c[0] not in report and c[0] not in last]
    reporting = [c for c in combos if c[0] in report and c[0] not in last] + \
                [c for c in combos if c[0] in last]
    fail_fast = not getattr(args, "no_fail_fast", False) and not getattr(args, "post_push", False)
    print("  matrix order: " + ", ".join(f"{m}@{e}" for m, e in gating + reporting)
          + ("  (fail-fast: stops at the first red gating stage)" if fail_fast else "  (every stage runs)"))
    primary, primary_effort, worst = args.model, args.effort, 0
    ran = 0
    try:
        for m, e in gating + reporting:
            args.model, args.effort = m, e
            rc = stage_evals(args, gates=m not in report)
            ran += 1
            worst = max(worst, rc)
            if rc != 0 and m not in report and fail_fast:
                left = (gating + reporting)[ran:]
                if left:
                    say("evals", "SKIP", f"fail-fast after {m}@{e}: "
                        + ", ".join(f"{a}@{b}" for a, b in left)
                        + " not run; they run on the next --evals once this is fixed (--no-fail-fast to run them now)")
                break
    finally:
        args.model, args.effort = primary, primary_effort
    return worst


def family_key(model):
    """codex:gpt-6.2-sol -> codex:sol, the name the tables above use."""
    return f"codex:{codex_family(model)}" if is_codex(model) else model


def matrix_cost(combo):
    """Sort key: Claude before Codex, then cheapest combination first.
    Unknown models sort last within their family. Claude first is Straker's,
    13 Dec 2026 PT: the Codex rows come off a plan limit that runs out, so
    they run only once every Claude row is green, and a red Claude row stops
    the matrix before any Codex credit is spent."""
    m, e = combo
    return (m.startswith("codex:"),
            MODEL_COST.get(family_key(m), max(MODEL_COST.values()) + 1) * EFFORT_COST.get(e, 1.5), m, e)


def stage_official(args):
    """Hand the same cases to `claude plugin eval`. UNVERIFIED: that command was
    early access and closed for this account when this was written, so this
    path has never been watched succeeding. It assembles a temp copy of each
    plugin with validation/evals/<plugin>/ as its evals/ directory and the
    shared mocks alongside, runs the command, and reports what it said."""
    ok, any_ran = True, False
    for plugin in ("dow-league", "dow-league-lm"):
        src = ROOT / "validation" / "evals" / plugin
        if not src.is_dir():
            continue
        tmp = Path(tempfile.mkdtemp(prefix=f"dow-official-{plugin}-"))
        shutil.copytree(ROOT / "plugins" / plugin, tmp / "plugin")
        # `<tool>+<arg>.md` argument variants are this runner's own convention
        # (mock_mcp_server.py): the official runner would list one as a tool
        # named with a "+", so they stay out of its copy, and a case that
        # needs one (the four lineup cases that read `recent`) cannot pass there.
        variants = shutil.ignore_patterns("*+*.md")
        shutil.copytree(src, tmp / "plugin" / "evals", ignore=variants)
        shutil.copytree(ROOT / "validation" / "evals" / "mocks", tmp / "plugin" / "evals" / "mocks", ignore=variants)
        out = ROOT / "validation" / "evals" / "results" / f"official-{plugin}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        cmd = [CLAUDE, "plugin", "eval", str(tmp / "plugin"), "--no-publish", "--ablation", "none",
               "--runs", str(args.runs), "--json", str(out), "--allow-tools", "mcp__*", "Bash(python3 *)"]
        if not args.full:
            cmd += ["--tag", "gate"]
        if args.case:
            cmd += ["--case", args.case]
        p = run(cmd, capture=True, timeout=6 * 3600)
        text = (p.stdout or "") + (p.stderr or "")
        print(text.strip()[-1500:])
        shutil.rmtree(tmp, ignore_errors=True)
        # The gate message exactly, and a non-zero exit with it: a substring
        # alone would let any error that mentions early access read as SKIP.
        if p.returncode != 0 and EARLY_ACCESS.search(text):
            say(f"official:{plugin}", "SKIP", "`claude plugin eval` is early access and not enabled for this account")
            continue
        any_ran = True
        ok &= p.returncode == 0
        say(f"official:{plugin}", "PASS" if p.returncode == 0 else "FAIL",
            f"exit {p.returncode}, results in {out.relative_to(ROOT)}")
    return 0 if (ok and any_ran) else (1 if any_ran else 3)


# ---------------------------------------------------------------- modes
def free_stages(args):
    for name, fn in (("static", stage_static), ("scripts", stage_scripts),
                     ("backtest", stage_backtest), ("evals-lint", stage_evals_lint)):
        if name == "backtest" and args.skip_backtest:
            say("backtest", "SKIP", "--skip-backtest")
            continue
        fn()


def pre_push(args, local_sha, base_sha):
    """The hook's entry point, once per commit being pushed. Free stages, then
    the gate evals when plugins/ differs from what the remote has. The runner's
    ledger skips every case already passed against the current files, so a
    push straight after a green `--evals` run costs nothing."""
    free_stages(args)
    if any(st == "FAIL" for _, st, _ in results):
        return 1
    rc, pushed_tree = git("rev-parse", f"{local_sha}:plugins")
    if rc != 0:
        say("evals", "FAIL", f"cannot read plugins/ at {local_sha[:12]}")
        return 1
    if base_sha:
        rc, diff = git("diff", "--name-only", base_sha, local_sha, "--", "plugins/")
        changed = rc != 0 or bool(diff)
    else:
        changed = True
    if not changed:
        say("evals", "PASS", "not required: plugins/ is identical to what the remote already has")
        return 0
    if args.scope == "bypass":
        say("evals", "SKIP", "BYPASSED by DOW_EVAL_SCOPE=bypass, Straker's push choice -- plugins/ ships "
                             "without a model run; the stale cases stay stale for the next push that tests them")
        return 0
    wt = working_plugins_tree()
    if wt != pushed_tree:
        say("evals", "FAIL", "the working tree's plugins/ is not the plugins/ being pushed "
                             "(dirty, or a different branch is checked out) -- the evals would test the wrong files. "
                             "Check out the commit being pushed and run `python3 validation/regress.py --evals` first")
        return 1
    # The ledger fingerprints the WORKING TREE of validation/evals, which never
    # ships, so an uncommitted grader is a local matter -- but a pass recorded
    # against a file that is in no commit cannot be reproduced later. Warn,
    # never refuse (review finding, 9 Sep 2026 PT).
    rc, dirty = git("status", "--porcelain", "--", "validation/evals")
    if rc == 0 and dirty.strip():
        print("note: validation/evals has uncommitted changes; a recorded pass may rest on files "
              "that are in no commit:\n" + "\n".join("      " + l for l in dirty.splitlines()[:12]))
    args.full = False
    apply_scope(args, base_sha, local_sha)
    return evals_matrix(args)


def post_push_guard():
    f = run(["git", "fetch", "origin", "main"], capture=True, timeout=300)
    d = run(["git", "diff", "--stat", "origin/main", "--", "plugins/"], capture=True, timeout=120)
    if f.returncode != 0 or d.returncode != 0:
        say("post-push", "FAIL", "could not compare against origin/main")
        return False
    if (d.stdout or "").strip():
        print(d.stdout)
        say("post-push", "FAIL", "plugins/ differs from origin/main -- this tree is not what shipped")
        return False
    say("post-push", "PASS", "plugins/ is byte-identical to origin/main; testing what shipped")
    return True


def main():
    ap = argparse.ArgumentParser(description="dow-plugins regression gate")
    ap.add_argument("--evals", action="store_true", help="run the skill evals (costs money)")
    ap.add_argument("--full", action="store_true", help="all eval cases, not only the gate tag")
    ap.add_argument("--all", action="store_true", help="rerun cases that already passed against the current files")
    ap.add_argument("--official", action="store_true", help="use `claude plugin eval` for the evals")
    ap.add_argument("--case", help="glob on eval case names")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--parallel", type=int, default=6, help="eval cases run at once")
    ap.add_argument("--effort", default=DEFAULT_EFFORT,
                    help=f"effort for a single run (--efforts ''); default {DEFAULT_EFFORT}; part of the ledger key")
    ap.add_argument("--efforts", default=DEFAULT_EFFORTS,
                    help=f"comma list of efforts every run covers (default {DEFAULT_EFFORTS}); every combination "
                         "of model and effort gates")
    ap.add_argument("--model", default=GATE_MODEL, help="the model for a single-model run (--models '')")
    ap.add_argument("--models", default=DEFAULT_MODELS,
                    help=f"comma list of models every run covers (default {DEFAULT_MODELS}); every model x effort "
                         "combination gates unless the model is in --report-models. --models '' runs --model alone")
    ap.add_argument("--report-models", default=REPORT_MODELS,
                    help=f"models that run and report but never gate (default {REPORT_MODELS}); '' makes every model gate")
    ap.add_argument("--premium", action="store_true",
                    default=os.environ.get("DOW_EVAL_PREMIUM", "").strip().lower() in ("1", "true", "yes"),
                    help=f"also run the opt-in flagships ({PREMIUM_MODELS}); default: DOW_EVAL_PREMIUM=1")
    ap.add_argument("--judge-model", default="sonnet")
    ap.add_argument("--no-fail-fast", action="store_true",
                    help="run every model x effort stage even after a gating stage fails "
                         "(the default stops at the first red gating stage; --post-push always runs every stage)")
    ap.add_argument("--skip-backtest", action="store_true")
    ap.add_argument("--only", choices=["static", "scripts", "backtest", "evals-lint", "evals"])
    ap.add_argument("--post-push", action="store_true",
                    help="after a push: require plugins/ == origin/main, then run every eval")
    ap.add_argument("--scope", default=os.environ.get("DOW_EVAL_SCOPE") or None,
                    help="Straker's push choice: relevant or bypass (default: DOW_EVAL_SCOPE, else every stale case)")
    ap.add_argument("--pre-push", nargs=2, metavar=("LOCAL_SHA", "BASE_SHA"),
                    help="the hook's mode: free stages, then gate evals if plugins/ changed vs BASE")
    args = ap.parse_args()
    if args.post_push and args.only:
        ap.error("--post-push runs every stage and every eval; it cannot be combined with --only")
    if args.scope is not None:
        # Exit 1, not argparse's 2: the hook reads 2 as "the CLI is not logged in".
        def scope_error(msg):
            print(f"regress.py: error: {msg}", file=sys.stderr)
            sys.exit(1)
        args.scope = args.scope.strip().lower()
        if args.scope not in SCOPES:
            scope_error(f"unknown eval scope {args.scope!r} (DOW_EVAL_SCOPE or --scope): use one of {', '.join(SCOPES)}")
        if args.scope == "bypass" and not args.pre_push:
            scope_error("bypass is a push scope, for the hook: DOW_EVAL_SCOPE=bypass git push")
        if args.scope == "relevant" and (args.post_push or args.all):
            scope_error("--post-push and --all test everything; they cannot be combined with the relevant scope")
    args.changed_skills = None
    if args.premium:
        have = [m for m in args.models.split(",") if m]
        args.models = ",".join(have + [m for m in PREMIUM_MODELS.split(",") if m not in have])

    print(f"dow-plugins regression gate -- {ROOT}")
    if not args.premium and args.models == DEFAULT_MODELS:
        print(f"  opt-in flagships not in this run ({PREMIUM_MODELS}): --premium or DOW_EVAL_PREMIUM=1 adds them")
    if args.pre_push:
        rc = pre_push(args, *args.pre_push)
        print_summary(("PASS" if rc == 0 else "FAIL") + " (pre-push)")
        return rc

    if args.post_push:
        args.evals, args.full, args.all = True, True, True
        if not post_push_guard():
            print_summary("FAIL (post-push)")
            return 1

    def run_evals():
        if args.official:
            return stage_official(args)
        rc, base = git("merge-base", "HEAD", "origin/main")
        apply_scope(args, base if rc == 0 else None)
        return evals_matrix(args)
    rc_evals = None
    if args.only == "evals":
        rc_evals = run_evals()
    elif args.only:
        {"static": stage_static, "scripts": stage_scripts,
         "backtest": stage_backtest, "evals-lint": stage_evals_lint}[args.only]()
    else:
        free_stages(args)
        if args.evals or args.official:
            rc_evals = run_evals()

    failed = [s for s, st, _ in results if st == "FAIL"]
    if failed:
        print_summary(f"FAIL ({', '.join(failed)})")
        return 2 if rc_evals == 2 else 1

    if rc_evals is None and not args.only:
        changed = plugins_changed()
        if changed:
            print_summary("INCOMPLETE")
            print("plugins/ has changed against origin/main, so the skill evals are required\n"
                  "before /code-review and the push:\n"
                  "    python3 validation/regress.py --evals")
            return 3
        note = " (could not compare against origin/main)" if changed is None else ""
        print_summary(f"free stages pass; evals not requested and plugins/ is unchanged{note}")
        return 0
    if rc_evals == 3:
        print_summary("INCOMPLETE")
        print("The official runner did not run; use --evals for the shim.")
        return 3
    print_summary("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
