# STATUS — NFL Props Research Tool

**Updated:** 2026-12-04 (late night)

**Where we are:** Step 1 done. **Step 2a failed twice** (DECISIONS.md, both 2026-12-04 Step 2a result entries). The redo (one global pull toward 50%, k = 7 chosen on 2023, scored once on 2024–25) passes rushing yards and beats the plain hit rate everywhere, but receiving (7.5 pts), receptions (6.5) and passing (9.0) miss the ±5 bar. v0 is **not** frozen. Per the approved rule, no third variant. Waiting on gp4vp's decision. 2023–25 have now been seen, so any further 2a work is a sanity check; Steps 3 and 5 are the clean tests.

**What exists now:**
- `scripts/refresh_data.py` pulls nflverse 2022–2026 and builds `data/processed/player_games.parquet` (31,936 QB/RB/FB/WR/TE player-games incl. 3,979 zero-stat games, every predictor lagged to before kickoff), `stadiums.csv` (41 stadiums, roof type) and `refresh_report.json` (the evidence). Data files are rebuilt by re-running; they are not in git.
- `scripts/odds_check.py`: one-call FanDuel props check. 1 of 500 credits used this month.
- `scripts/backtest_2a_redo.py`: the redo (zero-snap games removed, global k). `scripts/backtest_2a.py`: the first Step 2a backtest (writes `data/processed/legs_2a.parquet` and `calibration_2a.json`). 3,979 played-but-no-stats games are now in the table as zero-stat games.
- 48 automated tests, including leakage tests proven to catch a deliberate leak.
- The old F3D code is copied to `reference/old-codex/`.

**Plan in one line:** 1 Data refresh ✅ → 2 Calibration backtest (2a failed twice) (2a baseline, 2b adjustments) → 3 Real-price test on the 27 saved games → 4 Email + pick log → 5 Live paper run.

**Still needed from gp4vp:**
1. **Decide what to do after the second 2a failure** (see the session report's recommendation).
2. **Old Codex work: found** at `~/iCloud Drive (Archive)/Documents/NFL-Prop_research/NFL_Research_Feasibility_Audit_v0.1/`. It has `PHASE_1D2_TWO_WEEK_CAPTURE_REPORT.md`, likely the 27 saved FanDuel games (not yet verified). Needed for Step 3.
3. Later decisions (not needed for Step 2): where the live run lives, email method, the Step 3 "go" rule.

**Open items for Step 2:**
- Missing wind is missing; 2022 and 2026 wind coverage is partial.
- Old F3D work already viewed 2024/25, so the 2023–25 backtest is a sanity check, not clean validation.

**Next:** gp4vp decides after the second 2a failure. Step 3 not started.
