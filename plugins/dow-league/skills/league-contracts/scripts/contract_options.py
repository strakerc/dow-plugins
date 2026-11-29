#!/usr/bin/env python3
"""
Dynasty of Whiners — contract options and costs.

    python3 contract_options.py --roster roster.json --season 2027 [--franchise 0001]

For every player on a roster, works out whether a decision is due this offseason,
what the legal options are, and what each one costs. Deterministic: it reads the
constitution's price tables, never a valuation.

INPUT is the raw `get_rosters` payload (or the `franchise` object from it).

WHAT IT DOES NOT DO
  * Say whether a player is WORTH the price. That is a valuation question.
  * Price a franchise tag. The positional floor needs last season's top-5 salaries
    by position -- see the league-franchise-tags skill and franchise-tag-method.md.
    This tool reports the personal floor (previous plus 5) and flags that the real
    price is the GREATER of that and the positional floor.
  * Know a tagged player's PRE-TAG contract on its own. The season after a tag
    he picks up the contract he had before it, priced off that salary: a plain
    short-term goes to the extension only, anything else to short-term or
    long-term. Pass last season's roster with --prior-roster, or the gSheet's
    record with --pre-tag; without either the options come back unpriced.

THE FIELDS, and the one that misleads
  salary          current annual salary
  contractInfo    Rookie | Short-Term | Short-Term (Extension) | Long-Term |
                  Free Agent | Franchise / Franchise Tag  (MFL is inconsistent
                  about the last two spellings)
  contractYear    which year OF the deal the player is in
  contractStatus  *** the FINAL YEAR of the deal, not its length ***
  status          ROSTER | TAXI_SQUAD | INJURED_RESERVE

  years remaining = contractStatus - season + 1
"""
import argparse, json, math, sys
from collections import defaultdict

CAP, FLOOR, MIN_SALARY = 375, 300, 1
ACTIVE_SLOTS, TAXI_SLOTS, IR_SLOTS = 18, 6, 4
ROSTER_MINIMUMS = {"QB": 2, "RB": 3, "WR": 4, "TE": 2}

def norm(ci):
    c = (ci or "").strip().lower()
    # "ext", not "extension": MFL writes both "Short-Term (Extension)" and
    # "Short-Term Ext.", and the second one used to fall through to the plain
    # short-term branch -- whose menu is the dead end with no long-term option.
    # Caught by validation/script_tests.py, 9 Sep 2026 PT.
    if "ext" in c: return "short_ext"
    if c.startswith("short"): return "short"
    if c.startswith("long"): return "long"
    if c.startswith("rookie"): return "rookie"
    if c.startswith("free"): return "fa"
    if c.startswith("franchise"): return "tag"
    return "unknown"

def salary(p):
    # MFL sends whole numbers ("40"), but a salary written with cents ("40.00")
    # is valid JSON for the same field and int() raised on it, killing the
    # whole run. Found 13 Sep 2026 PT on the eval mocks.
    v = float(p.get("salary") or 0)
    return int(v) if v.is_integer() else v

def years_remaining(p, season):
    through = int(p.get("contractStatus") or 0)
    return max(0, through - season + 1) if through else 0

def options_for(p, season, pre_tag=None):
    """Legal options once this contract has completed, with prices.

    pre_tag: (salary, kind) of the contract a tagged player had before the tag.
    """
    kind, sal = norm(p.get("contractInfo")), salary(p)
    opts = [{"option": "Release", "cost": 0,
             "note": "dead money depends on contract type -- see cut_cost"}]

    tag = {"option": "Franchise tag", "cost": sal + 5, "years": 1,
           "note": "PERSONAL FLOOR ONLY. Real price is the GREATER of this and "
                   "ceil(avg of top 5 salaries at the position last season) plus 5. "
                   "Also gated: max twice by the same owner, never two years "
                   "running, one active tag per team."}

    if kind == "short":
        # After year 1 of a short-term the options NARROW: no second short-term.
        opts += [
            {"option": "Short-term extension", "cost": sal + 10, "years": 2,
             "note": f"year 1 ${sal+10}, year 2 ${sal+15} "
                     f"(year 2 becomes +$10 -> ${sal+20} for short-terms signed 2028+, "
                     f"first paid 2030)"},
            tag,
        ]
        opts.append({"option": "Short-term (again)", "cost": None, "years": None,
                     "note": "NOT LEGAL. After a short-term's first season the only "
                             "choices are release, tag, or the two-year extension."})
    elif kind == "tag":
        # The tag freezes the player: the season after the tag year he picks up
        # his PRE-TAG contract, priced off his PRE-TAG salary (Constitution 2.0,
        # Franchise Tag rule 4; Straker, 28 Nov 2026 PT: "short-term to franchise
        # is legal, but then after you can't short-term again, you have to
        # short-term extension"). So a pre-tag short-term goes to the extension
        # only; anything else gets short-term +5 or long-term +10. The gSheet's
        # Franchised Player History agrees for every tag 2020-2026, e.g. a
        # pre-tag short-term at 36 extended at 46, and an expired long-term at 74
        # re-signed short-term at 79. Pricing off the tag salary was the old bug.
        pre_sal, pre_kind = pre_tag if pre_tag else (None, None)
        missing = [w for w, v in (("salary", pre_sal), ("contract type", pre_kind))
                   if v is None]
        if missing:
            why = ("PRE-TAG %s UNKNOWN. The options and prices come from his contract "
                   "BEFORE the tag, never the tag salary. Read it from last season's "
                   "roster (get_rosters season=%d, the week-22 snapshot; pass it with "
                   "--prior-roster) or the gSheet Home tab's Franchised Player "
                   "History cell for this tag (pass it with --pre-tag). Until then, "
                   "say what is missing rather than a price."
                   % (" and ".join(missing).upper(), season - 1))
            opts += [
                {"option": "Short-term extension", "cost": None, "years": 2,
                 "note": "only if he was on a plain short-term before the tag: pre-tag "
                         "salary +10, then +5 more. " + why},
                {"option": "Short-term", "cost": None, "years": 1,
                 "note": "only if he was NOT on a plain short-term before the tag: "
                         "pre-tag salary +5. " + why},
                {"option": "Long-term", "cost": None, "years": 3,
                 "note": "only if he was NOT on a plain short-term before the tag: "
                         "pre-tag salary +10, flat all three years. " + why},
            ]
        elif pre_kind == "short":
            opts += [
                {"option": "Short-term extension", "cost": pre_sal + 10, "years": 2,
                 "note": f"off the pre-tag short-term at ${pre_sal}, not the tag salary "
                         f"${sal}: year 1 ${pre_sal+10}, year 2 ${pre_sal+15}"},
                {"option": "Short-term", "cost": None, "years": None,
                 "note": "NOT LEGAL. He was on a short-term before the tag, so after "
                         "it the only re-sign is the two-year extension."},
                {"option": "Long-term", "cost": None, "years": None,
                 "note": "NOT LEGAL. A short-term before the tag leads only to the "
                         "extension, as it would have without the tag."},
            ]
        else:
            opts += [
                {"option": "Short-term", "cost": pre_sal + 5, "years": 1,
                 "note": f"off the pre-tag salary ${pre_sal}, not the tag salary ${sal}"},
                {"option": "Long-term", "cost": pre_sal + 10, "years": 3,
                 "note": f"off the pre-tag salary ${pre_sal}; flat all three years"},
                {"option": "Short-term extension", "cost": None, "years": None,
                 "note": "NOT LEGAL: the extension follows only a plain short-term, "
                         "and he was not on one before the tag."},
            ]
        opts.append({"option": "Franchise tag (again)", "cost": None, "years": None,
                     "note": "NOT LEGAL two years running."})
    else:
        # rookie / long / fa / short_ext all return to the normal menu
        opts += [
            {"option": "Short-term", "cost": sal + 5, "years": 1},
            {"option": "Long-term", "cost": sal + 10, "years": 3,
             "note": "flat all three years"},
            tag,
        ]
        if kind == "rookie":
            rd = (p.get("drafted") or "")
            rnd = int(rd[0]) if rd[:1].isdigit() else None
            bump = {1: 5, 2: 4, 3: 3, 4: 2}.get(rnd)
            opts.append({
                "option": "Rookie extension", "cost": (sal + bump) if bump else None,
                "years": 1,
                "note": f"[2026, effective 2028] round {rnd or '?'} +${bump or '?'}. "
                        "Not available before 2028. Does not block a short-term after."})
    return opts

def cut_cost(p, season):
    kind, sal = norm(p.get("contractInfo")), salary(p)
    yrs = years_remaining(p, season)
    if kind == "rookie":
        yr = int(p.get("contractYear") or 1)
        if yr == 1:
            return 0, "Rookie cut between years 1 and 2 -- NO penalty."
        return math.ceil(sal * 0.25), "Rookie contract -- 25%, for the rest of this year only."
    if kind == "fa":
        return math.ceil(sal * 0.25), "Free Agent contract -- 25%, rest of this year only."
    return sal * yrs, (f"Non-rookie contract -- 100% of the remaining {yrs} "
                       f"year{'s' if yrs != 1 else ''} as dead money. Cannot be traded.")

def cap_hit(p):
    return salary(p) * (0.25 if p.get("status") == "INJURED_RESERVE" else 1)

def analyse(players, season, names=None, adjustments=0.0, adjustments_supplied=False,
            pre_tags=None):
    names = names or {}
    pre_tags = pre_tags or {}
    nm = lambda p: names.get(p["id"], p["id"])
    committed = sum(cap_hit(p) for p in players)
    floor_charge = sum(salary(p) for p in players)
    expiring, under = [], []
    for p in players:
        row = {"id": p["id"], "name": nm(p), "salary": salary(p),
               "contract": p.get("contractInfo"), "through": p.get("contractStatus"),
               "status": p.get("status"), "capHit": cap_hit(p),
               "yearsRemaining": years_remaining(p, season)}
        cost, why = cut_cost(p, season)
        row["cutCost"], row["cutNote"] = cost, why
        if row["yearsRemaining"] <= 1:
            row["options"] = options_for(p, season, pre_tags.get(p["id"]))
            expiring.append(row)
        else:
            under.append(row)
    return {
        "season": season,
        "capSpace": round(CAP - adjustments - committed, 2),
        "capSpaceBeforeAdjustments": round(CAP - committed, 2),
        "salaryAdjustments": round(adjustments, 2),
        "adjustmentsSupplied": adjustments_supplied,
        "committed": round(committed, 2),
        "floorCharge": round(floor_charge + adjustments, 2),
        "floorHeadroom": round(floor_charge + adjustments - FLOOR, 2),
        "rosterCounts": {
            "active": sum(1 for p in players if p.get("status") == "ROSTER"),
            "taxi": sum(1 for p in players if p.get("status") == "TAXI_SQUAD"),
            "ir": sum(1 for p in players if p.get("status") == "INJURED_RESERVE"),
        },
        "decisionsDue": expiring,
        "underContract": under,
        "reminders": [
            "Cap $375; taxi counts 100%, IR 25%. Floor $300 with IR at 100% and dead money included.",
            "Free cap space must always be >= open roster spots (minimum salary is 1).",
            f"Roster minimums after the FA draft: {ROSTER_MINIMUMS} -- taxi and IR count.",
            ("Cap space above is NET of $%.2f in salary adjustments." % adjustments)
            if adjustments_supplied else
            "*** NO SALARY ADJUSTMENTS SUPPLIED -- capSpace may be TOO HIGH. Dead money "
            "lives in get_salary_adjustments; pass it with --adjustments. Note MFL writes "
            "only the automatic 25%% on a drop and the LM adds the remaining 75%% by hand, "
            "so a partially-processed cut understates the true charge. ***",
            "Roster submission deadline is $25/day late, and the cuts deadline the next day stacks another $25/day.",
        ],
    }

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--roster", required=True, help="get_rosters JSON")
    ap.add_argument("--season", type=int, required=True)
    ap.add_argument("--franchise")
    ap.add_argument("--names", help="optional {id: name} JSON")
    ap.add_argument("--adjustments", help="raw get_salary_adjustments JSON -- dead money. "
                                          "Without it capSpace is gross, not net.")
    ap.add_argument("--prior-roster", help="raw get_rosters JSON for season-1 (week 22): "
                                           "a tagged player's pre-tag salary and contract.")
    ap.add_argument("--pre-tag", action="append", default=[], metavar="ID:SALARY:CONTRACT",
                    help="a tagged player's pre-tag contract from the gSheet, e.g. "
                         "15742:56:Short-Term. Repeatable; wins over --prior-roster.")
    a = ap.parse_args()
    raw = json.load(open(a.roster))
    fr = raw.get("rosters", {}).get("franchise", raw)
    if isinstance(fr, dict): fr = [fr]
    if a.franchise: fr = [f for f in fr if f.get("id") == a.franchise]
    if not fr: sys.exit("no franchise matched")
    names = json.load(open(a.names)) if a.names else {}

    adj, supplied = {}, False
    if a.adjustments:
        supplied = True
        raw_adj = json.load(open(a.adjustments))
        rows = raw_adj.get("salaryAdjustments", {}).get("salaryAdjustment", raw_adj)
        if isinstance(rows, dict): rows = [rows]
        for r in rows:
            adj[r["franchise_id"]] = adj.get(r["franchise_id"], 0.0) + float(r["amount"])

    pre_tags = {}
    if a.prior_roster:
        raw_prior = json.load(open(a.prior_roster))
        pfr = raw_prior.get("rosters", {}).get("franchise", raw_prior)
        if isinstance(pfr, dict): pfr = [pfr]
        for f in pfr:
            pl = f.get("player") or []
            if isinstance(pl, dict): pl = [pl]
            for p in pl:
                kind = norm(p.get("contractInfo"))
                pre_tags[p["id"]] = (salary(p), None if kind == "unknown" else kind)
    for spec in a.pre_tag:
        pid, sal, info = spec.split(":", 2)
        kind = norm(info)
        if kind == "unknown":
            sys.exit(f"--pre-tag {spec}: contract type not recognised")
        pre_tags[pid] = (float(sal) if "." in sal else int(sal), kind)

    out = {f["id"]: analyse(f["player"], a.season, names,
                            adj.get(f["id"], 0.0), supplied, pre_tags) for f in fr}
    print(json.dumps(out, indent=2))
