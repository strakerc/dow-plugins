---
description: "Fantasy points under THIS league's scoring (half-PPR, superflex). For a season figure, pull week='AVG' alongside 'YTD': season totals conflate rate with availability, and the two can rank players in opposite orders. For a lineup this is context beside the projection, never the ranking input. For any 'last N games' figure use `recent`: AVG and YTD mix every role a player has had this season (backup snaps, pre-injury, another team), and a single week's blank is no game, not 0 points. `recent` counts weeks, not games: give the games played it found ('3 games played in the last 5 weeks'). Without `recent`, a week that returns 0 for every player was not read; it is not a scoreless week (`recent` never has that problem). Raw payload for the dow-league skills, not an answer for an owner. Invoke the `league-lineup` or `league-trade-history` skill BEFORE calling this. Synthetic: Ada's roster; the same per-game figure answers any `week`, so read YTD here as a per-game figure too. Game counts and per-week rows come from `recent`."
---
{
 "version": "1.0",
 "encoding": "utf-8",
 "playerScores": {
  "week": "{{input.week}}",
  "playerScore": [
   {
    "id": "10001",
    "score": "19.20",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10002",
    "score": "10.10",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10003",
    "score": "14.60",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10004",
    "score": "3.00",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10005",
    "score": "",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10007",
    "score": "12.00",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10008",
    "score": "12.30",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10009",
    "score": "9.90",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10010",
    "score": "11.00",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10011",
    "score": "6.80",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10012",
    "score": "5.00",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10013",
    "score": "8.10",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "10014",
    "score": "0.00",
    "isAvailable": "0",
    "week": "{{input.week}}"
   },
   {
    "id": "20005",
    "score": "7.40",
    "isAvailable": "0",
    "week": "{{input.week}}"
   }
  ]
 }
}
