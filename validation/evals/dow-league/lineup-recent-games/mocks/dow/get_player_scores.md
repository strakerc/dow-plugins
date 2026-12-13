---
description: "Fantasy points under THIS league's scoring (half-PPR, superflex). For a season figure, pull week='AVG' alongside 'YTD': season totals conflate rate with availability, and the two can rank players in opposite orders. For a lineup this is context beside the projection, never the ranking input. For any 'last N games' figure use `recent`: AVG and YTD mix every role a player has had this season (backup snaps, pre-injury, another team), and a single week's blank is no game, not 0 points. `recent` counts weeks, not games: give the games played it found ('3 games played in the last 5 weeks'). Without `recent`, a week that returns 0 for every player was not read; it is not a scoreless week (`recent` never has that problem). Raw payload for the dow-league skills, not an answer for an owner. Invoke the `league-lineup` or `league-trade-history` skill BEFORE calling this. Synthetic: Ada's roster for this case; the same per-game figure answers any `week`, so read YTD here as a per-game figure too. Game counts and per-week rows come from `recent`."
---
{
 "playerScores": {
  "week": "{{input.week}}",
  "playerScore": [
   {
    "id": "10001",
    "score": "18.42",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10002",
    "score": "11.22",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10003",
    "score": "12.92",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10004",
    "score": "8.07",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10005",
    "score": "14.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10006",
    "score": "9.62",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10007",
    "score": "17.20",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10008",
    "score": "10.42",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10009",
    "score": "11.82",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10010",
    "score": "6.68",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10011",
    "score": "7.92",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10012",
    "score": "6.32",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10013",
    "score": "0.80",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10014",
    "score": "0.40",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10015",
    "score": "",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "20001",
    "score": "17.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "20002",
    "score": "13.52",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "20003",
    "score": "15.22",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "20004",
    "score": "7.72",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "20005",
    "score": "6.12",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "20006",
    "score": "9.92",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "20007",
    "score": "10.22",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "20008",
    "score": "5.42",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "20009",
    "score": "4.82",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "20010",
    "score": "3.92",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "20011",
    "score": "2.52",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30001",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30002",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30003",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30004",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30005",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30006",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30007",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30008",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30009",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30010",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30011",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30012",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30013",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30014",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30015",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30016",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30017",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30018",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30019",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30020",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30021",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30022",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30023",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30024",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30025",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30026",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30027",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30028",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30029",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "30030",
    "score": "8.02",
    "isAvailable": "0",
    "week": "{{input.week}}"
   }
  ]
 }
}
