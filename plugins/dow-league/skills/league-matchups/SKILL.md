---
name: league-matchups
description: "Invoke before any league tool call for schedule questions in the Dynasty of Whiners league (MFL 29557) — who a franchise plays in a given week of any season, including a season whose schedule is not loaded yet, which scheduling tier a team is in and why, and strength of schedule. Use for \"who do I play\", \"who do I play in week N\", \"when do I play X\", \"what tier am I in\", \"how are the tiers decided\", \"scheduling tiers\", \"tier 1\", or \"who has the easiest schedule\". Read-only: the raw schedule payload is franchise ids, which this skill resolves to owners, and it never generates a schedule."
---

# League Matchups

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

Read-only schedule lookup. **MFL is the schedule; this skill reports it.**

> **Never generate a schedule to answer a lookup.** Generation lives in
> `league-schedule`, which is LM-only, and it produces the artifact of record.
> If two people generate schedules they get two different valid answers, and
> neither is the one the league is playing. If MFL has no schedule loaded for
> the season yet, say exactly that. Do not fill the gap with a plausible one.

## Getting it

`get_matchups` returns pairings by week — no lineups, no scores. Pass `week` for
one week, omit it for the season.

That narrowness is deliberate. `get_weekly_results` also contains the schedule,
but it carries every franchise's submitted lineup, bench and per-player scores —
the `league-lineup` skill's data, and twelve lineups are not an answer to "who
do I play". More to the point, **an empty `weeklySchedule` from `get_matchups`
is the one measured signal that nothing is loaded**; what weekly results returns
for an unloaded season has never been measured, so it cannot confirm or deny
that. If `get_matchups` is unavailable, say the schedule tool is not reachable —
do not reach for weekly results instead.

## The three tiers, and why anyone asks

The regular season is built from a tiering of the previous season:

- **Tier 1 — the four teams who played in the final two playoff games**, the
  championship and the third-place game. **By playoff finish, not by scoring.**
  This is the part people get wrong; getting it wrong once rebuilt a whole
  season's schedule.
- **Tier 2** — the next four by regular-season points for.
- **Tier 3** — the bottom four by regular-season points for.

Tier 1 plays a harder schedule; Tier 3 an easier one. That is the point of the
system, so "why do I play them twice" usually has a real answer.

**Regular-season points for is not MFL's `pf`.** That field covers every scoring
week, and non-playoff teams keep playing consolation games, so all twelve
franchises carry points from weeks 15 on. Subtract those before ranking anyone,
and say you did.

**2026 note.** The schedule was rebuilt on 7 Sep 2026 PT after the original was
built on a superseded reading of the tiering rule. Straker moved from Tier 1 to
Tier 2 and Gabe from Tier 2 to Tier 1; Tier 3 was unchanged. Weeks 4, 8 and 12
differ from what owners saw before that date. If someone's memory of their
schedule disagrees with MFL, this is why — MFL is right.

## Answering well

- **Lead with the matchup**, then the context. "Week 6 you're at Pat." That
  sentence is the whole pairing: the opponent by first name, and never the
  pairing restated as the two franchise ids "in the schedule". Sonnet at high
  effort appended exactly that to a correct answer, 14 Sep 2026 PT.
- **Name the tier and the reason** when tiers come up — "Tier 1, because you
  were in the third-place game" is an answer; "Tier 1" is a label.
- **Strength of schedule is a comparison**, so state what you compared: opponent
  tiers, or opponents' prior-season regular-season points, and which.
- If the season's schedule is not in MFL yet, say so plainly and stop.
- Don't explain the format back to the reader.

---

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
