---
description: Try a whole set of offseason contract decisions for a team and see the result, checked by the same code ClaudeBot's roster submission uses. Give each player's choice by MFL player id: short, long, extension, tag, rookie_ext or release for a contract that is ending; keep or cut for one that continues. Players left out are undecided (counted as let go, and listed). Returns `franchise` (the team planned for), `problems` (each illegal choice and why, by name), `players` (every player with his choice, what he costs each season for the next three, his cut cost, and for an ending contract every option with its price or the reason it is not allowed), `impact` (salary committed, rookie picks at their slot's salary, dead money, cap left for the FA auction, roster spots against 18 active plus 6 taxi, position counts and warnings, for the next three seasons), `tagFloors` (provisional) and `dataNotes` (anything estimated or not checked: say these to the owner). Never stored, never submitted, never written to MFL. Prices are ClaudeBot's own; an owner's figure goes in `claimedSalary` only to be compared. Raw payload for the dow-league skills, not an answer for an owner (player ids). Invoke the `league-roster-plan` skill BEFORE calling this. Synthetic.
---
{
 "ok": false,
 "season": 2026,
 "planFor": 2027,
 "franchise": "0001",
 "problems": [
  {
   "id": "10002",
   "name": "Marcus Hale",
   "problem": "A short-term cannot take a second short-term. After its one season the choices are the extension, the tag, or letting him go."
  }
 ],
 "mismatches": [],
 "undecided": [],
 "impact": {
  "seasons": [
   2027,
   2028,
   2029
  ],
  "committed": [
   126,
   43,
   28
  ],
  "rookies": [
   17,
   17,
   0
  ],
  "rookiesEstimated": false,
  "deadMoney": [
   30,
   30,
   0
  ],
  "capLeft": [
   202,
   285,
   347
  ],
  "onRoster": 12,
  "spotsLeft": 12,
  "positions": {
   "QB": 2,
   "WR": 3,
   "TE": 2
  },
  "warnings": [
   "0 RB kept; 3 needed after the FA draft",
   "3 WR kept; 4 needed after the FA draft",
   "1 player with no legal decision yet counted as let go"
  ],
  "incomplete": [],
  "assumedLetGo": [
   {
    "id": "10002",
    "name": "Marcus Hale"
   }
  ]
 },
 "players": [
  {
   "id": "10001",
   "name": "Tobias Vance",
   "position": "QB",
   "status": "ROSTER",
   "contract": {
    "type": "Long-Term",
    "salary": 40,
    "through": 2027
   },
   "decisionDue": false,
   "choice": "continuing",
   "yearSalaries": [
    40
   ],
   "cutCost": 40
  },
  {
   "id": "10002",
   "name": "Marcus Hale",
   "position": "RB",
   "status": "ROSTER",
   "contract": {
    "type": "Short-Term",
    "salary": 22,
    "through": 2026
   },
   "decisionDue": true,
   "choice": "undecided",
   "refusedChoice": "short",
   "options": [
    {
     "key": "short",
     "label": "Short-term",
     "legal": false,
     "why": "A short-term cannot take a second short-term. After its one season the choices are the extension, the tag, or letting him go."
    },
    {
     "key": "long",
     "label": "Long-term",
     "legal": false,
     "why": "A plain short-term after its season can only take the extension, the tag, or be let go."
    },
    {
     "key": "extension",
     "label": "Short-term extension",
     "legal": true,
     "why": null,
     "yearSalaries": [
      32,
      37
     ],
     "salary": 32,
     "years": 2,
     "through": 2028
    },
    {
     "key": "tag",
     "label": "Franchise tag",
     "legal": true,
     "why": null,
     "yearSalaries": [
      27
     ],
     "salary": 27,
     "years": 1,
     "through": 2027,
     "priceFrom": "his salary +5",
     "floor": 27
    }
   ],
   "yearSalaries": []
  },
  {
   "id": "10003",
   "name": "Elliot Brandt",
   "position": "WR",
   "status": "ROSTER",
   "contract": {
    "type": "Long-Term",
    "salary": 18,
    "through": 2026
   },
   "decisionDue": true,
   "choice": "long",
   "options": [
    {
     "key": "short",
     "label": "Short-term",
     "legal": true,
     "why": null,
     "yearSalaries": [
      23
     ],
     "salary": 23,
     "years": 1,
     "through": 2027
    },
    {
     "key": "long",
     "label": "Long-term",
     "legal": true,
     "why": null,
     "yearSalaries": [
      28,
      28,
      28
     ],
     "salary": 28,
     "years": 3,
     "through": 2029
    },
    {
     "key": "extension",
     "label": "Short-term extension",
     "legal": false,
     "why": "Only a plain short-term, after its one season, can take the extension."
    },
    {
     "key": "tag",
     "label": "Franchise tag",
     "legal": true,
     "why": null,
     "yearSalaries": [
      24
     ],
     "salary": 24,
     "years": 1,
     "through": 2027,
     "priceFrom": "positional floor",
     "floor": 24
    }
   ],
   "yearSalaries": [
    28,
    28,
    28
   ]
  },
  {
   "id": "10004",
   "name": "Rowan Pike",
   "position": "TE",
   "status": "TAXI_SQUAD",
   "contract": {
    "type": "Rookie",
    "salary": 6,
    "through": 2027
   },
   "decisionDue": false,
   "choice": "continuing",
   "yearSalaries": [
    6
   ],
   "cutCost": 0
  },
  {
   "id": "10005",
   "name": "Silas Orr",
   "position": "RB",
   "status": "INJURED_RESERVE",
   "contract": {
    "type": "Long-Term",
    "salary": 30,
    "through": 2028
   },
   "decisionDue": false,
   "choice": "cut",
   "yearSalaries": [],
   "cutCost": 60
  },
  {
   "id": "10007",
   "name": "Jonah Reyes",
   "position": "QB",
   "status": "ROSTER",
   "contract": {
    "type": "Long-Term",
    "salary": 15,
    "through": 2028
   },
   "decisionDue": false,
   "choice": "continuing",
   "yearSalaries": [
    15,
    15
   ],
   "cutCost": 30
  },
  {
   "id": "10008",
   "name": "Cyrus Bell",
   "position": "RB",
   "status": "ROSTER",
   "contract": {
    "type": "Rookie",
    "salary": 10,
    "through": 2026
   },
   "decisionDue": true,
   "choice": "release",
   "options": [
    {
     "key": "short",
     "label": "Short-term",
     "legal": true,
     "why": null,
     "yearSalaries": [
      15
     ],
     "salary": 15,
     "years": 1,
     "through": 2027
    },
    {
     "key": "long",
     "label": "Long-term",
     "legal": true,
     "why": null,
     "yearSalaries": [
      20,
      20,
      20
     ],
     "salary": 20,
     "years": 3,
     "through": 2029
    },
    {
     "key": "extension",
     "label": "Short-term extension",
     "legal": false,
     "why": "Only a plain short-term, after its one season, can take the extension."
    },
    {
     "key": "tag",
     "label": "Franchise tag",
     "legal": true,
     "why": null,
     "yearSalaries": [
      27
     ],
     "salary": 27,
     "years": 1,
     "through": 2027,
     "priceFrom": "positional floor",
     "floor": 27
    },
    {
     "key": "rookie_ext",
     "label": "Rookie extension",
     "legal": false,
     "why": "The rookie extension starts in 2028."
    }
   ],
   "yearSalaries": []
  },
  {
   "id": "10009",
   "name": "Felix Marsh",
   "position": "WR",
   "status": "ROSTER",
   "contract": {
    "type": "Long-Term",
    "salary": 14,
    "through": 2027
   },
   "decisionDue": false,
   "choice": "continuing",
   "yearSalaries": [
    14
   ],
   "cutCost": 14
  },
  {
   "id": "10010",
   "name": "Wren Castillo",
   "position": "WR",
   "status": "ROSTER",
   "contract": {
    "type": "Rookie",
    "salary": 3,
    "through": 2027
   },
   "decisionDue": false,
   "choice": "continuing",
   "yearSalaries": [
    3
   ],
   "cutCost": 0
  },
  {
   "id": "10011",
   "name": "Bo Lindqvist",
   "position": "TE",
   "status": "ROSTER",
   "contract": {
    "type": "Long-Term",
    "salary": 20,
    "through": 2027
   },
   "decisionDue": false,
   "choice": "continuing",
   "yearSalaries": [
    20
   ],
   "cutCost": 20
  },
  {
   "id": "10012",
   "name": "Ansel Okafor",
   "position": "RB",
   "status": "ROSTER",
   "contract": {
    "type": "Free Agent",
    "salary": 5,
    "through": 2026
   },
   "decisionDue": true,
   "choice": "release",
   "options": [
    {
     "key": "short",
     "label": "Short-term",
     "legal": true,
     "why": null,
     "yearSalaries": [
      10
     ],
     "salary": 10,
     "years": 1,
     "through": 2027
    },
    {
     "key": "long",
     "label": "Long-term",
     "legal": true,
     "why": null,
     "yearSalaries": [
      15,
      15,
      15
     ],
     "salary": 15,
     "years": 3,
     "through": 2029
    },
    {
     "key": "extension",
     "label": "Short-term extension",
     "legal": false,
     "why": "Only a plain short-term, after its one season, can take the extension."
    },
    {
     "key": "tag",
     "label": "Franchise tag",
     "legal": true,
     "why": null,
     "yearSalaries": [
      27
     ],
     "salary": 27,
     "years": 1,
     "through": 2027,
     "priceFrom": "positional floor",
     "floor": 27
    }
   ],
   "yearSalaries": []
  },
  {
   "id": "10013",
   "name": "Dmitri Sol",
   "position": "QB",
   "status": "ROSTER",
   "contract": {
    "type": "Free Agent",
    "salary": 3,
    "through": 2026
   },
   "decisionDue": true,
   "choice": "release",
   "options": [
    {
     "key": "short",
     "label": "Short-term",
     "legal": true,
     "why": null,
     "yearSalaries": [
      8
     ],
     "salary": 8,
     "years": 1,
     "through": 2027
    },
    {
     "key": "long",
     "label": "Long-term",
     "legal": true,
     "why": null,
     "yearSalaries": [
      13,
      13,
      13
     ],
     "salary": 13,
     "years": 3,
     "through": 2029
    },
    {
     "key": "extension",
     "label": "Short-term extension",
     "legal": false,
     "why": "Only a plain short-term, after its one season, can take the extension."
    },
    {
     "key": "tag",
     "label": "Franchise tag",
     "legal": true,
     "why": null,
     "yearSalaries": [
      30
     ],
     "salary": 30,
     "years": 1,
     "through": 2027,
     "priceFrom": "positional floor",
     "floor": 30
    }
   ],
   "yearSalaries": []
  },
  {
   "id": "10014",
   "name": "Luca Ferro",
   "position": "WR",
   "status": "ROSTER",
   "contract": {
    "type": "Free Agent",
    "salary": 4,
    "through": 2026
   },
   "decisionDue": true,
   "choice": "release",
   "options": [
    {
     "key": "short",
     "label": "Short-term",
     "legal": true,
     "why": null,
     "yearSalaries": [
      9
     ],
     "salary": 9,
     "years": 1,
     "through": 2027
    },
    {
     "key": "long",
     "label": "Long-term",
     "legal": true,
     "why": null,
     "yearSalaries": [
      14,
      14,
      14
     ],
     "salary": 14,
     "years": 3,
     "through": 2029
    },
    {
     "key": "extension",
     "label": "Short-term extension",
     "legal": false,
     "why": "Only a plain short-term, after its one season, can take the extension."
    },
    {
     "key": "tag",
     "label": "Franchise tag",
     "legal": true,
     "why": null,
     "yearSalaries": [
      24
     ],
     "salary": 24,
     "years": 1,
     "through": 2027,
     "priceFrom": "positional floor",
     "floor": 24
    }
   ],
   "yearSalaries": []
  },
  {
   "id": "10015",
   "name": "Harlan Voss",
   "position": "RB",
   "status": "ROSTER",
   "contract": {
    "type": "Free Agent",
    "salary": 2,
    "through": 2026
   },
   "decisionDue": true,
   "choice": "release",
   "options": [
    {
     "key": "short",
     "label": "Short-term",
     "legal": true,
     "why": null,
     "yearSalaries": [
      7
     ],
     "salary": 7,
     "years": 1,
     "through": 2027
    },
    {
     "key": "long",
     "label": "Long-term",
     "legal": true,
     "why": null,
     "yearSalaries": [
      12,
      12,
      12
     ],
     "salary": 12,
     "years": 3,
     "through": 2029
    },
    {
     "key": "extension",
     "label": "Short-term extension",
     "legal": false,
     "why": "Only a plain short-term, after its one season, can take the extension."
    },
    {
     "key": "tag",
     "label": "Franchise tag",
     "legal": true,
     "why": null,
     "yearSalaries": [
      27
     ],
     "salary": 27,
     "years": 1,
     "through": 2027,
     "priceFrom": "positional floor",
     "floor": 27
    }
   ],
   "yearSalaries": []
  },
  {
   "id": "20005",
   "name": "Ravi Dunn",
   "position": "TE",
   "status": "ROSTER",
   "contract": {
    "type": "Free Agent",
    "salary": 7,
    "through": 2026
   },
   "decisionDue": true,
   "choice": "release",
   "options": [
    {
     "key": "short",
     "label": "Short-term",
     "legal": true,
     "why": null,
     "yearSalaries": [
      12
     ],
     "salary": 12,
     "years": 1,
     "through": 2027
    },
    {
     "key": "long",
     "label": "Long-term",
     "legal": true,
     "why": null,
     "yearSalaries": [
      17,
      17,
      17
     ],
     "salary": 17,
     "years": 3,
     "through": 2029
    },
    {
     "key": "extension",
     "label": "Short-term extension",
     "legal": false,
     "why": "Only a plain short-term, after its one season, can take the extension."
    },
    {
     "key": "tag",
     "label": "Franchise tag",
     "legal": true,
     "why": null,
     "yearSalaries": [
      14
     ],
     "salary": 14,
     "years": 1,
     "through": 2027,
     "priceFrom": "positional floor",
     "floor": 14
    }
   ],
   "yearSalaries": []
  }
 ],
 "picks": [
  {
   "round": 1,
   "pick": 12,
   "originalPickFor": "0001",
   "projected": true
  },
  {
   "round": 2,
   "pick": 12,
   "originalPickFor": "0001",
   "projected": true
  },
  {
   "round": 3,
   "pick": 12,
   "originalPickFor": "0001",
   "projected": true
  },
  {
   "round": 3,
   "pick": 10,
   "originalPickFor": "0003",
   "projected": true
  },
  {
   "round": 4,
   "pick": 12,
   "originalPickFor": "0001",
   "projected": true
  }
 ],
 "tagFloors": {
  "floors": {
   "QB": 30,
   "RB": 27,
   "WR": 24,
   "TE": 14
  },
  "top5": {
   "QB": [
    40,
    35,
    16,
    16,
    15
   ],
   "RB": [
    30,
    25,
    22,
    16,
    15
   ],
   "WR": [
    30,
    18,
    16,
    15,
    15
   ],
   "TE": [
    20,
    7,
    6,
    3
   ]
  },
  "provisional": true
 },
 "dataNotes": [
  "MFL's 2026 week 1 schedule could not be read, so the season being decided was worked out from the contracts on the rosters",
  "Contracts ending with 2026, for 2027: MFL has not rolled the league over, so the rosters are today's, not 2026's final week",
  "The end of 2025 could not be read, so a cut carried over from 2025 may count in the tag amounts",
  "Franchise tag amounts are worked out from MFL's 2026 contracts and are provisional until an LM checks them against the gSheet's Franchise Tag Values",
  "Fewer than five TE contracts to average for the tag amount",
  "The two-tags-per-owner limit was not checked, nor a tag converted to another contract during the season (no tag two years running): ClaudeBot does not read the gSheet's Franchised Player History yet",
  "2 salary adjustments ClaudeBot cannot read the length of left out of 2027 onward; an LM can say whether they carry",
  "2027 pick slots are projected from the current standings (worst record first; the playoffs reorder picks 7 to 12)"
 ]
}
