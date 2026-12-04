# SPEC — NFL Props Research Tool (v1)

**Date:** 2026-12-04 · **Status:** Approved by gp4vp on 2026-12-04.

## What it does
About 80 minutes before each NFL kickoff window (TNF, Sunday 1pm / 4pm / night, MNF), it researches every game in that window, finds the FanDuel player-prop legs whose **estimated chance of hitting is clearly higher than the chance FanDuel's price implies**, and emails 3–5 of them plus one suggested 2–3 leg parlay. It logs every pick and scores it after the game, so the track record builds itself. It never places bets.

**For:** a beginner, fun bettor using FanDuel, $1–2 per parlay, 2–6 legs. It replaces copying TikTok picks and LinesMate streak-hunting.

## Markets (v1)
| Position | Props |
|---|---|
| QB | passing yards, rushing yards |
| RB | rushing yards, receiving yards, receptions |
| WR / TE | receiving yards, receptions |

v1 uses **standard over/under lines only** (free data). **Next after v1:** FanDuel milestone lines ("20+ yards"), which need the paid odds plan, then TDs. **Not in scope:** moneylines, spreads, other books, auto-betting, a night-before preview email.

## Inputs
| Input | Source | Used for |
|---|---|---|
| Player game logs 2022→now (yards, receptions, targets, carries, snaps) | nflverse (free) | History, hit rate at any line |
| Role / usage: target share, carry share, snap %, routes | nflverse (free) | The strongest predictor in the ChatGPT research |
| Opponent defense: yards/receptions allowed by position, pass/run rate faced | Derived from nflverse | Matchup adjustment |
| Game environment: game total and spread | Same odds call | Expected script and volume |
| Weather: wind, precipitation, dome | Free weather API plus stadium list | Passing/receiving downgrade |
| Injuries and game-day inactives | Injury reports plus an inactive-list source (to choose) | Remove out players, move a missing teammate's targets/carries to others |
| Scheme/coverage (e.g. Cover 2 vs this QB) | Free FTN charting in nflverse where available | Small, tested adjustment, or left out of v1 |
| FanDuel lines and prices | The Odds API free plan, `bookmakers=fanduel` | Implied chance and value comparison |

**Free-plan budget:** 500 credits/month, at 1 credit per market per game. Each game uses 6 credits: 4 prop markets (passing, rushing and receiving yards, receptions) plus the game total and spread. At about 60 games a month, that's about 360 credits, under the limit with a little room for retries.

## How it decides
1. **Estimate** each player's chance of clearing each FanDuel line. The starting point is the smoothed historical hit rate the ChatGPT work found best calibrated. It is then adjusted for current role, opponent, game total and spread, weather, and teammate injuries.
2. **Compare** to FanDuel's implied chance (from the American odds). Value = estimated chance − implied chance.
3. **Pick** legs with value ≥ 5 points and estimated chance ≥ 40%. Rank by value, max one leg per player. If nothing qualifies, send fewer legs and say so.
4. **Parlay:** combine the top 2–3 legs, preferring different games. Never pair legs that work against each other (e.g. QB under + his WR over).

## Output (email per window)
For each leg:
- player, line and FanDuel odds
- **our chance vs FanDuel's chance**
- a LinesMate-style streak ("12+ rec yds in 9 of last 10")
- a one-line reason, e.g. "slot WR vs defense allowing most slot yards; Pittman out"
- a status flag if news changed late

Then the suggested parlay. Then a running track record: legs picked, hit %, average implied %, and flat-stake profit/loss.

## How we'll know it works
Graded **per leg, never per parlay.**
- **Main test:** across all picked legs, actual hit rate > average FanDuel implied chance. Equivalently, $1 flat on each single leg would show a profit.
- **Calibration:** legs we call 60% hit about 55–65% of the time, checked in bands.
- **Beats the old ways:** our legs beat a "LinesMate rule" (highest last-10 hit rate) and a "favorites rule" (shortest-priced legs) on the same games.
- **Sample:** read results at 100 and 250 legs. Fewer than about 250 legs is an early signal, not proof.

## Test plan
1. **Calibration backtest (free, no prices).** Walk week by week through 2023–2025: estimate each player's chance at realistic lines using only data available before kickoff, then check against what happened. Pass bar: every probability band within ±5 points of reality, and better than the plain hit-rate baseline.
2. **Real-price backtest (free, small).** Use the 27 games (2026 Weeks 6–7) where ChatGPT's work saved real FanDuel lines 60 minutes before kickoff. Those saves cover passing, rushing and receiving yards only, not receptions. Run the tool as if live, then score the picks against actual results. Expect roughly 75–135 legs: a first check of "hit more than the odds implied."
3. **Paper-forward test.** Run live for the rest of the 2026 season and playoffs, emails included. Score every pick automatically. Go/no-go at 100 legs.
4. **Later, only if 2–3 look promising:** buy one month of the $30/month odds plan (20,000 credits) to pull historical FanDuel lines for 2024–2025. That gives 1,000+ priced legs. Historical calls cost 10× normal, so the pull is planned before paying.

Rules for every test: use only information available before kickoff, set thresholds before seeing results, never tune on the games used for scoring, and treat a missing stat as missing, not zero.

## Decisions (from interview)
- Picks run about 80 min before each window (after inactives), one run per window, by email.
- Success = per-leg hit rate vs price, and the track record is always visible.
- **Free data only for v1**: standard lines, no milestone lines. Reconsider the $30/month plan once tests 2–3 show an edge.
- Stakes stay $1–2 for the first season.
- 3–5 legs per window plus one suggested parlay. Fewer legs on a weak slate.
