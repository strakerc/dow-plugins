---
description: "Per-week scores for the last `recent` completed weeks. Synthetic: week 3 is in progress, so weeks 1 and 2 are complete. Each average matches this case's own week figure; Orr (IR) has not played this season, Ferro played both for 0."
---
{
 "playerScores": {
  "season": "2026",
  "recent": "{{input.recent}}",
  "through_week": 2,
  "weeks": [
   1,
   2
  ],
  "note": "Each player's last `recent` COMPLETED weeks (the week in progress is never in them). `points` null means no game: `bye` when his current NFL team had none that week, `did not play` otherwise (inactive, injured, not yet on that team), `no score` when his team could not be read or is not an NFL team this season (a free agent), `not read` when MFL refused that week (see `unreadWeeks`; never count it either way), `not final` when his team's game that week is not final: postponed, or never finished; not a missed game. A played week of 0 is a game with no points, not an absence. `avg_played` divides by `games_played` only. Whether a played week was a start or a relief cameo is not in this data: read the weekly line, and say how many games an average rests on. A bye is read off his CURRENT team, so for a player who changed teams in the window a `bye` or a `did not play` may be wrong either way.",
  "player": [
   {
    "id": "10001",
    "name": "Vance, Tobias",
    "position": "QB",
    "team": "SEA",
    "weeks": [
     {
      "week": 1,
      "points": 20.2,
      "status": "played"
     },
     {
      "week": 2,
      "points": 18.2,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 19.2,
    "last_played_week": 2
   },
   {
    "id": "10002",
    "name": "Hale, Marcus",
    "position": "RB",
    "team": "PIT",
    "weeks": [
     {
      "week": 1,
      "points": 11.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 9.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 10.1,
    "last_played_week": 2
   },
   {
    "id": "10003",
    "name": "Brandt, Elliot",
    "position": "WR",
    "team": "DEN",
    "weeks": [
     {
      "week": 1,
      "points": 15.6,
      "status": "played"
     },
     {
      "week": 2,
      "points": 13.6,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 14.6,
    "last_played_week": 2
   },
   {
    "id": "10004",
    "name": "Pike, Rowan",
    "position": "TE",
    "team": "KC",
    "weeks": [
     {
      "week": 1,
      "points": 4.0,
      "status": "played"
     },
     {
      "week": 2,
      "points": 2.0,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 3.0,
    "last_played_week": 2
   },
   {
    "id": "10005",
    "name": "Orr, Silas",
    "position": "RB",
    "team": "BUF",
    "weeks": [
     {
      "week": 1,
      "points": null,
      "status": "did not play"
     },
     {
      "week": 2,
      "points": null,
      "status": "did not play"
     }
    ],
    "games_played": 0,
    "avg_played": null,
    "last_played_week": null
   },
   {
    "id": "10006",
    "name": "Mercer, Kai",
    "position": "WR",
    "team": "DET",
    "weeks": [
     {
      "week": 1,
      "points": 10.7,
      "status": "played"
     },
     {
      "week": 2,
      "points": 8.7,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 9.7,
    "last_played_week": 2
   },
   {
    "id": "10007",
    "name": "Reyes, Jonah",
    "position": "QB",
    "team": "PHI",
    "weeks": [
     {
      "week": 1,
      "points": 13.0,
      "status": "played"
     },
     {
      "week": 2,
      "points": 11.0,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 12.0,
    "last_played_week": 2
   },
   {
    "id": "10008",
    "name": "Bell, Cyrus",
    "position": "RB",
    "team": "SF",
    "weeks": [
     {
      "week": 1,
      "points": 13.3,
      "status": "played"
     },
     {
      "week": 2,
      "points": 11.3,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 12.3,
    "last_played_week": 2
   },
   {
    "id": "10009",
    "name": "Marsh, Felix",
    "position": "WR",
    "team": "MIA",
    "weeks": [
     {
      "week": 1,
      "points": 10.9,
      "status": "played"
     },
     {
      "week": 2,
      "points": 8.9,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 9.9,
    "last_played_week": 2
   },
   {
    "id": "10010",
    "name": "Castillo, Wren",
    "position": "WR",
    "team": "LAR",
    "weeks": [
     {
      "week": 1,
      "points": 12.0,
      "status": "played"
     },
     {
      "week": 2,
      "points": 10.0,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 11.0,
    "last_played_week": 2
   },
   {
    "id": "10011",
    "name": "Lindqvist, Bo",
    "position": "TE",
    "team": "DAL",
    "weeks": [
     {
      "week": 1,
      "points": 7.8,
      "status": "played"
     },
     {
      "week": 2,
      "points": 5.8,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 6.8,
    "last_played_week": 2
   },
   {
    "id": "10012",
    "name": "Okafor, Ansel",
    "position": "RB",
    "team": "GB",
    "weeks": [
     {
      "week": 1,
      "points": 6.0,
      "status": "played"
     },
     {
      "week": 2,
      "points": 4.0,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 5.0,
    "last_played_week": 2
   },
   {
    "id": "10013",
    "name": "Sol, Dmitri",
    "position": "QB",
    "team": "SEA",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "10014",
    "name": "Ferro, Luca",
    "position": "WR",
    "team": "PIT",
    "weeks": [
     {
      "week": 1,
      "points": 0.0,
      "status": "played"
     },
     {
      "week": 2,
      "points": 0.0,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 0.0,
    "last_played_week": 2
   },
   {
    "id": "10015",
    "name": "Voss, Harlan",
    "position": "RB",
    "team": "DEN",
    "weeks": [
     {
      "week": 1,
      "points": null,
      "status": "did not play"
     },
     {
      "week": 2,
      "points": null,
      "status": "did not play"
     }
    ],
    "games_played": 0,
    "avg_played": null,
    "last_played_week": null
   },
   {
    "id": "20001",
    "name": "Lane, Victor",
    "position": "QB",
    "team": "KC",
    "weeks": [
     {
      "week": 1,
      "points": 18.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 16.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 17.1,
    "last_played_week": 2
   },
   {
    "id": "20002",
    "name": "Sato, Nico",
    "position": "RB",
    "team": "BUF",
    "weeks": [
     {
      "week": 1,
      "points": 14.6,
      "status": "played"
     },
     {
      "week": 2,
      "points": 12.6,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 13.6,
    "last_played_week": 2
   },
   {
    "id": "20003",
    "name": "Frost, Owen",
    "position": "WR",
    "team": "DET",
    "weeks": [
     {
      "week": 1,
      "points": 16.3,
      "status": "played"
     },
     {
      "week": 2,
      "points": 14.3,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 15.3,
    "last_played_week": 2
   },
   {
    "id": "20004",
    "name": "Alvarez, Teo",
    "position": "WR",
    "team": "PHI",
    "weeks": [
     {
      "week": 1,
      "points": 8.8,
      "status": "played"
     },
     {
      "week": 2,
      "points": 6.8,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 7.8,
    "last_played_week": 2
   },
   {
    "id": "20005",
    "name": "Dunn, Ravi",
    "position": "TE",
    "team": "SF",
    "weeks": [
     {
      "week": 1,
      "points": 8.4,
      "status": "played"
     },
     {
      "week": 2,
      "points": 6.4,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 7.4,
    "last_played_week": 2
   },
   {
    "id": "20006",
    "name": "Grant, Milo",
    "position": "RB",
    "team": "MIA",
    "weeks": [
     {
      "week": 1,
      "points": 11.0,
      "status": "played"
     },
     {
      "week": 2,
      "points": 9.0,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 10.0,
    "last_played_week": 2
   },
   {
    "id": "20007",
    "name": "Quist, Sam",
    "position": "QB",
    "team": "LAR",
    "weeks": [
     {
      "week": 1,
      "points": 11.3,
      "status": "played"
     },
     {
      "week": 2,
      "points": 9.3,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 10.3,
    "last_played_week": 2
   },
   {
    "id": "20008",
    "name": "Park, Jude",
    "position": "WR",
    "team": "DAL",
    "weeks": [
     {
      "week": 1,
      "points": 6.5,
      "status": "played"
     },
     {
      "week": 2,
      "points": 4.5,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 5.5,
    "last_played_week": 2
   },
   {
    "id": "20009",
    "name": "Reilly, Ash",
    "position": "WR",
    "team": "GB",
    "weeks": [
     {
      "week": 1,
      "points": 5.9,
      "status": "played"
     },
     {
      "week": 2,
      "points": 3.9,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 4.9,
    "last_played_week": 2
   },
   {
    "id": "20010",
    "name": "Diaz, Oren",
    "position": "RB",
    "team": "SEA",
    "weeks": [
     {
      "week": 1,
      "points": 5.0,
      "status": "played"
     },
     {
      "week": 2,
      "points": 3.0,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 4.0,
    "last_played_week": 2
   },
   {
    "id": "20011",
    "name": "Kade, Ira",
    "position": "TE",
    "team": "PIT",
    "weeks": [
     {
      "week": 1,
      "points": 3.6,
      "status": "played"
     },
     {
      "week": 2,
      "points": 1.6,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 2.6,
    "last_played_week": 2
   },
   {
    "id": "30001",
    "name": "Ash, Pax",
    "position": "QB",
    "team": "DEN",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30002",
    "name": "Birch, Rue",
    "position": "RB",
    "team": "KC",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30003",
    "name": "Cedar, Tam",
    "position": "WR",
    "team": "BUF",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30004",
    "name": "Dune, Uli",
    "position": "QB",
    "team": "PHI",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30005",
    "name": "Elm, Vin",
    "position": "RB",
    "team": "SF",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30006",
    "name": "Fen, Wes",
    "position": "WR",
    "team": "MIA",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30007",
    "name": "Gale, Xan",
    "position": "QB",
    "team": "DAL",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30008",
    "name": "Heath, Yul",
    "position": "RB",
    "team": "GB",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30009",
    "name": "Isle, Zed",
    "position": "WR",
    "team": "SEA",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30010",
    "name": "Jet, Ari",
    "position": "QB",
    "team": "DEN",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30011",
    "name": "Kestrel, Bea",
    "position": "RB",
    "team": "KC",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30012",
    "name": "Lark, Cal",
    "position": "WR",
    "team": "BUF",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30013",
    "name": "Moor, Dov",
    "position": "QB",
    "team": "PHI",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30014",
    "name": "Nettle, Eli",
    "position": "RB",
    "team": "SF",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30015",
    "name": "Oak, Fay",
    "position": "WR",
    "team": "MIA",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30016",
    "name": "Pine, Gil",
    "position": "QB",
    "team": "DAL",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30017",
    "name": "Quarry, Hal",
    "position": "RB",
    "team": "GB",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30018",
    "name": "Reed, Ike",
    "position": "WR",
    "team": "SEA",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30019",
    "name": "Sedge, Jem",
    "position": "QB",
    "team": "DEN",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30020",
    "name": "Thorn, Kel",
    "position": "RB",
    "team": "KC",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30021",
    "name": "Umber, Lex",
    "position": "WR",
    "team": "BUF",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30022",
    "name": "Vale, Mo",
    "position": "QB",
    "team": "PHI",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30023",
    "name": "Wold, Ned",
    "position": "RB",
    "team": "SF",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30024",
    "name": "Yarrow, Oz",
    "position": "WR",
    "team": "MIA",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30025",
    "name": "Zinc, Pim",
    "position": "QB",
    "team": "DAL",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30026",
    "name": "Aspen, Quin",
    "position": "RB",
    "team": "GB",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30027",
    "name": "Brook, Rex",
    "position": "WR",
    "team": "SEA",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30028",
    "name": "Cliff, Sky",
    "position": "QB",
    "team": "DEN",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30029",
    "name": "Dell, Tor",
    "position": "RB",
    "team": "KC",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   },
   {
    "id": "30030",
    "name": "Ember, Ulf",
    "position": "WR",
    "team": "BUF",
    "weeks": [
     {
      "week": 1,
      "points": 9.1,
      "status": "played"
     },
     {
      "week": 2,
      "points": 7.1,
      "status": "played"
     }
    ],
    "games_played": 2,
    "avg_played": 8.1,
    "last_played_week": 2
   }
  ],
  "windowNote": "only 2 completed weeks this season; asked for {{input.recent}}"
 }
}
