# STATUS — NFL Props Research Tool

**Updated:** 2026-12-04

**Where we are:** Steps 1, 2 and 3 are done. **Step 3 verdict: NO-GO (unclear).** On real FanDuel prices for 27 saved games, frozen v1 picked 176 legs and hit 48.3% against an implied 50.0%: edge −1.7 points (95% range −8.7 to +6.0), −$16.33 on $1 flat bets. The simple LinesMate rule did better (+5.3 points). By the pre-registered rule, **we stop and rethink before Step 4.** Step 4 is not started. Full numbers are in DECISIONS.md, "Step 3 result".

**What exists now:**
- `scripts/refresh_data.py` pulls nflverse 2022–2026 and builds `data/processed/player_games.parquet` (every predictor lagged to before kickoff). Data files are rebuilt by re-running; they are not in git.
- `scripts/odds_check.py`: one-call FanDuel props check. 1 of 500 credits used this month (Step 3 used none).
- Step 2: `scripts/backtest_2a.py`, `backtest_2a_redo.py`, `backtest_2b.py`; frozen v1 model in `models/v1.json`.
- Step 3: `props/fanduel.py` (load saved lines, de-vig, exact name match), `props/realprice.py` (estimates, picks, baselines, grading, bootstrap), `scripts/step3_real_price.py` (writes `data/processed/step3_results.json` and `step3_legs.csv`).
- The saved Phase 1D.2 odds files (28 games, checksums verified) are in `reference/old-codex/outputs/phase1d2/`.
- 89 automated tests, including leakage tests proven to catch a deliberate leak.

**Plan in one line:** 1 Data refresh ✅ → 2 Calibration backtest ✅ (v1 frozen, misses ±5 bar in 3 of 4 markets) → 3 Real-price test ✅ **NO-GO** → 4 Email + pick log (on hold) → 5 Live paper run (on hold).

**Decisions made:** see DECISIONS.md. Step 3 was pre-registered (`8bdd502`) and run once (`3b82571`); no tuning.

**Still needed from gp4vp:**
1. **How to rethink after the NO-GO.** Options to discuss: the model as it stands has no edge on real prices; the only lead is that the LinesMate rule did well in receiving (not pre-registered, 27 games, so a lead only). Any new idea needs fresh, unseen games to test it.
2. Later decisions (only if we continue): where the live run lives, email method.

**Next:** Rethink session with gp4vp. Do not start Step 4 until he decides.
