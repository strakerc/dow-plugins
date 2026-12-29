---
name: league-contracts
description: "Invoke before any league tool call for contract and cap questions in the Dynasty of Whiners league (MFL 29557) — which players have a decision due, which contracts expire, what each option (short-term, long-term, extension, tag) costs, dead money on a cut, whether a roster is cap- and roster-legal, and whether a team is above the $300 cap floor — one owner's team or every team in the league. Use for \"which of my contracts expire\", \"what are my options on X\", \"what does it cost to keep him\", \"my contract decisions\", \"what's my roster and which contracts are up\", \"how much dead money if I cut\", \"am I above the cap floor\", or \"is anyone under the cap floor\". The raw roster payload is ids, codes and unpriced options; this skill resolves the names and prices every option. A whole set of choices tried at once (\"what if I keep these and cut him\", cap left for the auction) is league-roster-plan."
---

# League Contracts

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

The costs side of contract decisions: what is legal, what it costs, and what the
roster looks like afterwards. **Deterministic** — it reads the constitution's
price tables and the roster, never a valuation.

**Whether a player is *worth* the price is a different question.** That is player
valuation; say so and hand off rather than guessing. This skill answers "what are
my options and what do they cost", which is most of what an owner actually needs
at the deadline.

**A whole plan at once lives in `league-roster-plan`.** "What if I keep these, tag
him and cut him — what's left for the auction?" is that skill's: it runs the
league tool that checks real roster submissions. This skill prices one player's
options at a time.

**Franchise tag pricing lives in `league-franchise-tags`.** This skill reports the
personal floor (previous salary plus 5) and flags that the real price is the
*greater* of that and the positional floor, which needs last season's top-5
salaries by position. Don't compute the positional floor here.

> **Editing note — do not "correct" this.** Amounts below ten are written WITHOUT
> a dollar sign. A dollar sign immediately followed by one digit is silently
> replaced, at invocation time, with a word taken from the arguments the skill
> was called with — the digit picks which word. It reads as ordinary prose, which
> is why it went unnoticed until 4 Sep 2026, by which point it had rewritten this
> file's entire price ladder into nonsense. Two or more digits (`$25`, `$375`)
> are safe and keep their sign. **All figures are US dollars.** This paragraph is for whoever edits this file, not an instruction for
> answering an owner; the source repository documents the behaviour.

---

## The field that misleads everyone

`get_rosters` returns, per player:

| Field | Meaning |
|---|---|
| `salary` | current annual salary |
| `contractInfo` | `Rookie` · `Short-Term` · `Short-Term (Extension)` · `Long-Term` · `Free Agent` · `Franchise` / `Franchise Tag` |
| `contractYear` | which year **of** the deal he is in |
| `contractStatus` | **the FINAL YEAR of the deal — not its length** |
| `status` | `ROSTER` · `TAXI_SQUAD` · `INJURED_RESERVE` |

**`years remaining = contractStatus − season + 1`.** Reading `contractStatus` as a
duration is the single most likely mistake here. **A contract expires after season S
exactly when `contractStatus` equals S.** Nothing else marks expiry — not
`contractYear`, not the contract type, not the salary.

MFL is inconsistent about `Franchise` vs `Franchise Tag`, and about
`Short-Term (Extension)` vs `Short-Term Ext.` — match on a prefix or substring,
never an exact string. Both extension spellings mean the same contract. Test for
`Ext`: testing for `Extension` misses the abbreviated one and reads an *expiring*
extension as a plain short-term, offering a second extension and withholding the
long-term. The script did exactly that until 9 Sep 2026 PT. A player still
inside his extension gets no options either way — only his cut cost.

**`contractYear` does not reliably increment by one.** A short-term extension was
observed going from year 1 to year 3 across a single offseason. Do arithmetic
from `contractStatus` and `salary`; treat `contractYear` as a label.

**Contract data vanishes on a drop.** The live feed blanks `contractInfo`,
`contractYear`, `contractStatus` and `salary` the moment a player is cut. For any
historical question use `get_rosters` with `season=YYYY`, which returns the
week-22 snapshot with everything intact.

---

## Options, once a contract completes

| Current contract | Legal next steps |
|---|---|
| **Rookie**, **Long-Term**, **Short-Term (Extension)** once **both** years are done, **Free Agent** | Release · Short-term (+5) · Long-term (+10, flat 3 yrs) · Franchise tag |
| **Short-Term**, after its first season | Release · **two-year extension** (+10, then +5 more: a short-term at 22 extends at 32, then 37) · Franchise tag. **A second short-term is not legal.** |
| **Franchise Tag** | Release · the options his **pre-tag contract** would have had, off the **pre-tag salary**: after a plain short-term, the two-year extension only (+10, then +5 more); after anything else, short-term (+5) or long-term (+10, flat 3 yrs). **Never tagged two years running.** |

**The tag's price is never the base.** Constitution 2.0, Franchise Tag rule 4: the
tag freezes the player, and the season after it he is re-signed "based on the
salary before the tag was applied" (a player at 60, tagged at 65, re-signs
short-term at 65). A short-term to a tag is legal, but afterwards he cannot take
another short-term: he goes to the extension (Straker, 28 Nov 2026 PT). Every
tag 2020-2026 matches: a pre-tag short-term at 36 extended at 46; an expired
long-term at 74 re-signed short-term at 79. Read the pre-tag salary and contract
type from `get_rosters` with `season` set to the year before the tag year (the
week-22 snapshot), or from the gSheet Home tab's Franchised Player History cell
for that tag. If neither has it, tell the owner what is missing; never price off
the tag salary. The league gSheet's front page also records the contract a
tagged player had before the tag, so it can be put back afterwards; it is a
cross-check, not a substitute for the roster read.

**During the tag year itself** (rule 5) the tag can be converted to a short-term,
an extension or a long-term, retroactive to the start of that year, with the
salary change hitting the current owner's cap from then on. That conversion
also bars a short-term for a player who was on one before the tag. It is a
mid-season move, not one of the offseason options above.

**After year 1 of a short-term extension, no short-term.** He is still under
the extension's second year, so nothing is due and nothing is offered, short-term
included. The normal options return only once year 2 is done.

Owners still use the old names: short-term was formerly "Option A", long-term
"Option B".

**The extension's first year is previous + 10, never + 5.** A short-term at 22
extends at 32, then 37; writing 27 is the plain short-term price, which is the one
option a short-term cannot take again.

`[2026, effective 2028]` When the original **short-term** was signed 2028+, its
extension has year 2 at +10 rather than +5 — first actually paid in **2030**. An
extension signed in 2028 off a 2027 short-term keeps +5.

`[2026, effective 2028]` **Rookie extension:** after a rookie deal expires, an
optional one year at 1st round +5, 2nd +4, 3rd +3, 4th +2. Available
regardless of NFL years or taxi eligibility, and it does not block a short-term
the following year. Not available before 2028.

**Back-tested and confirmed 4 Sep 2026.** Across the 2025→2026 offseason, all
twelve players re-signed by two franchises landed at exactly these prices, with
the right terms — short-terms one year at previous +5, long-terms three years at
previous +10, expiring in the third. Every player who actually faced a decision
was flagged as facing one. The pricing model is verified against real signings.

## Dead money on a cut

| Contract | Dead money |
|---|---|
| Non-rookie under contract | **100% of the remaining years.** Cannot be traded |
| Free Agent, or Rookie in year 2 | 25%, for the rest of the current year only |
| **Rookie between years 1 and 2** | **Nothing** |
| Player who formally retires | Nothing |

**An expired contract is not a cut, and costs nothing to walk away from.** Never
quote a cut cost against a player whose decision is due — his options are release
at no charge, re-sign, or tag. Cut cost applies only to players still under
contract for a future year.

Dead money stays with the original team **even if that team re-signs the player**.
`[2025]` An unreported in-season cut of a non-rookie contracted player costs 100%
of salary for one **extra** year beyond the contract. Reporting window is 24
hours.

**How it is recorded, which breaks naive reconciliation.** MFL writes an
automatic adjustment of **25%** of salary the instant a player is dropped; an LM
adds the remaining **75%** by hand as a *second* row. Both together make the
100%. So one cut appears as two entries, and a cut the LM has not finished
processing shows a quarter of its real charge. Sum all rows per franchise, and
flag a lone 25% row as "LM entry still outstanding" rather than quoting it.

## Cap and roster legality

- Cap **$375**. Taxi counts **100%**, IR **25%**.
- Floor **$300** after the FA draft until the first game — and for the floor,
  IR counts **100%** and dead money counts too.
- Effective cap is $375 **minus salary adjustments**. **Always pull
  `get_salary_adjustments` and pass it in.** Without it every cap-space figure is
  gross, and for a team carrying dead money it runs $30 or more too generous.
  `get_league`'s `bbidAvailableBalance` already nets them out.
- Free cap space must always be ≥ open roster spots (minimum salary is 1).
- Slots: 18 active, 6 taxi, 4 IR.
- `[2026]` Roster minimums after the FA draft: **2 QB, 3 RB, 4 WR, 2 TE**, with
  taxi and IR counting.

**Deadlines bite.** Roster submission is `[2025]` **$25/day** late, and the
owner-cuts deadline the following day stacks **another $25/day**. Do not cut
early — it influences other owners' decisions.

---

## The cap floor — one team, or the whole league

Owners ask it two ways and both get the same check: **"am I above the
floor?"** (their own team) and **"is anyone under the floor?"** (all twelve).
Answer the one that was asked. Never answer the league-wide question from one
roster, and never answer either one by reciting the rule: the owner wants the
numbers.

**Call `get_league` and `get_rosters` before writing anything** (and
`get_nfl_schedule` when week 1's kickoff is what decides the question). The
answer carries the numbers for the case asked, the owner's team or all
twelve, whether or not the floor is in force, so the calls are made whatever
the date says. The rule alone is not an answer,
and an offer to pull the numbers is not one either: sonnet at low effort
stopped at the offer twice on 14 Sep 2026 PT, the second time with this
instruction sitting two paragraphs down, which is why it is now the first.

**Open the answer with whether the floor applies right now.** It applies `[2026]`
from the end of the FA auction until the first game of the season, and at no
other time.

**Then give the numbers**, framed the way the bullets below say for the case
at hand.

- If the owner says where the season is ("the auction just ended", "it's week
  6"), take that as given.
- Otherwise go by today's date. Once the first game of week 1 has kicked off
  (the earliest `kickoff` in `get_nfl_schedule` for week 1), the floor is out
  of force until next year's auction ends. Before the auction has finished, it
  is not in force yet.
- **Before the first kickoff, when you cannot tell whether the auction has
  finished, check as if the floor is in force**: name every team short and by
  how much, and say the floor binds once the auction is over. Never settle the
  doubt by calling it "not in force yet" — that silences the one stretch of
  the year the check exists for.
- **Outside that window, still give the numbers, but as where teams stand —
  never as a violation or a penalty.** A team below 300 in October has broken
  nothing. "Everyone is compliant" said while the floor is not in force is a
  check that never ran, and a weekly scheduled run must not read as one.

**The floor charge.** Every rostered player's salary in full — active, taxi
**and IR** — plus the team's dead money. At 300 or more the team clears. Two
misreadings both make a legal team look short: charging IR at a quarter (that
is the *cap* rule, not the floor's), and leaving dead money out (it counts
toward the floor).

**For the whole league, start from `get_league`.** Each franchise's
`bbidAvailableBalance` is its cap space net of dead money, with IR charged at
a quarter. So for each team:

```
floor charge = 375 − bbidAvailableBalance + ¾ × (salary of each of its IR players)
```

Only the IR rows from `get_rosters` need adding up. Checked 13 Sep 2026 PT
against the full player-by-player sum for all twelve real franchises: identical.
**375 minus the balance on its own is the IR-at-a-quarter figure**, and it
understates every team carrying an IR player. The ¾ is the add-back of what
the balance left out, not a rate the floor charges: in the answer an IR
player counts **in full**, so say "his 30 in full", never "at a quarter" or
"at three-quarters". A right total under a quarter-charge explanation reads
as the wrong rule with a lucky number (sonnet at low effort, 14 Sep 2026 PT). The script's `floorCharge` and
`floorHeadroom` are the same numbers from the full sum; negative headroom is
short.

**Answering it.**

- **One team:** lead with the verdict and the margin — "You clear the floor at
  318, 18 over." If IR or dead money is what carries the team over, say so in
  one line; that is the part an owner loses track of.
- **The league:** lead with who is short and by how much, or say that nobody
  is and name the closest team and its margin. Then all twelve in one table,
  least room first: owner, floor charge, margin.
- A team short while the floor is in force faces the tanking penalty in
  `league-rules`. Name it; do not restate the penalty ladder.
- "Was anyone under at the first game?" cannot be re-derived afterwards: the
  tools give today's rosters or a season's week-22 snapshot, and neither is the
  roster at that kickoff. Say so rather than presenting either as the answer.

---

## Run it

```
python3 scripts/contract_options.py --roster roster.json --season YYYY \
        [--adjustments adjustments.json] [--prior-roster prior.json] \
        [--franchise 0001] [--names names.json]
```

Feed it the raw `get_rosters` payload and the raw `get_salary_adjustments`
payload. It returns, per franchise: cap space net of dead money, committed
salary, floor charge and headroom, roster counts, every player with a decision
due plus each legal option and its price, everyone under contract with their cut
cost, and the reminders above.

**Run without `--adjustments` and the output says so and sets
`adjustmentsSupplied: false`.** Never quote cap space from such a run.

**A tagged player with a decision due needs his pre-tag contract**: pass
`--prior-roster` (the raw `get_rosters` payload for the season before), or
`--pre-tag ID:SALARY:CONTRACT` from the gSheet cell. Without either his options
come back unpriced with a note saying what is missing; report that, never a
price off the tag salary.

If the script is missing, the tables in this file are the whole specification:
group by franchise, charge taxi at full and IR at a quarter, flag every player
whose `contractStatus` equals the season as facing a decision, price the options
from the tables above (a tagged player off his pre-tag contract and
salary from last season's roster or the gSheet), and subtract salary adjustments before stating cap space.

### Sanity checks worth doing on the output

- A rookie in contract year 1 cuts for nothing.
- A contracted player on IR: cap hit a quarter of salary, cut cost the full
  remaining contract. Those two looking inconsistent is correct. **Test this on a
  Long-Term or Short-Term player** — a Free Agent on IR shows 25% for both,
  because the Free Agent dead-money rule is 25% anyway. That is a bad test case,
  not a bug.
- Someone on a plain `Short-Term` shows the two-year extension, and shows a
  second short-term explicitly marked NOT LEGAL.
- `capSpace` and `capSpaceBeforeAdjustments` differ for any team carrying dead
  money. Equal, for such a team, means adjustments were not passed in.

---

## Answering well

- **Lead with the decision, not the table.** "Three players have decisions due;
  Hockenson is the expensive one at 33 short-term or 38 long-term."
- **Give the release consequence alongside every keep price.** For an expiring
  contract that consequence is "free", and saying so is the point.
- **Flag the trap where it applies**, not as a preamble: the short-term dead end,
  the rookie year-1 free cut, the IR asymmetry.
- **Say a barred option is not legal, in words.** A dash or a blank in a table
  cell does not tell the owner why: a player after his short-term's first season
  gets "a second short-term is not legal", written out (GPT-6.2 Sol at low effort
  left only a dash 2 of 4, 29 Nov 2026 PT).
- **State the deadline** whenever the answer is decision-shaped.
- **Never put internal identifiers in the answer.** MFL rosters are keyed by
  player id; an owner does not know or care that Jaylen Warren is `15742`.
  Resolve every id with `get_players` before writing, and if an id will not
  resolve, say the player could not be identified rather than printing the
  number. Same for franchise ids — use the owner's name. That includes the line that says whose team you are looking at: write the owner's
  name or the team name, never "franchise 0001". Four of twenty-two answers on the first
  eval run (9 Sep 2026 PT) put the id in exactly that opening line.
- **Do not narrate which franchise record you matched, or how.** The owner knows
  who they are. Open with the answer itself; the team name may appear, the id
  never does. Telling the rule as "never print the id" did not stop it (two more
  answers on 9 Sep 2026 PT opened with the id): the id appears because the answer
  was showing its lookup, so do not show the lookup.
- **Never quote cap space without adjustments in hand.**
- Don't explain the format back to the reader; everyone here knows it.
- Where a number blends sources, give one figure, not two with a slash.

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
