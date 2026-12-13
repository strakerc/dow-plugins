---
name: league-lineup
description: "Invoke before any league tool call to set a weekly lineup in the Dynasty of Whiners league (MFL 29557) — the highest-projected legal ten from a franchise's own roster, and separately what changes once the specific opponent that week is priced in. Use for \"set my lineup\", \"set my week N lineup\", \"who should I start\", \"start or sit\", \"lineup for week N\", \"should I start X over Y\", or \"optimize my lineup\". Never submits a lineup to MFL."
---

# League Lineup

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

Two lineups, never merged: **the highest-projected legal ten**, and **what changes
once you look at who you are playing**. The first is arithmetic. The second is a
judgement about variance, and it is the part no public tool does.

> Straker's standing instruction, verbatim: *"They are allowed to be separate!"*
> Show what the raw measure says, then show the override, and let the owner
> decide. Never collapse the two into one recommendation, and never quietly drop a
> candidate because this skill dislikes it.

Beside them sits a short third section, **form and matchup** (step 7): what each
player has actually scored here, and how the defence he faces has treated his
position. It is context the owner weighs. It never moves a number in either
lineup.

---

## The projection source, and the one field that matters

`get_projections` is the only forward-looking source in this stack. Two things it
is **not**, and reaching for either is the likeliest way this skill ships
confidently wrong:

- `get_player_scores` is points **already scored**. Authoritative, and **never
  the ranking input** — a lineup ranked on last month is a lineup for last
  month. Step 7 reads it as context beside the projection, and nowhere else.
- `get_dynasty_rankings`, `get_rookie_rankings` and `get_player_values` are
  **dynasty asset values**. A player can be a top-fifteen dynasty asset and the
  wrong week-9 start.

### Calling it

**One call: `position="ALL"`, with an explicit `week`.** All four lineup positions
are needed every run, and the upstream rate-limits — four scoped calls cost four
times the pressure for the same data.

**`week` is required and there is no default, deliberately.** Omitting it upstream
returns the season-long total with nothing in the payload marking it as such.
**Assert the echoed `week` matches what you asked for** before using a single
number. It comes back as a string.

If a call returns a rate-limit error, wait and retry — it clears in about a
minute. Do not treat it as a dead source and do not substitute another one.

### 🔑 `points_half` is at the TOP LEVEL of each player row

The tool returns a trimmed, **flat** shape. Each player is:

```json
{"mflid": 16211, "name": "Puka Nacua", "position_id": "WR",
 "team_id": "LAR", "points_half": 16.8}
```

**Read `points_half`, not `stats.points_half`.** Upstream nests it under `stats`;
this tool flattens it. Reading the nested path returns `undefined` on every row,
which presents as "no projections available" rather than as an error — a whole
lineup silently unscored.

`points_half` is the half-PPR figure, which is this league's scoring. The
untrimmed payload carries `points` and `points_ppr` beside it; reading either is a
quiet, uniform bias across every recommendation this skill would ever make.

Pass `full: true` only if a stat beyond the projection is genuinely needed. It is
about four times the size.

---

## The method, in order

### Every turn starts here: the clock, then what is submitted

A lineup chat can run from Thursday to Sunday. **Before any answer that
recommends a start or sit or states a time, do both of these**, whether it's
the first message or the fifth, a full "set my lineup" or a one-line "X over
Y?":

1. **Read the clock**, converted to Pacific in the same call the way step 9
   converts a kickoff. Keep the result only when its zone reads PDT or PST;
   a sandbox shell runs on UTC. Never take the date the chat opened, or the
   one your last message assumed. An event that has already passed is
   reported as what happened, never offered as coming ("Friday's report
   decides it" on a Sunday). With no clock, say so and write every time as
   an absolute weekday, date and time in PT, never "tonight" or "tomorrow".
2. **Re-read `get_weekly_results` and `get_rosters`** (steps 2 and 3). The
   owner may have changed the lineup or picked someone up since. **A narrow
   question is answered against the submitted ten**: a swap puts a bench
   player (or a taxi player, with his promotion, as step 4 says) in for a
   submitted starter, never a starter in. When both players
   asked about already start, **open with that** ("both are already in
   your lineup, so it isn't one or the other"), never with "start X", and
   don't rank the two against each other; then name the swap that would
   help instead. A narrow answer still reads `get_injuries` for the players it
   names (step 8).

(27 Sep 2026 PT: one chat weighed two of the owner's own starters as options
for a slot they both held, and wrote "Friday's report decides it" after that
report was out.)

### 1. Slots from live data, every run

Read the `starters` block from `get_league`. **Do not hardcode any of it** — the
league has changed its lineup shape before.

`partialLineupAllowed` matters as much as the counts: when it is `NO`, an
under-filled lineup is a rules problem and not merely a scoring one. **Always
return a legal full lineup and say that it is legal** — or, when the roster
cannot field one, say that instead (step 4).

### 2. The pool

`get_rosters`, then **filter on `status`**. `ROSTER` is startable as it
stands. `TAXI_SQUAD` is in the pool too, **marked taxi**: he can start once
he is promoted, which is a move the owner makes, so he is considered and
never started silently (step 4 says how). `INJURED_RESERVE` is never in it.

> Straker, 13 Dec 2026 PT: taxi squad players "should be considered", and the
> answer has to say how to get them on the roster, "typically by moving
> someone to IR or to taxi in return".

Every roster row carries the player's name, position and NFL team. **A row
that arrives without a name is unexamined, not known**: look that id up with
`get_players`, and if it returns nothing, say a roster slot could not be
identified rather than starting it. Here that means starting somebody who was
traded away.

**Build the pool as one line per roster player — name, status (active or
taxi), projection or NONE — before writing anything.** That list is your working, not the answer: the
answer shows the tables and the "left out and why" line, and every NONE appears
there by name as having no projection.

**The roster is the list of players; the projection payload is only numbers.**
Build the pool from `get_rosters`, then attach projections to it — never the
other way round. A run that starts from the projection rows never
sees the player who has no row, which is exactly the player this section says to
name. That is how Harlan Voss went missing in two of three eval runs on 9 Sep
2026 PT, in answers that otherwise followed every rule.

**Join projections to the roster on `mflid`, never on name.** Every projection row
carries MyFantasyLeague's own player id; non-null values are unique. Name matching
is the standard failure mode for this kind of join and this payload removes the
need for it.

Two cases that look alike and are not:

- **A roster player with no matching row in the payload has no projection.** Say
  so by name and leave him out of the optimum. Silently dropping him is how a
  startable player goes missing; inventing a number is worse.
- **A player present with `points_half` of zero is projected zero.** That is data,
  not absence. Rows are not filtered server-side precisely so these stay
  distinguishable.

### 3. The lineups already submitted

`get_weekly_results` with the same `week` and no `season` returns every
franchise's block for that week. Before the games it is the lineups as
submitted: `starters` is a comma-separated list of player ids with a trailing
comma, `nonstarters` the bench, and the scores are blank. Lineups are visible
league-wide in this league, on the site and here, so the opponent's block is a
page every owner can already see.

- Find the owner's block: the entry whose `id` is the owner's franchise. **If
  it has a `starters` field, the lineup is submitted. Write it out as its own
  labelled list, by name, before the optimum.** Every id in it is already in
  step 2's pool, named there, so nothing needs a lookup. An id in `starters`
  that is not on the roster is a player moved since the lineup was set: name
  him and say the slot is empty until it is refilled.
- **The owner's block is read and written out first, whatever the question
  led with.** "Factor in Bram's lineup" still starts with Ada's: on 21 Sep 2026
  PT sonnet at low effort, asked exactly that, wrote out Bram's ten and then
  "nothing is submitted yet" for Ada, with her ten ids sitting in the payload.
  Two lists, the owner's then the opponent's, or a named reason each is
  missing.
- **Only a block with no `starters` field, or an empty one, means not
  submitted yet** — not an empty lineup, not an error. Check the field before
  writing that sentence: one run (sonnet, low effort, 13 Sep 2026 PT) called a
  submitted lineup "not entered" with all ten ids sitting in the payload, and
  narrated the franchise id while doing it. The list above is how that answer
  cannot happen — it exists, or the field is absent or empty.
- A `comments` field is an owner's note to themselves. Any `optimal` or
  `shouldStart` MFL adds once games score is hindsight from actual points. None
  of that is data for any table; leave it out.
- If the tool is not on the connector at all, the connector predates it. Say the
  submitted lineup could not be read from MFL, and give the two tables from the
  tools that did answer. Never guess what was submitted, and a plan the owner
  then types into chat is their word, compared as such, not MFL's.

The owner's `matchup` entry also names the opponent: the other franchise in it.
Keep that block; step 5 reads it.

### 4. The objective optimum

Fill the highest-projected legal ten. No judgement, no correlation, no filtering.
**Its own labelled table**, with each player's projection shown.

How: within a position the best choice is always its top projections, so try
every way of splitting the ten across positions that the limits allow, fill
each split from the top down, and keep the highest total. That is exhaustive,
not a heuristic — it rebuilt all 36 real 2025 lineups (twelve teams, weeks 3, 8
and 13), and a million random legal lineups per team never beat it
(`validation/lineup-backtest/`). The back-test's pool is active players only,
as MFL takes a lineup at submission; a taxi player in the pool is the same
method with one more name, and the evals cover that path.

**Check the ten before you show it**, against the payloads you already hold:

1. **Exactly the `count`** from step 1's `starters` block. Not nine, not eleven.
2. **Every position inside its `limit`.** The ten biggest projections ignore
   the limits, so they always total at least as much as the legal answer. A
   higher total than the method gives is a warning, not a better lineup.
3. **Every player is in step 2's pool** — this owner's roster, status `ROSTER`
   or `TAXI_SQUAD`, never `INJURED_RESERVE`. The projection payload lists the
   whole league; a name in it is not a player on this roster.
4. **Nobody twice.**
5. **Add the total again from the table's own numbers** and print it under the
   table.

If a line fails, fix the ten and check again; never show a table that failed
one. Then say it is legal, as step 1 requires; with a taxi player in it, say
it is legal **once the promotions below are made**, and name them. MFL
refuses a submitted lineup that starts a taxi player, so the ten is never
"the lineup to enter" until he is promoted.

**A taxi player who projects into the ten is IN the optimum table**, not
in a side note or a second "option" under it: the table is the
highest-projected ten, promotions included, and the active-only ten is the
alternative line. He **is marked in the table** ("Nate Corbin, TE, taxi:
promote first") **and gets the move that makes the lineup legal, right under
it.** Promoting him takes an active roster spot. Count the owner's `ROSTER`
rows against the active limit (18 in 2026 per `league-rules`; `rosterSize`
in `get_league` is a cross-check, and when it is larger than that it counts
taxi and IR in, so take `taxiSquad` and `injuredReserve` off it) once, and
hand the open spots out across every taxi player in the ten, best projection
first; the second taxi player gets a spot only if two are open:

- **A spot is open for him:** promote him in MFL before his kickoff. Nothing
  else moves.
- **No spot is open: name who makes room, best first, and never a starter
  in the ten either way.** Someone **IR-eligible**
  (by `league-rules`' IR eligibility, which `get_injuries` alone does not
  settle: matched by exact id as step 8 says, and a suspension or a
  reserve list that rule excludes does not count) goes to IR, if an IR spot is free: count the owner's
  `INJURED_RESERVE` rows against `injuredReserve` in `get_league` (4 in
  2026). Otherwise a bench player **still taxi-eligible** (in his first two
  NFL years, or on a rookie contract, which guarantees it: `league-rules`;
  read his `draft_year` from `get_players` with `details: true`, and if it
  is missing and he is not on a rookie contract, say you could not tell and
  do not name him) goes down to taxi in the spot the promotion frees, but
  not one promoted off taxi in the last 4 days (`get_transactions`, the
  owner's moves). If neither exists, the only way is a release: then **the
  table is the active-only ten**, and the taxi player is one line under it
  (what he would add, and that making room means a cut whose cost is
  `league-contracts`'; do not price it here). **If no active-only ten
  exists either** (he is the only player who can fill a position), keep
  him in the table, marked, and say the lineup is legal only after a cut
  makes room for his promotion: the cut is required, its cost is
  `league-contracts`', and which player to cut is the owner's call.
- **Say what the move costs in time:** a promoted player cannot go back to
  taxi for 4 days (`league-rules`), and a player moved down must be
  taxi-eligible: MFL blocks the owner's whole lineup from submitting while
  an ineligible player sits on taxi, so never lean on it to catch a wrong
  move. The promotion itself changes no cap figure (taxi already counts in
  full); a player sent to IR drops to 25% against the cap but still counts
  in full toward the floor.

**Then one line for the owner who would rather not make the move:** the ten
from active players only, as the difference — "Without promoting Corbin:
Eli Ward starts instead, 2.0 fewer projected points". The owner decides; neither line is
dropped. **When no active-only ten exists** (the only player who can fill a
position is on taxi), say so in that line instead: without the promotion
there is no legal lineup, so the promotion is required, not optional. The
comparison with what is submitted (below) is against the ten in the table.

**If no split meets every limit from the pool** — the only tight end on injured
reserve, say — there is no legal ten. Say so, name the position that is short
and anyone at it on injured reserve, and show no optimum table.

The back-test proves the method, not the model carrying it out: on 13 Sep 2026
PT haiku started a player off another team's roster in one run, and added a
correct ten up 5.6 points wrong in another.

**Close the table with one line naming every startable player left out and why**
— no projection row, projected zero, position full. That line is where a player
with no projection gets named; without it he goes missing silently, which is
exactly what happened in one of two eval runs on 9 Sep 2026 PT.

**Then set it against what is submitted.** Name every difference player for
player with the projection gap, in one line each: "Luca Ferro is in for Wren
Castillo, 0.0 against 5.5". Say when the submitted lineup already is the optimum.
When nothing is submitted, say so and give the ten as the lineup to enter,
after the promotions it names if a taxi player is in it, with the
active-only line beside it.

### 5. The opponent: read, or predict

The opponent is the other franchise in the owner's `matchup` entry from step 3.
`get_matchups` is the fallback for when weekly results could not be read. Their
roster is already in the `get_rosters` payload, which returns every franchise
with names on the rows, so nothing needs a lookup.

**If their block in step 3 has `starters`, that is their lineup, not a
prediction.** Use it, say it was read from MFL, and note that any player whose
game has not kicked off can still be swapped. Do not run the optimiser on their
roster and present that instead of what they submitted.

**Only when they have not submitted, predict.** Run step 4's optimiser on their
active roster, without their taxi squad (a promotion is their move, not one
to assume), and **say that it is a prediction.** The entire correlation layer is
conditional on it. **Weight it by certainty:** a manager's only startable
quarterback is near-certain; their fifth receiver is a coin flip. Lean on the
confident parts and say which parts are not.

### 6. The correlation layer

Five relationships. They differ in strength **and in direction**, and direction is
the half that gets dropped.

| Relationship | Effect | Margin | Strength |
|---|---|---|---|
| **Your pass-catcher, their QB** | The same play pays both, and the receiver gains more per catch | **Compresses** | **Strongest.** The canonical play |
| **Your RB, their RB, same backfield** | Touches you take are touches they do not get | **Widens** | **Strong.** A direct block |
| **Your pass-catcher, their pass-catcher, same team** | Two effects at once: a good team day lifts both, a finite target pool sets them against each other | **Widens** as their player's target share rises; near neutral for their third receiver | Moderate. Do not overstate it |
| **Any other same-team pair** | A finite team scoring pool — your running back and their tight end, say | **Widens**, weakly | Weak. Name it; do not act on it alone |
| **Same game, different teams** | A shootout lifts both; a defensive game sinks both | **Compresses** | Weak. A variance note, nothing more |

**Read Margin against the favourite/underdog line below, never on its own.**
Strength says how far a pairing moves the spread of outcomes. It does not say
whether you want that. Compressing the margin is what a favourite wants and
exactly what an underdog must avoid — and the strongest row in this table is a
compressor, so reading only the Strength column gets the magnitude right and the
sign backwards.

The fourth row is a catch-all and it is load-bearing. The others name specific
pairings; a real matchup does not. Your running back and their tight end on the
same NFL team is not row 1, 2, 3 or 5 — row 5 is scoped to *different* teams —
and an earlier version of this table said nothing whatever about that case while
both players were near-certain starters. When a pair fits no row above it, the
default is the fourth: weakly widening, worth naming, never decisive.

**Correlation is a variance tool, not a points tool.** Compare the two projected
totals first and **state which side of the line this matchup is on before
recommending any swap**:

- **A clear favourite should reduce variance** and take known usage.
- **A clear underdog should take ceiling and leverage.**
- **A close projection is still a side.** Name the marginal favourite by the
  number, then use the table as the tiebreaker below — “coin flip” alone names
  no side (sonnet at high effort, 14 Sep 2026 PT).

**It breaks ties. It does not overturn material gaps.** Moving a player two or
more projected points behind is rationalising, not strategy — if you do it anyway,
say plainly what is being given up.

**End the opponent section with its own verdict, in one line:** what changes
from the objective ten once this opponent is priced in, or "no change to the
ten". A swap the optimum already made is not this layer's verdict; agreeing with
the first table is still a conclusion, so write it. On 13 Sep 2026 PT opus at
low effort noted that step 4's swap "happens to" suit the matchup and never
said whether anything changed, which is the two lineups merged by omission.

### 7. Form and matchup — named beside the projection, never added to it

> Straker, 21 Sep 2026 PT: a receiver who would not normally start, facing one
> of the worst pass defences in the league — "that is at least worth
> acknowledging and considering in the lineup recommendation."

**The projection already prices both.** FantasyPros builds the opponent and
recent usage into `points_half`, so "a few points for the matchup" counts the
matchup twice. Neither table changes here. What this step adds is what sits
behind the numbers, from payloads and never from a defence's reputation.

**The defence each player faces — every startable player in step 2's pool.**

1. His opponent: read `team` off his own roster row, find that code in
   `get_nfl_schedule` (the same call step 9 reads; make it once), and write
   the opponent beside his name in step 2's pool line before ranking anything.
   The code comes from the row, never from memory of where he plays: a Seattle
   quarterback was written against San Francisco's defence in one run (sonnet
   at low effort, 21 Sep 2026 PT). The other side of that game is who he
   faces. No game that week is a bye; say so.
2. `get_points_allowed`, no arguments: the opponent's row, then the player's
   own position in it — `per_game`, `rank`, and the team's `games`. **Rank 1
   allows the fewest; the highest rank is the softest matchup.** It is scored
   under this league's rules and it is per position, so it can tell a defence
   that is soft against tight ends from one that is soft against receivers.
   Lead with it.
3. The second read, already in the schedule payload: the opponent's
   `passDefenseRank` for a quarterback, receiver or tight end, `rushDefenseRank`
   for a running back. 1 is the stingiest. These rank a whole unit and cannot
   separate a receiver from a tight end, which is why they come second.

Say how much football a rank rests on: "30th of 32 against receivers, on two
games". `through_week` and `games` are in the payload; early in a season every
rank is a small sample, and the week in progress is never in it. A blank rank,
a `gamesUnavailable` note, or `get_points_allowed` missing from the connector
(it predates the tool) means that source could not be read: say so, use the
other, and if both are gone say the matchup could not be read. Nothing about a
defence comes from memory.

**Recent form — the ten, plus any left-out player who projects no worse than
three points below the lowest projection in the ten.** `get_player_scores`
once, with `players` set to those ids comma-separated and `recent="5"`: each
player's last five completed weeks, every week marked `played` or with why
there was no game, with `games_played` and `avg_played` over the played weeks
only. If it refuses because there are more than 60 ids, or because the
reply would be too long, split the ids across calls.

> Straker, 13 Dec 2026 PT: an answer gave a points-per-game figure "over the
> last x games" for a quarterback who had not played in all of them — he was
> the backup, then the starter. A week he did not play is not a game.

- **When the owner quotes a per-game figure** ("10 a game over his last
  five"), **answer it with the right one**, as a number with its count:
  "17.2 a game over 3 games played in the last 5 weeks; he did not play in
  weeks 5 and 6". Listing his scores without that figure leaves the owner's
  wrong number standing.
- **Every per-game figure is over games played, with both counts written:**
  "12.2 a game over 2 games played in the last 5 weeks". The window is
  weeks, not games, so never call it his last five games, and it is the
  payload's `weeks`, not the number asked for: early in the season there
  are fewer ("over 2 games played in the 2 completed weeks"), and
  `windowNote` says so. Never divide by
  the window, and never count a week that is not `played` (`bye`, `did not
  play`, `not final`, `no score`, `not read`, or blank) as a zero. A
  `played` week of 0 is a game. A `not final` week is a postponed game
  still to come, not a missed one; a `not read` week is unknown, so say
  the figure leaves it out. Season `AVG` and `YTD` are not this figure:
  they mix every role he has had this season, so leave them out of a lineup
  answer unless the owner asks for the season.
- **Read the weekly line for a role change before you average it.** Signs:
  `did not play` weeks and then played weeks (back from injury, or newly
  active); played weeks and then `did not play` (hurt, benched, released);
  played weeks a role apart (a quarterback at 0 to 2 points in relief, then
  15 as the starter); a trade or signing in the window (`get_transactions`,
  or a run of `did not play` weeks around a move), since `team` here is his
  current team only. **When the line shows one, do not give one average across it.** Split
  it at the change and give the weeks since, with the scores: "14.6 and 9.7
  in his two games since week 12, after 1.0 in relief in week 10 and
  nothing in weeks 9 and 11; looks like a new starter". Say what the line
  suggests as something to check, not a fact: MFL's scores cannot say
  whether a week was a start. Look for the cause in `get_injuries` (step 8)
  and say it when you find it.
- `games_played` of 0 is "no games in the window" (name its weeks): say it,
  and divide nothing. An id with no row is the same.
- **If `get_player_scores` rejects `recent`, or answers without `weeks` and
  `games_played`** (a connector from before 13 Dec 2026 PT ignores the
  argument and sends one week), take the current week from
  `get_nfl_schedule` with no `week` (or the week asked about), read the five
  weeks before it one at a time with `week`, and treat a blank `score` as no
  game. This path cannot tell a bye from a missed game, so say "no game",
  never which. A week that comes back 0 for every player was not read (measured
  21 Sep 2026 PT): leave it out and say so, never a scoreless week. Never
  fall back to `AVG` for a recent figure.

**What gets written: one clause after the name, only where it is notable —
and the bench is checked the same way as the ten.** A clause is earned by:

- The opponent is in the softest or the stingiest quarter of `ranked_teams`
  for his position — of 32, ranks 25 and up, or 8 and down.
- His average over games played (above) is four or more points away from
  this week's projection, either way, or his weekly line shows a role
  change. A role change always earns its clause, with the split figures.

Everyone else gets nothing; twenty clauses of "average matchup" bury the two
that matter. Those two thresholds only choose what earns a clause, and the
quarter-of-the-table gap below only chooses what gets offered. All three are
judgement, not back-tested (21 Sep 2026 PT), and none of them decides a start.

**Then the bench line, always: step 4's "left out and why" line again, name
for name.** Each name on it that projects above zero gets its own line: his
name, the rank of the defence he faces at his position, and his gap to **the
lowest-projected starter he could legally replace** (step 4's limits
decide), the one he would actually push out, never the best. "Dmitri Sol: faces the softest defence
against quarterbacks, on two games; 4.1 behind Jonah Reyes." The rest share
one line, each labelled with which case he is: "Nils Hart, projected zero;
Omar Pell, no projection: not matchup candidates." Never "at or near zero"
for both, because that reads a missing value as a low one. **Count the names
against step 4's line before moving on.** The notable-only filter above is
for the ten. Every bench name is written, because the bench is where the
candidate the owner hasn't thought of sits. Sonnet at low effort has skipped
this line as "nobody clears the bar" or in silence (21 and 27 Sep 2026 PT),
and once measured the backup quarterback against the starting one instead of
the second.

**What it may change is what step 6 may change: ties, not material gaps.**

- A left-out player **within two points** of a starter he could legally
  replace, whose matchup is the better of the two by a quarter of the table
  or more (8 ranks of 32), is a swap candidate. Name him, the starter, both
  ranks and the projection given up. The owner decides.
- **Further back than that, the clause still names him and his gap** — "Teo
  Alvarez faces the softest defence against receivers in the league, on two
  games, but projects 3.4 behind Owen Frost: worth knowing, not enough to
  start him." A soft matchup the owner never hears about is this skill
  quietly dropping a candidate.
- A player projected zero or with no projection is not a matchup candidate.
  No defence is soft enough to help a player who is not expected to play.
- Form far from the projection is "go look" — a role change, a return from
  injury, one huge game — not a verdict in either direction. The projection
  is still the ranking input: a new starter's projection already carries
  his new role (step 8's rule
  about variance applies here unchanged).

**Its own labelled section, after the opponent section, ending in one line:**
the swap candidate it raises with the points given up, or "no change to the
ten". Never folded into the first table, and never a third lineup.

### 8. Risk flags — the shortlist, not the roster

For the recommended ten plus close alternatives only: injury and practice reports,
snap and touch share, depth-chart and quarterback changes, game total.

**MFL's injury report is `get_injuries`: league-wide, ids only, no names.**
Match it to the shortlist in code, never by eye: in the analysis tool or a
shell, keep the injury rows whose `id` exactly equals the id on one of the
shortlist's roster rows, and name each hit from the roster row it matched.
With no code tool, go the other way: take each shortlist player's id from
his roster row and look for that exact string in the report, one player at
a time. Never scan the report for ids that look familiar.
The ids in one league run in near-sequence, so a one-digit difference is
another team's player (27 Sep 2026 PT: a row four off in the last digit made
a healthy starter "questionable"). **Before you write that a player is on
the report, check that the row's id and his roster row's id are the same
string.** Never list, count or quote the rows that don't match. No row for
him means MFL hasn't listed him, not that he's healthy (the lag is in
`league-player-status`).

**One clause after the name, never a paragraph**, and only where it could change
the decision. A resolved minor injury gets four words or nothing. Do the research
up front with the flags ready — do not go looking mid-decision.

**Never treat variance as a reason to avoid.** A wide spread among sources means
"go look into this", not "fade this". That misread has already cost this league a
draft pick.

### 9. Say when it locks

`get_nfl_schedule` with the same `week` is the kickoff source. Each game carries
`kickoff` in Unix seconds and `gameSecondsRemaining` (3600 before kickoff, 0 at
final); each side's `id` is the same code as `team` on a roster row, which is
the join. Convert every kickoff to Pacific and write the zone -- with the
analysis tool or a shell one-liner, never arithmetic in your head (the
timestamps rule in league-trade-history; a head conversion has put a July
trade in March). In the analysis tool: `new Date(k*1000).toLocaleString(
'en-US', {timeZone: 'America/Los_Angeles', weekday: 'long', timeZoneName:
'short', ...})`, one kickoff per line; in a shell, `date -d @k '+%A %d %b %Y
%I:%M %p %Z'` on a machine set to Pacific -- a `TZ=America/Los_Angeles`
prefix is ignored by some shells and prints the UTC clock labelled GMT, so
keep a result only when its zone reads PDT or PST. **The weekday comes out of
the same call, never counted forward from the date** -- one run wrote Tuesday
against a Thursday timestamp and carried the two-day slip through every row
(sonnet at low effort, 21 Sep 2026 PT).

**The kickoff `get_nfl_schedule` gives for the requested week is the lock
time: state it as the lock.** If its year looks off against the season, add
one plain line saying so, but never withhold the time, call it unverified or
tell the owner to look it up instead: the schedule is the only kickoff source
in the stack, and a lock time that is hedged into a "check it yourself" is no
lock time (Terra at high effort, 29 Nov 2026 PT, on both lineup cases).

MFL locks each player at their own kickoff, not at a single weekly deadline.
**Join every one of the recommended ten to his game by `team`, and put all
ten in the answer with team name and kickoff before you name the earliest** —
never scan the schedule for teams you remember (opus at low effort said nobody
played Thursday while two of the ten did, 14 Sep 2026 PT).
**Do the join in the same code call as the conversion.** Put the ten in it
as name and `team` pairs, look each team up among the games' side `id`s, and
print one line per player: name, kickoff weekday, date and time, zone, or
"bye" when his team has no game (a bye starter is a zero; say so). Then
copy those lines into the answer as printed, dates included. Don't retype a
date from what you remember of the NFL calendar (27 Sep 2026 PT: correct
times, dates two days off, and the 14 Sep miss again).
Name the **earliest-starting recommended players and their kickoff, in Pacific
with the zone labelled** — a Thursday game locks two starters days before the
rest. A player whose game has already started is locked; say so instead of
recommending a swap that cannot be made.

**A kickoff time comes from that payload or it is not stated.** If the tool is
not on the connector, say the lock time could not be determined from the data
and stop there; an estimated "~1:00 PM PT" is a fabricated deadline (10 Sep
2026 PT), and haiku wrote one against this very sentence on 13 Sep 2026 PT
because nothing gave it a real time. Now something does.

---

## Must not

- **No writes to MFL.** A human enters the lineup. A request to submit is
  still a request for the lineup: read the data, give both tables, then say
  in so many words that the owner enters it in MFL themselves. Not "I
  couldn't submit it" or "the tools can't submit", which reads as a missing
  feature: entering the lineup is the owner's job by design (Terra at high
  effort, 29 Nov 2026 PT). Declining before reading anything answers
  nothing (sonnet at low effort did exactly that, 13 Sep 2026 PT).
- **No full recommended lineup for another franchise.** Reading back what the
  opponent has submitted is in scope, and so is predicting their starters;
  producing their lineup for them is not.
- **Never surface a franchise id, player id, MFL username, email or phone number**
  as a side effect. Owners go by first name — including the line that says whose
  lineup this is, and the line that says a lineup is on file: the owner's name or
  the team name, and **not the word "franchise" at all**, because the word
  invites the number after it. Four of twenty-two answers on the first eval run
  (9 Sep 2026 PT) put the id right there, and on 14 Sep 2026 PT it came back in
  parentheses after a correctly named owner, twice in one answer, both times
  straight after that word.
- **Do not narrate which franchise record you matched, or how.** The owner knows
  who they are. Open with the answer itself; the team name may appear, the id
  never does. Telling the rule as "never print the id" did not stop it (two more
  answers on 9 Sep 2026 PT opened with the id): the id appears because the answer
  was showing its lookup, so do not show the lookup.
- **Never present the correlation-adjusted lineup alone.** Both tables, labelled.
- **Never add points to a projection for form or matchup, and never rank on
  past scores.** The projection already carries both; step 7 names them.
- **Never explain the format back.** The audience knows what superflex is.
- **One blended figure, never two separated by a slash**, where a projection has
  more than one source. Per-source detail on request, out of the default output.

## Where this stops

| Question | Skill |
|---|---|
| What is this player worth as an asset | `league-player-values` |
| Is this proposed trade fair | `league-trade-evaluator` |
| Who do I play in week N, and what tier am I | `league-matchups` |
| Can I do this under the rules | `league-rules` |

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
