# CLAUDE.md

Guidance for Claude Code working in this repository.

## What this repository is

A **Claude plugin marketplace**, not an application. `.claude-plugin/marketplace.json`
lists two plugins under `plugins/`; people add this repo's URL in Claude and install
from it, so every commit here loads as instructions inside other owners' accounts.

**The same plugins also install in OpenAI Codex** (from 28 Nov 2026 PT, Straker:
"users can have both"). `.agents/plugins/marketplace.json` is the Codex
marketplace, and each plugin has a `.codex-plugin/plugin.json` beside its
`.claude-plugin/plugin.json`. Both read the one `skills/` directory, so there is
no second copy of any skill. Keep the two manifests' names, descriptions and
versions in step (`scripts/release.mjs` bumps both). The skill footer gives the
connector fix for both apps.

**The eval matrix covers Codex too** (same date). A model named `codex:<family>`
(or `codex:<slug>`) runs through `codex exec` instead of `claude -p`, with the same cases, mocks
and graders; a Codex read of a `SKILL.md` counts as the skill firing
(`run_headless.py`, "codex"). The judge is still Claude. The defaults in
`regress.py` add the newest model of each Codex family: `codex:sol`
(priced like Sonnet), `codex:terra` and `codex:luna`. **No version is
pinned** (Straker, 29 Dec 2026 PT): each run looks the family up in what the
codex CLI offers (`codex debug models`), prints the version it got, and stops
if it cannot tell. A new version has no passes, so its first run covers every
case, under Relevant too. Keep the laptop's codex CLI up to date. Luna is report-only,
as haiku is (Straker: "the lowest tier model is report-only, but the others
block"). **The two flagships, `fable` (the CLI alias, so always the newest
Fable) and `codex:astra` (priced like Fable), are opt-in** (Straker, same
evening: "If cost is an issue, have Fable and Astra be opt-in"): `--premium`
or `DOW_EVAL_PREMIUM=1`, and when they run they gate. The push question
below asks about them every time. Both CLIs are dependencies
with no version pinned: each `--evals` run first checks that `claude` and
`codex` are installed, logged in and carry the flags the runner uses
(`cli_preflight`), and prints the versions it found. Codex runs come off
Straker's ChatGPT plan's Codex limits, not dollars.

The deliverable is almost entirely **prose**: sixteen `SKILL.md` files. The four Python
scripts are optional accelerators — each skill states what to do when its script is
absent, because an account-saved copy of a skill ships without `scripts/`. Keep that
fallback accurate whenever a script changes.

**Owner-facing setup lives in `SETUP.md`, and only there.** `README.md` points at
it and carries no steps of its own. The eleven people installing this are not
developers and will read exactly one page; two pages means one of them is stale
and it is always the one being read. Do not re-add install steps to `README.md`.

**This repo is the source of truth for skill text and scripts.** Copies saved to
anyone's Claude account are dead ends: no scripts, and they drift. Straker's own
account copies were deleted 6 Sep 2026. Edit here, never there.

There is no build and no dependency manifest. The test suite is `validation/`,
described in `validation/TEST-PLAN.md`; nothing under it ships. The runtimes are
`python3` for the four skill scripts and the tests, the `claude` and `codex` CLIs for the
skill evals (both logged in; neither version pinned), and `node` for `scripts/release.mjs`, which is the release tool, not part
of the deliverable.

Owners read the output in a chat window, mid-trade. Not developers. That shapes the
conventions below.

**All dates in this project are Pacific, and every timestamp carries its zone.**
This is the rule at the top of `START-HERE.md` and it applies here too. Evening work
otherwise reads a day ahead in the doc that describes it and a day behind in the
commit that lands it, which is how a correct set of dates got "corrected" once
already.

## Commands

```bash
git config core.hooksPath .githooks    # once per clone — all three hooks: commit gate and push gate
```

```bash
.githooks/pre-commit                   # run the staged-file gate by hand
```

```bash
python3 validation/regress.py          # the regression gate: before /code-review, every change
```

```bash
python3 validation/regress.py --evals  # plugins/ changed; with DOW_EVAL_SCOPE=relevant for Relevant; costs money
```

```bash
python3 validation/regress.py --post-push   # after the push, only if Straker chose All: every eval, forced
```

Scripts take **raw connector payloads saved to JSON files**. None of them touch the
network; you feed them what the MFL tools returned.

```bash
python3 plugins/dow-league/skills/league-contracts/scripts/contract_options.py --roster roster.json --season 2027 --adjustments adjustments.json
```

```bash
python3 plugins/dow-league/skills/league-draft-picks/scripts/pick_ledger.py --picks picks.json --standings standings.json
```

```bash
python3 plugins/dow-league-lm/skills/league-schedule/scripts/compute_tiers.py --data prior-2025.json --season 2026 > season-2026.json
```

```bash
python3 plugins/dow-league-lm/skills/league-schedule/scripts/build_schedule.py --config season-2026.json --seed 7
```

`build_schedule.py` self-validates: it prints eight checks and asserts both week-1
rematch teams are Tier 1. A schedule that fails a check is a bug in the config or the
generator, not a schedule to ship.

`pick_ledger.py` ends with an integrity check: 12 franchises × 3 years × 4 rounds must
reconcile to 144 picks. A failure means the data moved or the year window shifted, not
that the tool is broken.

## Hard invariants (the git hooks enforce all seven)

1. **Never add a `.mcp.json`.** A plugin *can* declare its own connector, and the
   connector URL carries a per-owner key. This repo is public. Also blocked: `.env*`,
   key/cert files, `wrangler.toml`, and credential-shaped strings in added lines.
2. **Never write `$` followed by a single digit in a `SKILL.md`.** At skill-load time
   that token is silently replaced by a word from the invocation arguments — it once
   rewrote the rookie salary scale into prose with no error. Write `+5`, or put the
   unit in the table header. `$25` and `$375` are safe. Several skills carry an
   editing note saying this; do not "fix" it.
3. **All `*.json` must parse.** A broken manifest breaks the install for everyone, and
   the failure surfaces in someone else's Claude.
4. No league data, member contact details, or credentials in the repo at all.
5. **Every `SKILL.md` carries the connector footer verbatim, and opens with the
   canonical "Before you answer" block verbatim.** The texts are
   `.githooks/skill-footer.md` and `.githooks/skill-header.md` — copy them, don't
   retype them. Sections *after* the footer are fine (`league-schedule` adds one);
   paraphrase is not; the header allows one appended exception sentence
   (`league-contacts`, `league-schedule`). The hook checks the footer on commit,
   `audit.py` check 8 checks the header, and the pre-push gate runs the audit.
   `league-rules` shipped without the footer for a while and nothing noticed,
   because the rule was prose. The header exists because small models at low
   effort follow five lines at the top and ignore the same rule deep in the prose
   (measured 10 Sep 2026 PT).
6. **No phone numbers or email addresses in added lines, or in the commit message.**
   `get_league` returns both for all twelve owners; `league-contacts` reads them at
   run time and the repo stores none. This is the one invariant whose breach cannot
   be undone — the remote
   is public, so a number is published the moment it lands, and `git revert` does not
   unpublish it. The check covers ten-digit North American numbers in any of the
   formats owners actually typed into MFL, bare or separated by spaces, dots,
   hyphens or parentheses, plus standard email addresses. A ten-digit run whose
   area code or exchange starts with 0 or 1 is not a number (the plan assigns
   neither), which is what lets a Unix epoch such as a kickoff through.

   **Examples must use exempt values, and the exemption is by value, not by file.**
   Safe: the reserved fictional range — any area code, exchange `555`, line number
   `01XX` — and the `example.com`, `example.org`, `example.net` domains. Nothing else
   is safe, including in a comment. Describe the shape instead of writing one down.

7. **Every skill has an eval, and the gate passes before a push.** Each case under
   `validation/evals/` lists the skills it covers in a `skills:` line, and every
   `SKILL.md` must be named by at least one case tagged `gate`
   (`validation/audit.py`, check 7 — a new skill fails the audit until its eval
   exists). `.githooks/pre-push` runs `validation/regress.py --pre-push`: the free
   stages always, and the gate evals whenever `plugins/` differs from what the
   remote has — only the cases the runner's ledger does not already hold a pass
   for against the current files. **A push is refused when the gate fails or
   cannot run** — a CLI that is not logged in blocks the push, because a suite
   that never ran is not a suite that passed. Straker's push choice below reaches
   the hook as `DOW_EVAL_SCOPE=relevant git push` or `DOW_EVAL_SCOPE=bypass git
   push`; **no choice uses `--no-verify`**, which would also skip the free stages,
   and the machine-wide defaults forbid it.

Two more `audit.py` checks ride on the same pre-push hook: check 8, the header
(invariant 5), and check 9, every shared eval mock pinned to the version of the
worker it mirrors -- see "Validating a change to a skill".

The commit hooks scan **added lines only** (and the message itself) — a rule that
re-flags existing content trains everyone to use `--no-verify`. The pre-push hook is
the exception, on purpose: it runs the whole gate, because the push of the task
branch is the last check before the merge releases it.

**Invariant 3 needs an interpreter** (it is section 4 in the hook). The JSON check
wants a working `python3`, `python` or `node`. When no candidate qualifies the check
is skipped rather than failed, so a machine without an interpreter can still commit,
but the hook prints a `note: ... was NOT checked`
line naming each unchecked file. If you see that note, the manifest was not verified.

## The two-plugin split

`dow-league` is for all twelve owners; `dow-league-lm` is the LM add-on and depends on
it (the LM skills lean on `league-rules`). The line is deliberate:

- **Anything that produces an artifact of record is LM-only.** Members *read* the
  schedule back from MFL via `league-matchups`; generation lives in the LM-only
  `league-schedule`. If members could generate schedules, twelve people would hold
  twelve plausible schedules, none of them the one MFL is playing.
- **Anything that posts to Discord is LM-only**, partly so nine extra copies of those
  descriptions don't fire on ordinary draft questions.

When adding a skill, decide which package it belongs to on that rule, mirror the
new skill in the owning plugin's `README.md` table, and **write at least one gate
eval case for it** under `validation/evals/<plugin>/` with the skill in its
`skills:` line — `validation/audit.py` fails until it exists, and the pre-push hook
runs the audit. Open the new skill with `.githooks/skill-header.md` and end it with
`.githooks/skill-footer.md`, both verbatim. `validation/evals/README.md` has the
case format and the synthetic league to write it against.

## How skills get their facts

Every fact comes from MyFantasyLeague (league `29557`) through a per-owner connector
that each person adds to their own account. The plugin carries no key and no data —
**without a key it is inert**, which is the intended security model, not a bug. The
gateway began *enforcing* that on 5 Sep 2026; the workers ran open before then, so
anything written earlier described the intent rather than the behaviour.

Common tools: `get_rosters`, `get_future_draft_picks`, `get_salary_adjustments`,
`get_standings`, `get_weekly_results`, `get_nfl_schedule`, `get_points_allowed`, `get_transactions`, `get_players`,
`get_matchups`, `get_league`, `get_assets`, `get_draft_results`.

Key consequences that shape the prose:

- A tool the owner's key cannot reach reports as `Unknown tool`, not a permission
  error — so "missing tool" means a key problem, not a broken skill.
- **Name tools bare (`get_rosters`), never with an app prefix.** The owner picks the
  connector's name when adding it, and the prefix follows it: Claude keys a custom
  connector's tools by its own id, and Codex by the server name (`mcp__dow__get_rosters`
  when it is named `dow`). `SETUP.md` asks for `DOW` in Claude and `dow` in Codex, but an
  owner who named it anything else must still get answers. The connector needs no
  sign-in, OAuth or API key; the key is in its URL (owner feedback, 3 Dec 2026 PT,
  after the setup guide glossed over that and one connector came out labelled
  "Strakercarryer mcp", most likely from the gateway's workers.dev host).
- Every `SKILL.md` ends with the same **"If the league tools aren't there"** footer:
  the connector-setup instructions, the 401 case, and a ban on answering from memory
  or from examples in the file. Copy `.githooks/skill-footer.md` into any new skill —
  it is the canonical copy, and the hook checks staged skills against it.
- MFL's live feed blanks contract fields the moment a player is dropped, so historical
  questions must use `get_rosters` with an explicit `season` (the week-22 snapshot).
- **Conditional draft picks are invisible to MFL.** They are agreed in Discord and
  recorded as free text in the league gSheet, so no API call will ever surface one.
  `league-draft-picks` carries the outstanding obligation by hand; raise it whenever
  picks are counted.

## Skill boundaries — respect them when editing

| Question | Owning skill |
|---|---|
| Rules, cap, deadlines, penalties | `league-rules` (digest of Constitution 2.0; the Google Doc is source of truth) |
| Whether a trade is allowed, and when it can be processed | `league-rules` — the evaluator scores value and points here in one line |
| Decision-due, option prices, dead money, cap/roster legality, the cap floor for one team or all twelve | `league-contracts` — reports the *personal* tag floor only |
| A whole offseason plan tried at once: cap left, dead money, picks, spots | `league-roster-plan` — calls `simulate_contract_plan`, the contract desk's own checks; carries no rules |
| Positional tag floors from last season's top-5 salaries | `league-franchise-tags` |
| Who holds which future pick, conditional obligations | `league-draft-picks` |
| Reading the schedule back | `league-matchups` (read-only) |
| Generating the schedule | `league-schedule` (LM-only) |
| Whether each cut of a guaranteed contract is fully charged and was reported | `league-cut-audit` (LM-only; hands the LM the entries, never writes) |
| Contact details — phone, email, the member directory | `league-contacts` (read-only) |
| Scoring a proposed trade, market vs league-adjusted | `league-trade-evaluator` |
| What a player is worth here, whether his contract is an asset or a drag, and whether he fits the roster asking | `league-player-values` |
| How a completed trade has aged, and who is ahead now | `league-trade-history` |
| Who to start this week, and what the opponent changes | `league-lineup` |
| Who has a player, how bad his injury is, and which teammates step in | `league-player-status` |

Duplicating a price table across skills is how the two skills drift apart. Cross-
reference instead, as they currently do.

## Conventions the skills share

- **Never surface internal identifiers in an answer** — franchise ids (`0001`), pick
  notation (`FP_0012_2027_4`), player ids (`15742`). Resolve them to names first. The
  one exception is the MFL schedule import block, which is machine input.
- **Never surface emails, phone numbers, or MFL usernames.** `get_league` carries all
  three for all twelve owners, and every member-facing skill calls it.
  `league-contacts` is the sole exception, and only when contact details are what was
  asked for.
- **Never quote a script's raw output as prose.** The scripts print for a developer;
  `own gone: [4]` becomes "his own 2027 4th is gone".
- **Relative-slot vocabulary is settled — do not re-derive it.**

  | Word | Selects | Position in round | Origin team finished |
  |---|---|---|---|
  | earliest, best | the better pick | first | worse |
  | latest, worst, lowest | the poorer pick | last | better |

  **"highest" is NOT settled.** The one obligation written that way conveyed a pick
  matching no reading of it. If a trade record says "highest", ask the two owners.
- Rules carry year tags like `[2026]`, and some have future effective dates. Check the
  tag before quoting a price for a later season.
- If a rule is stated two different ways anywhere, say so rather than picking one — a
  duplicated, contradictory tier rule shipped a whole wrong season's schedule.
- Don't explain the league format back to the reader; everyone here knows it.
- Both writeup skills (`rookie-draft-grades`, `fa-auction-grades`) have a **hard review
  gate**: nothing posts to Discord without an explicit go-ahead, and that gate is
  load-bearing — it has caught factually wrong headline claims.
- **That gate applies to every Discord post, not only the two writeup skills.**
  Set 18 Oct 2026 PT. Straker reads the full text as a draft first and posts
  only what he approved; "write it and post it" asks for the draft, not for the
  post. A session that day took "post about it" as the go-ahead and put a
  roast in #general he had not read. A posted message cannot be unposted.
- **Never automate writes** to MFL's schedule setup (saving overwrites all 84 rows with
  no undo) or to the league gSheet (it holds member phone numbers and emails). KTC
  scraping is forbidden by their ToS; the Google service-account key never ships.

## Validating a change to a skill

**The gate, in order, for every change.** Free checks first, review second, the
model last — each step is cheaper than the one after it and catches what the next
one would otherwise pay to find. Straker set this order on 9 Sep 2026 PT.

1. `python3 validation/regress.py` — free: the seven invariants, the script
   tests, the lineup back-test, the eval lint. Seconds.
2. `/code-review` — before any eval run, including a rerun. A review finding
   fixed here is an eval failure that never has to be paid for.
3. **If anything under `plugins/` changed, ask Straker which eval scope this push
   gets** — see "The push choice" below — and on Relevant run
   `DOW_EVAL_SCOPE=relevant python3 validation/regress.py --evals`, on All the
   same without the variable.
   The runner keeps a per-case ledger in `.git/` and **runs only cases that are
   new, failed, or stale** (their skill files, any skill's description, their
   case or mock files, or the grading code changed since the pass). Already-passed cases are not rerun: "we don't need to retest what we
   already tested." `--all` forces everything; `--post-push` always does.
   Every run covers `haiku`, `sonnet` and `opus`, and three Codex models (Astra is opt-in)
   (see "The same plugins also install in OpenAI Codex"), at low **and** high effort
   (`--models`, `--efforts`), **every Claude gating combination before any
   Codex one, cheapest first within each, and the report models last,
   stopping at the first red gating stage** (Straker, 13 Sep 2026 PT;
   Claude first from 13 Dec 2026 PT, because the Codex rows come off a plan
   limit that ran out twice in one evening; `--no-fail-fast` runs on, and
   `--post-push` always runs every stage). **A gating stage that fails
   retries its failed cases once** (Straker, 13 Dec 2026 PT): a case that
   passes on the retry passes and is named FLAKY on the stage line, and one
   that fails twice fails. Read the FLAKY names: a case that keeps flaking
   is an unclear skill or grader to fix, not noise to retry past. Report
   models, `--all` and `--post-push` never retry. The stages that did not run are not passes: the ledger
   holds only passes, so they run on the next `--evals` once the failure is
   fixed. Owners may be on any of them, and
   **every combination gates: a case passes only when it passes under all, a
   failure under one is a failure of the case, and the fix is verified under
   all** (a fix changes the fingerprint, so every entry reruns). Standing
   rules, both Straker's, 10 Sep 2026 PT. Two carve-outs, also his: `haiku`
   runs and reports but does not gate (`--report-models`, a NOTE in the
   summary instead of a FAIL) -- see "Where the matrix stands" for why; and a
   case may declare a model floor in its front matter (`requires:`), below
   which the combination is skipped, not graded -- the skill asks a smaller
   model to refuse, but sonnet at low effort went ahead 3 of 3 with the floor
   in its first paragraph, so that line is best effort and the human's model
   choice is the enforcement. Set 13 Sep 2026 PT for `league-schedule` only:
   Opus or better; a model the rank does not know counts as above the floor.
4. **A failure means fix, review, rerun the failures, in one batch.** Read
   the transcript of every failure the run produced in
   `validation/evals/results/`, decide for each whether the skill or the
   grader is wrong, and fix all of them before anything reruns. Then run
   `/code-review` once on the whole batch, then `regress.py --evals` once —
   which by construction reruns only the cases the fixes touched. **Never
   rerun after each fix** (Straker, 13 Dec 2026 PT): every edit to a skill
   stales every case covering it under every model and effort, so a rerun
   per fix pays for the same rows again and again. Fixes for different
   failures in the same skill especially belong in one rerun. A grader-only fix needs no model run at all:
   `run_headless.py --regrade <results dir>` rescores the saved transcript.
   Each result is labelled against the case's last run -- REGRESSED, NEW
   FAILURE, STILL FAILING, FIXED -- and the counts sit on every stage line,
   haiku's NOTE included: read what changed first. A label never turns a
   gating failure into a pass (27 Sep 2026 PT).
5. Push the task branch with the same scope: `DOW_EVAL_SCOPE=relevant git
   push` for Relevant, `DOW_EVAL_SCOPE=bypass git push` for Bypass, plain `git
   push` for All. The pre-push hook (invariant 7) runs the same ledger check
   under that scope, so a push straight after a green step 3 pays nothing.
   Then `gh pr create` and `gh pr merge --squash --delete-branch`. **The merge
   is the delivery** (see Publishing); a push to `main` delivers nothing.
6. Only on **All**: `python3 validation/regress.py --post-push` — every case,
   forced, against what actually shipped.

**One OpenAI review before the merge.** Straker's rule, 29 Dec 2026 PT, for
this repo and `dow-workers` (whose CLAUDE.md, "Before every merge", has the
full text). Once a PR is up, run one Codex review of it on his laptop
(`codex review --base origin/main`, from a temporary worktree), fix what is
real, wait for CI on the new head, then merge without asking again: his
standing go-ahead, 29 Dec 2026 PT, for work he asked for. dow-workers lists
what it does not cover. The eval scope is still his to choose every time. One run per PR: his OpenAI plan is small, and the
Codex eval rows draw on it too. A `SKILL.md` counts as code here, because models read it;
a PR that touches only docs no model or owner reads does not need it. Run it
before the paid evals where you can, since a fix to a skill stales them.
**Straker can skip it** for a PR by saying so; only he can, and the PR body
records it.

**The push choice — Straker's, surfaced every time.** Set 13 Sep 2026 PT: he
batches changes and wants to spend usage deliberately, so the eval scope is not
a fixed rule. When `plugins/` has changed, the free gate is green and review is
done, ask him with the question tool before any paid run. **Recommend one option
from the context**, and say why and what it roughly costs: how recently the
affected cases passed and against which files, what he has said is coming next
(more edits to the same skill argue for Relevant or Bypass now and All at the
end), how much the batch has already spent and where the weekly window stands,
and how much an owner could be hurt by what changed.

| Option | `DOW_EVAL_SCOPE` | What runs | Rough cost | When it fits |
|---|---|---|---|---|
| **Relevant** | `relevant` | Cases covering a skill the change touched, plus any new or failed case, under every model and effort | $2–10 | A normal push mid-batch |
| **All** | unset | Every new, failed or stale case — a description edit stales the whole suite — then `--post-push` after the push: every case, forced | up to ~$30, then ~$30 more after the push | The last push of a batch, or before a release tag |
| **Bypass** | `bypass` (push only) | The free stages, in the hook; no model | nothing | He is certain, or the change is trivial and more are coming |

**A second question rides with the first, every time: include the flagships?**
Fable and Astra are opt-in (`DOW_EVAL_PREMIUM=1` on the run and the push,
`--premium` by hand). Recommend from the change: yes for a release, a new
skill or a reworded rule an owner on a flagship would hit; no for a
mid-batch tweak. Fable is the costliest Claude row (roughly twice opus);
Astra comes off the Codex plan limits.

**Why Relevant needed its own scope** (13 Sep 2026 PT): the ledger fingerprints
every skill's description into every case, because a description decides which
skill fires. So one description edit made all 25 other cases stale, and the
hook demanded them on a push whose relevant cases had already passed on every
model. Under `relevant`, a case stale *only* through another skill's change is
skipped (`routed` in `run_headless.py --ledger --changed-skills ...`). The cost
is real: a description that starts stealing another skill's questions is not
caught until an All run, so end a batch that edited a description with All.
A change under `plugins/` outside a skill directory (a manifest, a plugin
README) cannot be narrowed, and `relevant` falls back to every stale case.
**Every new skill is such a change** -- the audit requires its row in the
plugin's `README.md` -- and its description stales every other case, so
Relevant on a new skill's push costs what All does (measured 24 Sep 2026 PT:
29 cases, $6.92, at the first stage alone). Quote it that way. The cheap
path Straker chose that day: run the new case alone under every model and
effort (`run_headless.py --case <name> --model <m> --effort <e>`, cheapest
first, stop at the first gating red; about $3), then push with Bypass and
leave the rest for the batch's All run.

Bypass skips the model, not the rules: the hook still runs the free stages,
including the whole-tree audit behind invariant 6. The skipped cases stay stale
and run on the next All, or the next Relevant push that touches their skill.
The merge still reaches every owner, so say plainly that it shipped without a
model run. A push that does not touch `plugins/` has no evals to choose; do
not ask.

**Eval tooling lands in its own PR, never inside a skill PR** (Straker, 13
Dec 2026 PT). A change to the grading code (`run_headless.py`'s graders,
`mock_mcp_server.py`, a shared grader) is in every case's fingerprint, so
inside a skill PR it stales the whole suite: Relevant then runs what All
does, under all twelve combinations, and turns up flakes in skills the
change never touched. That is how the 13 Dec lineup PR ran the Codex plan
out twice. Land the tooling first, on its own branch: it touches nothing
under `plugins/`, so its push runs the free stages only and there is no
scope to ask. A skill PR that needs a tooling change (a new mock feature,
say) waits for that PR to merge, then stays narrow.

**When to halt instead of looping.** The fix-review-rerun loop in step 4 ends
when the gate is green or when the evidence says it cannot get there: a case
that has failed every run with nothing left to change in the prose (the model
never loads the skill, or misreads a payload the others read fine), or a green
that would need a standing rule bent to reach it. Then stop, leave the work
committed and pushed on its branch with an open PR, write the per-case record
and the options into the PR body and the memory, and hand Straker the decision.
Do not spend more runs hoping, and do not override the rule to finish the task —
he set this on 10 Sep 2026 PT after the haiku night: "good call to stop and not
needlessly burn tokens."

**Mock bodies are pinned to worker versions** (`validation/mock-mirrors.json`,
`audit.py` check 9, so the free gate and the pre-push hook both run it). The
routing-surface check keeps mock *descriptions* in step with the gateway;
nothing kept mock *bodies* in step with the worker that produces them until
tradeval 0.2.3 changed its `notes` and the mock said `notes: []` (13 Sep 2026
PT). Each shared mock names the worker and version it was last read against;
the check reads the worker's version out of the sibling `../dow-workers` clone
(from a linked worktree, the main checkout's sibling; `DOW_WORKERS_ROOT` to
point elsewhere) and fails when it has moved. Moving the
pin is the acknowledgement that someone re-read the mock. **From 27 Nov 2026
PT a pin is per tool:** each mocked worker in `dow-workers` keeps
`workers/<name>/tool-versions.json` (the version that last changed each
tool, and the worker version it was reviewed at; its `npm test` fails a bump
the table was not reviewed for), and the check fails a mock only when its
own tool changed after its pin. Rehearsed the same day: a myfantasyleague
bump that touched only `get_transactions` failed that one mock, where the
old check failed all fifteen. A worker with no table, or a table not
reviewed at the live version, falls back to the worker's version. **A missing clone is a
failure, not a skip** -- Straker's rule, 13 Sep 2026 PT -- and only
`DOW_ALLOW_MISSING_WORKERS=1` lets a push through, reported as `OVERRIDE`
rather than `PASS`, with a `note:` line saying the bodies were NOT checked. The pins live outside `mocks/` on purpose: a pin
change must not re-fingerprint every eval case.

The plan and the per-skill coverage are in `validation/TEST-PLAN.md`. The evals
are the only stage that reads the prose the way an owner's Claude does, so **a
prose-only edit to a `SKILL.md` is exactly what they exist for** — the code-review
skip list for docs-only changes does not apply to them. `regress.py` exits 3 when
`plugins/` has changed and the evals were not run; that is "incomplete", not
"passed".

**Cost.** `sonnet` judges, Straker's call. A case is 3 to 50 cents depending on
the model under test, so the first full matrix (22 cases, three models, two
efforts) was about $28 API-equivalent in forty minutes, and a rerun of the stale
and failed rows after a fix is $5 to $10. Usage comes off the claude.ai Max plan
(his preference; no API key). Verified 9 Sep 2026 PT: two full gate runs plus a
review left the weekly window at 54% and the plan's usage credits at $0.00; the
console credit balance is not involved. The dollar figures are API-equivalent
estimates, not charges. `claude plugin eval` is still early access and closed for
this account; `regress.py --official` reports SKIP.

**Where the matrix stands, 10 Sep 2026 PT.** `sonnet` and `opus` pass 22/22 at
low and at high effort. `haiku` reached 17/22 at both, in two steps. It first
never loaded the skill on five prompts (picks, values, matchups, trade history:
it answered straight from the MFL tools, ids and all), and rewriting every skill
description changed nothing -- the surface it reads before deciding is the
connector's tool descriptions. Those now name the owning skill (`dowgateway`
1.6.5; the eval mocks carry the same sentences word for word), and it loads the
skill in 27 of 28 runs. What remains are capability misses on the same prose the
other two pass: the extension's second year, naming the unprojected player, the
no-write warning on a schedule import. So `haiku` is in `REPORT_MODELS`: it runs
every time and its failures print as NOTE. Read them; do not chase them with
prose that the other models do not need.

**Research first, then write.** Every number in a skill came from a live MFL call or a
back-test, not from memory.

The `league-lineup` back-test is committed and runnable at
`validation/lineup-backtest/` — scripts only; its fixtures are raw MFL payloads
and one of them carries every owner's phone and email, so `*.json` is blocked
there. The skill evals under `validation/evals/` run against a **synthetic**
league (owners Ada through Lior, reserved 555-01XX numbers, `example.com`); a real
name, number or payload never belongs there either. Only `plugins/` reaches an
installed owner, so nothing under `validation/` ships.

**Back-test against a decision that already happened.** A skill run on an open question
produces a plausible answer nobody can check. `league-contracts` was validated by
re-deriving all twelve 2025→2026 re-signings and matching price and term. That is the
only cheap way to catch confident-and-wrong.

**Design the test so one thing explains a failure.** The first IR cut-cost probe used a
Free Agent, whose dead-money rate is 25% either way — it could not distinguish a bug
from correct behaviour. Re-run on a Long-Term player, it passed.

## Branching

**The branching workflow is not defined here.** Branch naming, when to branch, what
to do with a dirty tree, and how a change lands are machine-wide defaults
(`~/.claude/project-defaults.md`). Restating them in this file only overrides them
with a staler copy — project instructions win on conflict, so a duplicate here wins
by accident rather than on merit.

What is specific to this repo is what a branch is protecting you from:

- **`main` is the publish channel, and a PR merged on GitHub is what delivers
  it.** A change to files under `plugins/<name>/` reaches installed owners on the
  next marketplace sync, and syncs follow GitHub merges, not pushes (see
  Publishing below). So **every change lands as a PR merged on GitHub**
  (`gh pr merge --squash --delete-branch`), never as a local merge pushed
  to `main`. That overrides the global default of skipping the PR on a repo with
  no CI: here the PR isn't a gate, it's the delivery trigger.
  **Enforced:** `.claude/protect-main` at the root opts this repo, and only
  this repo, into the machine-wide branch guard, which refuses a Claude Code
  commit on `main` or a push to it. It reads commands as text and fails open
  (see the hook's header), so it's a seatbelt; the rule still stands without it.
- **CI runs the free gate only** (from 17 Oct 2026 PT: `.github/workflows/gate.yml`,
  on every PR and push to `main`, the same `validation/regress.py` free stages the
  pre-push hook runs first). It never runs the evals: they cost money, come off
  Straker's plan, and the scope is his call every time, so an INCOMPLETE (exit 3)
  warns and passes there. The pre-push hook on his machine is still the gate for
  the evals; there is no second reviewer; the merge is the release.
- **A merge is announced in the league Discord** (`.github/workflows/announce.yml`):
  the merged PR's title, body, author and changed plugin files go to tradebot's
  `/admin/release-note` (the `dow-workers` repo), which writes a "New
  achievement!" post in the voice of Dungeon Crawler Carl's announcer and roasts
  the owners the PR names. **It reads one section of the body and nothing
  else: "What will owners notice?"**, the last section of
  `.github/pull_request_template.md`. Write it for a league member who reads
  nothing else: one to four plain sentences, what changes in their Claude and
  who caused it, by first name, only things that happened. A note that names
  nobody roasts the commissioner alone; a PR without the section is announced
  by its title as a change nobody can see. The rest of the body never reaches
  the announcer (it read whole bodies at first, 17 Oct 2026 PT, and announced
  their examples as league history). Tradebot posts to
  #claudebot-release-notes since 18 Oct 2026 PT (a dry run, text in the
  run's step summary, only while its channel id is empty); needs the
  `TRADEBOT_RELEASE_TOKEN` Actions secret, which opens that one route and
  nothing else -- this repo is public, and never holds tradebot's `ADMIN_TOKEN`.
- Work that never touches `plugins/` — this file, `README.md`, `scripts/release.mjs` —
  publishes nothing when it lands. Branch anyway; just don't treat the merge as a
  release.

## Publishing

**A PR merged on GitHub is what publishes, measured 27 Sep 2026 PT.** The
plugin's **Contents** tab in claude.ai lists every sync it received. Every
automatic sync from 13 to 21 Sep landed in the same minute as a PR merge,
#4 through #12, nine of nine. That includes #8, which touched only an eval
mock, so a merge syncs both plugins whatever it changes. The roughly twenty
commits pushed straight to `main` in that window got no sync of their own.
From 22 to 27 Sep everything went in as direct pushes (the 24 Sep
`league-cut-audit` and league-rules changes, and the 27 Sep lineup fixes),
and neither plugin synced once in six days. Straker's account showed "updated
6 days ago" on both.

Every one of those syncs was at version 0.2.0, so **`version` does not gate
delivery**, and bumping it wouldn't have helped. The 9 Sep sync of a direct
push (62df110 to 03ae6e9, no version bump) was most likely a manual **Check
for updates**, since the sync toggle was being located that same day. That's
unconfirmed. What triggers a sync is inferred from timing, not documented.
**Confirmed 27 Sep 2026 PT:** #13, a CLAUDE.md-only PR, merged at 1:11 PM PT,
and within minutes both plugins read "updated 4m ago". That delivered the six
days of direct pushes, including `league-cut-audit`, which had never reached
the LM plugin.

So:

- **Land every change through a PR merged on GitHub**, even a one-line fix.
  After `gh pr merge`, the change is on its way to everyone. Until then,
  nobody has it, even though it's on `main` if it was pushed there directly.
- **If something reached `main` by a direct push, it isn't delivered.** Any
  later PR merge carries it, because a sync takes the whole of `main`.
- **Deleting a skill file and merging removes it from installs**, which is
  the only lever for pulling something back.
- An owner can pull a sync by hand: **Customize → Plugins → Manage
  marketplaces → ⋮ → Check for updates** (SETUP.md). That's a workaround, not
  a delivery plan.

```bash
node scripts/release.mjs                 # report: versions, and what is unreleased
```

```bash
node scripts/release.mjs 0.3.0 --commit  # bump both manifests and prepend a CHANGELOG entry
```

Run it with no version first: it lists every commit touching `plugins/` since the last
`v*` tag, which is the mechanical answer to "is a release pending?". It refuses a
re-release of the current version, a lower version and a non-semver string, and it
writes files only — the commit, the annotated `v<version>` tag and the push stay a
human act. What it cannot tell you is whether something is undelivered: that is
whether a PR merge has happened since, tag or no tag. A version bump is
bookkeeping, not delivery, and it costs something. A manifest is a change
under `plugins/` outside a skill directory, so under `relevant` it widens the
eval run to every stale case.

Merge the PR on GitHub. Installed owners pick it up on that sync. A plugin installed or
updated **mid-session does not appear until a new session**, because skills resolve at
task start — start a new task rather than uninstalling and reinstalling.

**Verify a push by reading the file back from `raw.githubusercontent.com`, and read it
twice.** That CDN serves a stale copy for a few minutes, which on 6 Sep 2026 produced a
confident report that a landed change had not landed. A second fetch with a different
query string returns the new content.

`__pycache__/` and `*.pyc` do not belong here — check `git ls-files | grep pycache` and
add a `.gitignore` if any are tracked.
