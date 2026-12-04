---
name: league-roster-plan
description: "Invoke before any league tool call when an owner wants to try a whole set of offseason contract decisions at once in the Dynasty of Whiners league (MFL 29557) and see the result: salary for the next three seasons, rookie picks at their slot salary, dead money, cap left for the FA auction and roster spots against 18 active plus 6 taxi. Use for \"simulate my roster\", \"simulate my offseason\", \"what if I keep X and cut Y\", \"plan my roster\", \"if I long-term X and tag Y, how much do I have for the auction\", or \"try this plan\". Every choice is checked by the same league tool that checks real roster submissions. One player's options or prices on their own is league-contracts."
---

# League Roster Plan

> **Before you answer — every skill in this league follows these five lines.**
> 1. **Names only.** Owners by first name, players by name, teams by team name. Never a
>    franchise id (`0001`), a pick code (`FP_…` / `DP_…`), a player id, an MFL username,
>    an email or a phone number — not in a table, not in parentheses after a name, not
>    to show which record you matched.
> 2. **Every time is Pacific, with the zone written** (PT).
> 3. **If the data has nothing for something the owner asked about, say so by name.**
>    Never fill the gap from memory, and never treat a missing value as a low one.
> 4. **Lead with the answer.** Do not narrate the lookups. The league tools are called
>    directly, like any other tool, never through a shell, a script or a file search.
> 5. **Wrong skill? Hand off, do not improvise.** If the question belongs to another
>    skill in this league, invoke that one now: rules and prices → `league-rules`,
>    contract options → `league-contracts`, picks → `league-draft-picks`, tag prices →
>    `league-franchise-tags`, who plays whom and the tiers → `league-matchups`, player
>    worth → `league-player-values`, a proposed trade → `league-trade-evaluator`, a
>    completed trade → `league-trade-history`, lineups → `league-lineup`, phone or
>    email → `league-contacts`, who has a player or how bad his injury is →
>    `league-player-status`, a whole offseason plan tried at once →
>    `league-roster-plan`.

Simulate an owner's offseason: they pick a choice for each player, and this skill
shows what the whole plan does to their cap, dead money, rookie picks and roster
spots over the next three seasons. Straker's planning tab is the model: one row
per player with his salary each season, the picks at their slot's salary, and the
totals at the bottom.

**The rules are not in this file, and you must not apply them yourself.** The
league tool `simulate_contract_plan` runs the same code that checks ClaudeBot's
real roster submissions, so the simulator and the submission cannot disagree.
Every price, every "not legal" and every total comes from its answer. Never
re-price an option, never decide legality from memory or from `league-contracts`'
tables, and never add up a total the tool did not give. If the tool fails (an answer
with an `error` and no `impact`), say so and stop. `ok: false` with `problems`
and an `impact` is not a failure: it is a plan with a refused choice, shown
under "What to show" below; do not fall back to doing the arithmetic by hand. **If the other
league tools answer but `simulate_contract_plan` is `Unknown tool`**, the
connector works but cannot reach the simulator: either the league gateway does
not have it yet, or this key's role does not include it. Say that, suggest
`league-contracts` for one player's options meanwhile, and tell the owner to
ask Straker; do not walk them through setting up a connector again. Only when the league tools are
missing altogether does the last section apply.

> **Editing note — do not "correct" this.** Amounts below ten are written WITHOUT
> a dollar sign. A dollar sign immediately followed by one digit is silently
> replaced at invocation time by a word taken from the skill's arguments, which
> reads as ordinary prose and has rewritten whole price tables unnoticed. Two or
> more digits (`$16`, `$375`) are safe. All figures are US dollars.

**Which skill.** One player's options and prices, or "which of my contracts
expire" → `league-contracts`. What a player is worth → `league-player-values`.
A tag's positional floor explained → `league-franchise-tags`. This skill is for
trying a set of choices together: "what if I keep these and cut him", "simulate
my offseason", "how much will I have for the auction if…", "plan my roster".

---

## How to run it

1. **Find the owner's team.** The tool defaults to the caller's own team. If the
   owner names a different team, or the connector is shared (ClaudeBot), pass
   that owner's `franchise`. Use `get_league` to turn an owner's name into the
   franchise. Never print the id.
2. **Match the owner's player names to MFL ids** with `get_rosters` for that
   team (each row has the name and the id). If the owner has not chosen yet
   ("what are my options for the plan?"), call `simulate_contract_plan` with
   `decisions: {}` instead: that answer lists every player, and for each ending
   contract every option with its price or the reason it is not allowed. An
   answer to `{}` is the team with nothing decided, never the owner's plan.
3. **Call `simulate_contract_plan` with the owner's choices**, keyed by player
   id. The owner's plan is only ever this call's answer:

   | Owner says | `option` |
   |---|---|
   | keep him (an ending contract) | ask which: short-term, long-term, extension or tag |
   | short-term, "Option A" | `short` |
   | long-term, "Option B" | `long` |
   | extend, the extension | `extension` |
   | tag, franchise him | `tag` |
   | rookie extension (2028 on) | `rookie_ext` |
   | let him go, don't re-sign (an ending contract) | `release` |
   | keep him (a contract that continues) | `keep`, or leave him out |
   | cut him (a contract that continues) | `cut` |

   If an owner gives a price ("short-term him at 23"), pass it as `claimedSalary`.
   The tool compares it and reports a mismatch. Its own price is the one that
   counts.

   "Keep" on an ending contract is not a choice the tool can price. If the owner
   has not said which contract, ask once, and show the legal options with their
   prices from step 2's answer. Do not pick one for them.

   Players the owner did not mention are left out. The tool reports each one with
   an ending contract as undecided and counts him as let go. Say so; never assume
   a choice for him.
4. **Every follow-up** ("what if I tag him instead?") is a fresh call with the
   whole plan, the change included. The tool keeps nothing between calls.

## What to show

Lead with the verdict, then the numbers. In this order:

1. **Anything refused.** Each entry in `problems`, by name, with the tool's
   reason in plain words: the rule it broke, as the `problem` text gives it
   ("he is on a plain short-term, and a second short-term is not allowed"),
   never only "the simulator refused it". Then the legal options for that player from his
   `options` list with their prices. A plan with a refused choice is not a legal
   plan: say that first, and say the totals below count him as let go
   (`impact.assumedLetGo`).
   Then each entry in `mismatches`, by name: the owner's figure, the tool's,
   and that the tool's is the one that counts.
2. **The headline:** cap left for the FA auction next season (`impact.capLeft`,
   first season) and open roster spots (`impact.spotsLeft`, out of 18 active
   plus 6 taxi). For example: "That leaves you 141 for the auction and 9 open
   spots" (figures here are only an example; use the tool's).
3. **The plan table**, one row per player on the roster, in roster order by
   position: the player, his choice (or "continuing" for a contract that runs
   on), and his salary in each of the three seasons from `yearSalaries`. A cut
   player's row says "cut" and leaves the season cells empty: his dead money is
   in the dead-money row, season by season. His `cutCost` is the total over
   every season, so if you give it, label it as the total. Then the totals rows, all from `impact`:
   committed salary, rookie picks (`rookies`), dead money (`deadMoney`), and cap
   left (`capLeft`), one column per season in `impact.seasons`.
4. **The picks**, every one, as round and slot ("1.05, 2.05, 3.08 from Kit").
   `originalPickFor` is the team the pick came from, and the answer's
   `franchise` is the team the plan is for: a pick whose `originalPickFor` is
   not that team is an acquired one, so name its original owner with
   `get_league`, never the id. Their
   salaries are in the rookie total. Say when slots are projected from the
   standings, as `dataNotes` will.
5. **Players counted at what MFL holds now** (`impact.incomplete`), by name,
   with the `problem` on his row: his cost is an estimate an LM has to check.
   A row with `salariesUnknown` shows "not known" in its season cells, never
   blanks that read like a cut.
6. **Warnings** from `impact.warnings`, in plain words: over the cap, more
   players than spots, too little cap for the open spots, or a position below
   the minimum after the FA draft.
7. **What was estimated or not checked**, from `dataNotes`, in a short list.
   Always include the franchise tag amounts being provisional when a tag is in
   the plan, and the twice-per-owner tag limit not being checked. Show every
   note that bears on this plan; leave out only a note about something the plan
   does not touch (a tag note when nobody is tagged, say).

Keep it to one table and short paragraphs. Do not explain the league's contract
rules back to the owner; everyone here knows them. Do not narrate the tool calls.

## Traps

- **Refused is refused.** When the tool says a choice is not legal, never
  present it as if it stood, and never "fix" it by choosing another option for
  the owner. Give the tool's reason and its legal options, and let them pick.
- **No what-if arithmetic.** "With him on the tag instead you'd have about N left" is a
  total the tool did not give: never write one, not even as an estimate. Offer
  to run that version instead, and when the owner says yes, call the tool with
  the changed plan.
- **The tool already applied every cap and dead-money rule** (what a release
  costs, what a cut leaves, how IR and taxi count). Report its figures; do not
  re-apply a rule from `league-rules` or `league-contracts` on top of them. If
  the owner asks why a figure is what it is, that is `league-rules`.
- **No ids, ever,** not even in the table: the tool's rows carry player ids for
  your next call, not for the owner. Use the `name` field.
- **Never stored, never submitted.** Say so if the owner seems to think a plan
  was sent: this is a simulation. Real decisions go to ClaudeBot's `/contract`
  or to the LMs.
- **Prices for a different team.** Naming another owner's team works, because
  every number behind it is already visible to every owner. Say whose team the
  plan is for in the first line.

## If the league tools aren't there

If `get_rosters`, `get_future_draft_picks` and the other league tools are
missing, **the connector is not set up.** This plugin ships no credentials and no
league data — the skills are instructions, and every fact comes from tools.

Say so plainly, and give the fix for the app the owner is using:

> Ask Straker for your personal Dynasty of Whiners connector URL. It is one paste:
> - **Claude:** add it at **claude.ai → Customize → Connectors → Add custom
>   connector**, named `DOW`. Choose **No sign-in** if it asks, and leave every
>   OAuth and API key field empty: the key is already in the URL. It has to be a
>   personal Claude account — Team and Enterprise accounts can't add their own
>   connectors, and the option simply won't appear.
> - **Codex:** add it at **Settings → MCP servers → Add server** as a Streamable
>   HTTP server named `dow`, with no bearer token or headers, then restart Codex.

If the tools exist but return a 401, the key is wrong or has been revoked; the
response carries a `help` field saying what to do. Same fix: ask Straker.

**Never answer from memory, from the examples in this file, or from general NFL
knowledge when the tools are unavailable.** There is no league data without the
connector, and a plausible-looking answer is worse than no answer.
