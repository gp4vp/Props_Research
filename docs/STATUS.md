# STATUS — NFL Props Research Tool

**Updated:** 2026-12-04 (late night)

**Where we are:** Steps 1, 2a and 2b are done. **v1 is frozen** (DECISIONS.md, Step 2b result): the pulled hit rate (k = 7) plus a role/usage nudge. It beats the plain hit rate in every market but still misses the ±5 calibration bar in 3 of 4 markets (passing 7.5, receptions 6.2, receiving 5.7 points; rushing passes at 2.6). 2023–25 have been seen, so Step 2 is a sanity check; Steps 3 and 5 are the clean tests. Waiting on gp4vp before Step 3.

**What exists now:**
- `scripts/refresh_data.py` pulls nflverse 2022–2026 and builds `data/processed/player_games.parquet` (31,936 QB/RB/FB/WR/TE player-games incl. 3,979 zero-stat games, every predictor lagged to before kickoff), `stadiums.csv` (41 stadiums, roof type) and `refresh_report.json` (the evidence). Data files are rebuilt by re-running; they are not in git.
- `scripts/odds_check.py`: one-call FanDuel props check. 1 of 500 credits used this month.
- `scripts/backtest_2a_redo.py`: the redo (zero-snap games removed, global k). `scripts/backtest_2a.py`: the first Step 2a backtest (writes `data/processed/legs_2a.parquet` and `calibration_2a.json`). 3,979 played-but-no-stats games are now in the table as zero-stat games.
- `scripts/backtest_2b.py` and `props/context.py`, `props/adjust.py`, `props/blocks.py`: Step 2b. Frozen v1 model: `models/v1.json`.
- 65 automated tests, including leakage tests proven to catch a deliberate leak.
- The old F3D code is copied to `reference/old-codex/`.

**Plan in one line:** 1 Data refresh ✅ → 2 Calibration backtest (2a failed twice; 2b done, v1 frozen) (2a baseline, 2b adjustments) → 3 Real-price test on the 27 saved games → 4 Email + pick log → 5 Live paper run.

**Still needed from gp4vp:**
1. **Decide whether to run Step 3 with v1** even though it misses the ±5 bar in 3 markets (see the session report).
2. **Old Codex work: found** at `~/iCloud Drive (Archive)/Documents/NFL-Prop_research/NFL_Research_Feasibility_Audit_v0.1/`. It has `PHASE_1D2_TWO_WEEK_CAPTURE_REPORT.md`, likely the 27 saved FanDuel games (not yet verified). Needed for Step 3.
3. Later decisions (not needed for Step 2): where the live run lives, email method, the Step 3 "go" rule.

**Open items for Step 2:**
- Missing wind is missing; 2022 and 2026 wind coverage is partial.
- Old F3D work already viewed 2024/25, so the 2023–25 backtest is a sanity check, not clean validation.

**Next:** Step 3 (real-price test on the 27 saved games), once gp4vp approves. Not started.
