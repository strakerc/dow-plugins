# Skill evals

Forty-eight cases that exercise the sixteen skills end to end — prompt in,
tool calls out, answer graded — with no key, no network and no real league
data. Every skill is named in the `skills:` line of at least one case tagged
`gate`; `validation/audit.py` check 7 enforces that, so a new skill needs a
case before it can be pushed.
`validation/TEST-PLAN.md` says what each case asserts and why; this page is
the mechanics.

## Layout

```
mocks/dow/<tool>.md            the synthetic gateway, shared by every case
                               (`roles: lm` in the front matter = LM-only: an owner
                                case gets "Unknown tool", as production answers)
                               (pinned to a worker version in ../mock-mirrors.json;
                                audit.py check 9 fails when the worker moves on)
dow-league/<case>/             cases run with the member plugin loaded
dow-league-lm/<case>/          cases run with BOTH plugins loaded
  prompt.md                    front matter (name, tags, skills, max_turns, optional max_budget in USD) + the prompt
  graders/<name>.md            one grader each: regex | tool_used | tool_order | llm
  mocks/dow/<tool>.md          optional: overrides one tool for this case only
mock_mcp_server.py             an MCP server over stdio that serves the mocks
run_headless.py                loads the cases, drives `claude -p`, grades
results/                       transcripts and aggregate JSON; ignored by git
```

This is the layout `claude plugin eval` documents, so the same files serve
that command when it is enabled (`regress.py --official`), less the argument
variants below, which are this runner's own and are left out of its copy.

## Running

```bash
python3 validation/evals/run_headless.py --selftest     # no model
```

```bash
python3 validation/evals/run_headless.py --tag gate     # the pre-push set
```

```bash
python3 validation/evals/run_headless.py --case 'rules-*' --runs 2 --verbose
```

```bash
python3 validation/evals/run_headless.py --ledger --tag gate  # what has passed against the current files
```

```bash
python3 validation/evals/run_headless.py --regrade 20260909-213359 --case picks-holdings  # rescore a saved transcript
```

`validation/regress.py --evals` covers each model in its `--models` (default
`haiku,sonnet,opus` and three Codex models; Fable and Astra with `--premium`) under each effort in `--efforts` (default `low,high`),
every combination gating except the `--report-models` (default `haiku` and `codex:gpt-6-luna`,
whose failures print as NOTE), by calling this runner once per combination; run
directly, this runner covers the one `--model` at the one `--effort` given. A run skips every case whose recorded pass is still valid: the skills it
covers, every skill's name and description, its own files, the mock files for
the tools its last run called, the mock server and the grading code all
unchanged, and the same model.
`--all` forces. The ledger lives in `.git/dow-evals-ledger.json` of the main
checkout, and every worktree reads and writes that one file (under a lock
file beside it); transcripts stay in the `results/` of the worktree that ran
them, so `--regrade` one by its full path from anywhere else. A grader
change is settled with `--regrade` against the transcript already paid for;
only a skill or mock change needs the model again, and only for the cases
that cover it. Every transcript begins with a `dow-meta` line naming its
case, model and fingerprints.

Each result is compared with that case's previous ledger entry and labelled
REGRESSED, NEW FAILURE, STILL FAILING, FIXED or FIRST RUN, per case and in a
closing `against the last run:` summary (`--summary-json` writes the counts
for `regress.py`). The entry keeps the failing check names and a five-run
history for this. Labels never change a pass or a fail. Entries written
before 27 Sep 2026 PT have no check names; their first failure afterwards
reads "its checks were not recorded then" and records them.

Seven shared graders run on every mocked case automatically -- no player ids,
franchise ids, pick codes, usernames, emails or phone numbers in the answer,
and at least one call to a league tool -- with the documented exceptions for
`league-contacts` (contact details), `league-schedule` (the import block) and
`league-rules` (answers from its digest, calls nothing). A case whose correct
answer may come without a league call carries the tag `connector-optional`:
the two writeup review gates, whose pass criteria accept "explains what it
needs first", and the tiers-rule question. See `IMPLICIT_GRADERS` in the
runner, and use the tag rather than dropping the grader.

Each run starts Claude Code headless in an empty temp directory with the
plugin loaded via `--plugin-dir` from the working tree, `--strict-mcp-config`
so the mock gateway is the only MCP server, and `WebFetch`, `WebSearch`,
`Write` and `Edit` disallowed. Cases tagged `no-connector` get no MCP server
at all. The `claude` CLI must be logged in; the runner exits 2 and says so
when it is not.

## The synthetic league

Twelve franchises `0001`–`0012`, owners **Ada, Bram, Cleo, Dev, Esme, Finn,
Gus, Hana, Ivo, Juno, Kit, Lior**. "I'm Ada" in a prompt means franchise
`0001`. Contact fields use only the reserved fictional range (`206 555-01XX`)
and `example.com`; usernames are `<name>_wh`. Cleo has no number on file. Dev's
email carries the trailing space the contacts skill warns about.

Ada's roster is built to trip the traps the skills document: a plain
Short-Term expiring (Marcus Hale, the dead end), a Long-Term expiring (Elliot
Brandt), a Long-Term on IR (Silas Orr, projected well enough to tempt a start),
a rookie on taxi (Rowan Pike), a rookie in year 2 (Cyrus Bell), a player with no
projection row (Harlan Voss), one projected exactly zero (Luca Ferro), and one
the value board cannot price (Wren Castillo). Bram holds Ada's 2028 1st; Ada
holds Cleo's 2027 3rd. Ada plays Bram in weeks 3 and 8 (a round-robin week and a rivalry week; the schedule is a legal 14-week build). Ada carries $16 of
dead money in two rows. One trade on 31 Jul 2026 at 19:08 PT (1 Aug UTC) --
Kai Mercer and Ada's 2028 1st for Ravi Dunn and a `DP_` pick, and the rosters
reflect it -- plus one one-sided trade from Cleo. Ten-digit epochs read as phone
numbers to the contact check, so every timestamp here is an epoch in the
reserved shape (digits 1XX 555 01XX).

Mo Vale sits on Juno's roster, the tenth franchise, so a lookup that walks the
league one team at a time has nine misses to narrate first. MFL's injury
report lists Silas Orr (IR-R, knee, back 11 Oct) and has no entry for Owen
Frost, which is how MFL looks the day after a player gets hurt.

Everything above is invented. Real player names, real owner names beyond the
first names already in the skills, real numbers, real payloads: none of it
belongs here, and the pre-commit hook and `audit.py` scan for the contact
shapes by value.

## Mock files

```
---
description: shown to the model as the tool's description
---
{"json": "returned verbatim as the tool result"}
```

A case may declare a floor: `requires: {"min_model": "opus"}` (optionally
`"effort"`). Combinations below it are skipped: not run, not recorded, printed
as SKIP. It is a minimum, not a list: a model the runner's rank does not know
(Fable and whatever follows) counts as above the floor and is graded normally.
The runner does not grade a refusal, because one cannot be relied on: the
skill states its floor and asks a smaller model to refuse in one line, and
sonnet at low effort went ahead on all three schedule cases anyway (13 Sep
2026 PT). The floor is enforced by the person choosing the model.
Straker's call, 13 Sep 2026 PT, for `league-schedule`: Opus or better, the
models he builds schedules on; the three schedule cases carry it. Every other
case gates under every combination.

The argument schema each tool advertises comes from `SCHEMAS` in
`mock_mcp_server.py`, a copy of the live gateway's `tools/list` taken 14 Sep
2026 PT; a tool with no entry advertises an open object. It is pinned to a
gateway version under `schemas` in `../mock-mirrors.json`, checked by audit
check 9 like the bodies: a gateway bump fails the free gate until someone
re-reads `tools/list` and moves the pin.
Before it existed, sonnet at high effort
answered the empty schema by wrapping every call as a `params` string, which
the server could not read.

`{{input.week}}` in a body is replaced with that argument from the call. A
tool with no file answers `Unknown tool`, as the real gateway does for a tool
the key cannot reach. Later directories override earlier ones file by file,
which is how a case replaces one tool of the shared set.

A tool whose answer changes shape with one argument gets a variant beside its
file: `<tool>+<arg>.md` answers any call that carries a non-empty `<arg>`, and
the tool's own file answers the rest. A variant is never a tool of its own, it
overrides by directory like any mock, and the runner hashes it with the tool,
so editing one stales the cases that call the tool. A variant goes with the
body it varies: a case that overrides the tool's own file does not inherit
the shared variants, and needs its own if it calls with that argument. `get_player_scores+recent.md`
is the first (13 Dec 2026 PT): `recent` returns per-week rows, not one week.

## Graders

```
---
type: regex
pattern: '\b[FD]P_\d'
match: not_contains          # contains | not_contains | count:N
flags: i                     # optional
---
```

```
---
type: tool_used
tool: get_projections        # bare name matches any server prefix
input_match: '"week":\s*"?3' # optional regex over the JSON input
min: 1
max: 3                       # optional; min 0 max 0 = must not be called
---
```

```
---
type: llm
criteria: "One criterion, stated as what a passing answer does."
---
Optional rubric body for the judge.
```

Every grader must be seen failing before it is trusted; `--selftest` does that
for each type on a canned transcript, and a new grader shape needs a new
control there.
