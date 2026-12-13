---
name: league-player-values
description: "Invoke before any league tool call when an owner asks what a player is worth, or which of two players is the better asset, in the Dynasty of Whiners league (MFL 29557) — market value, what his contract costs against it, and whether that makes him an asset or a liability here. Use for \"who's the better asset\", \"X or Y as an asset\", \"what's X worth\", \"is he overpaid\", \"should I keep him at that price\", \"who should I take with this pick\", \"should I draft X\", or sizing up someone else's roster. The board's ranking is one answer; what the asking owner already holds is the other, and both are given. A raw value lookup treats a missing price as a low one; this skill does not. Not for \"who should I start\" (league-lineup) or a proposed trade (league-trade-evaluator)."
---

# League Player Values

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

**A player's price is public. What he is worth *here* is not.** Every external
site prices the player; none of them knows he is signed through 2028 at $16, or
that his owner is $14 over the cap and has to move someone.

That gap is this skill. Market value sets the price; the league data decides
whether that price is a bargain or a problem.

---

## The recipe

| Need | Call |
|---|---|
| Market value, by name | `get_player_values` — semicolon-separated, "First Last" or "Last, First" |
| Can't find a name, or want picks | `list_values` — substring search; picks sit under position `PICK` |
| Consensus rank cross-check | `get_dynasty_rankings` — superflex board, pinned server-side |
| Rookies | `get_rookie_rankings` |
| Salary, contract type, contract end year, IR/taxi — and always the asking owner's roster before a recommendation *for them*, even when they have said what they hold | `get_rosters` (add `franchise_id` for one team) |
| Whose cap is under pressure | `get_league` → `bbidAvailableBalance`, then `get_salary_adjustments` |
| Actual production under our scoring | `get_player_scores` — **pull `week=AVG` as well as `YTD`** |
| Is he even owned | `get_free_agents` — the only authority on this |

**Report one market figure, not two.** `get_player_values` returns a real value
number; `get_dynasty_rankings` returns a *rank*, which is a different unit and
cannot be averaged into it. Lead with the value. Use the rank as a **cross-check**
— and when the two disagree sharply, say so as a finding rather than splitting
the difference. The properly weighted blend of the two only exists inside
`evaluate_trade`, and only for assets in a specific trade.

## The part no external source has

Once you have the value, the league data is what makes it mean something:

- **What he costs, and for how long.** `contractStatus` is the FINAL year of the
  deal, so years remaining = `contractStatus` − season + 1.
- **Whether the contract can be escaped.** Cutting a non-rookie deal costs 100%
  of the remainder. A rookie deal can be cut between years 1 and 2 for nothing.
  **A cheap long deal and an expensive long deal are opposite things**, and the
  length is what makes each of them so.
- **What his owner can actually do.** Someone against the cap has different
  options than someone with room, and that changes what he can be had for.

**The contract is the asset.** An above-market contract is a liability no matter
how good the player is, and a below-market one is worth more than the name.

---

## Traps, all of which have cost something here

- **Read `notes` on the rankings payload, and pass a caveat on in one clause.**
  Since September 2026 FantasyPros serves a limited public board and the tool
  says so ("FantasyPros returned only N players — expected at least M"). Say the
  board is thinner than usual; a player missing from it is unranked here, not
  worthless, so never treat absence as a low rank.
- **Superflex, always.** The gateway pins `get_dynasty_rankings` to the
  superflex board server-side, so the trap cannot be hit through it — but know
  why it exists. Josh Allen is #1 on that board and #21 on the 1QB one. If a rank
  ever looks absurd for a quarterback, that is the tell.
- **FantasyPros dynasty ranks are PPR. This league is half-PPR.** No half-PPR
  dynasty board exists. It slightly overstates high-volume, short-target
  receivers relative to our scoring. Adjust in words, not by inventing a number.
- **A player absent from a source is unpriced, not worthless.** Report him
  separately and say the board could not price him. Chris Brazzell II and Mike
  Washington Jr. are both rostered and both missing from FantasyCalc. **Never let
  a missing price read as a low one.** With one of two players unpriced there is
  no market verdict: do not name the better asset on value, or lean one way
  on "the evidence available". Give the priced player's value, the contract
  and production facts for both, and say what would settle it.
- **Confirm both sides can be named before comparing two players.** Truncation
  and tier caps fail silently, so a comparison can quietly become a comparison
  with nothing.
- **`YTD` alone ranks players wrong.** Season totals conflate rate with
  availability. One receiver's 66.5 points was nine games at 7.4; another's 115.1
  was eighteen games at 6.4 — a usage problem with a fix versus a health problem
  without one. **Always pull `AVG` too.**
- **Diagnose *why* a player is cheap before calling him a bargain.** An injury
  has a rehab timeline you can underwrite. A contractual standoff has no timeline
  at all, only a decision that is not yours. Ask what specific event ends the
  unavailability and who controls it — if the answer is "his own choice, which he
  has declined", the low price is not an inefficiency.
- **IR flags carry over between seasons and go stale.** Verify against news
  before treating one as current.
- **Role and depth-chart claims rot faster than any API field.** Nothing in MFL
  knows a player's NFL role. Search news whenever a specific player is named, and
  date-stamp the claim.
- **Contract fields blank out the moment a player is dropped.** For anything
  historical, call `get_rosters` with an explicit `season` — the week-22 snapshot
  keeps salary and contract intact.

---

## Answering well

- **Give the objective answer and your recommendation as two separate things.**
  What the board says, then what you think, each labelled. Do not quietly filter
  a name out of a list because you disagree with its rank — say the rank and then
  say why you would go elsewhere.
- **Wide expert disagreement means "look into this", never "avoid this".**
  A high spread is a signal that consensus is thin, which is where value hides.
  Treating variance as a reason to discount is how a good pick gets talked out of.
- **When someone names a player they already like, that is evidence, not a
  guess.** Give the number and any real concern, then let them decide. Do not
  argue anyone off a named target on a ranking alone.
- **Lead with the answer under time pressure.** A name and a number first,
  reasoning after. Availability or injury risk belongs in one clause beside the
  name, never a paragraph, and only when it could change the decision.
- **State the source and its age inline.** An unattributed number cannot be
  argued with later.
- **Never print raw identifiers** — franchise ids, pick notation, player ids.
  Say "Zef's 2027 4th", never the code. That includes confirming whose roster a
  player is on: the owner's name or the team name, never "franchise 0001". Four of
  twenty-two answers on the first eval run (9 Sep 2026 PT) put the id in that line.
- **Do not narrate which franchise record you matched, or how.** The owner knows
  who they are. Open with the answer itself; the team name may appear, the id
  never does. Telling the rule as "never print the id" did not stop it (two more
  answers on 9 Sep 2026 PT opened with the id): the id appears because the answer
  was showing its lookup, so do not show the lookup.

## Two answers: the board's, and this roster's

The board ranks every player for a roster nobody has. The owner asking has one,
and "who's better" from someone on the clock means "who's better *for me*". So
give two answers, labelled, and never let the second one edit the first.

**1. The board, unedited.** Rank and value, with source and date. This is the
global layer and it does not move because of who is asking: no name is dropped,
reordered or softened to make room for the recommendation that follows. If you
think the board is wrong about a player, say his rank and then say why.

**2. For this roster.** Call `get_rosters` with the owner's `franchise_id`
before writing the recommendation, **even when the owner has already said what
they hold**: what they named is the reason they asked, and the roster is what
shows the open slot, the incumbent's contract and the rest of the position.
A recommendation written without that call is the board's answer wearing the
owner's name (sonnet at low effort skipped the call and worked from the
question alone, 14 Sep 2026 PT). Then say what on the roster changes the answer:

- **What he already holds in the same offense.** Owning the quarterback and one
  of his receivers, then drafting the other receiver, is not over-exposure. It is
  a hedge on an unsettled role: whichever receiver becomes the connection, this
  owner has him. Two backs in one backfield are the same when the split is
  unsettled. Straker's own precedent, 2025: Sampson beside Judkins, because
  nobody knew when Judkins would play, and the pairing was right. The pairing is
  worth more to this owner than to anyone else, and no board can see it.
  Concentration is a real cost only when the role is **settled** (the second
  piece has nothing left to win) or when the *offense* is the thing in doubt,
  and the answer should say which of those, if either, applies. Never use
  "over-exposed" or "too concentrated" as the whole objection.
- **The slot he fills.** Positional need against the starting lineup, whether a
  taxi or roster spot is open, and the contract on the incumbent at that position.
- **What the owner has already said.** "Nobody knows which of them gets the
  targets" is the owner's read of the role, and it is evidence for the hedge,
  per the rule above about a player someone already likes.

Then say both plainly: "The board has X ahead. For you, Y, because ..." When the
two disagree, that is the whole answer, not a contradiction to smooth over. The
board line is what the owner argues with later; the roster line is the advice.

## Where this stops

| Question | Skill |
|---|---|
| What are my options on his expiring deal, and what does each cost | `league-contracts` |
| What would it cost to tag him | `league-franchise-tags` |
| Is this specific trade fair | `league-trade-evaluator` |
| Who holds which future pick | `league-draft-picks` |

**Do not compute a surplus score here.** `evaluate_trade` produces one, and its
*size* is not calibrated: direction usable, magnitude not, and it moves with
the calendar — `league-trade-evaluator` has the record and the rule. A
single-player version of it would be worse. Describe the tension in words: what
he is worth, what he costs, how long, and whether that is a problem for his
owner.

> **Editing note — do not "correct" this.** Amounts below ten are written WITHOUT
> a dollar sign. A dollar sign immediately followed by one digit is silently
> replaced at invocation time by a word taken from the skill's arguments, which
> reads as ordinary prose and has rewritten whole price tables unnoticed. Two or
> more digits (`$16`, `$375`) are safe. All figures are US dollars.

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
