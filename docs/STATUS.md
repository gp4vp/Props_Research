# STATUS — NFL Props Research Tool

**Updated:** 2026-12-04 (night)

**Where we are:** Step 1 (data refresh) is done. All of its checks pass (see DECISIONS.md, 2026-12-04 Step 1 entry). Code is on GitHub (gp4vp/Props_Research, private).

**What exists now:**
- `scripts/refresh_data.py` pulls nflverse 2022–2026 and builds `data/processed/player_games.parquet` (27,957 QB/RB/FB/WR/TE player-games, every predictor lagged to before kickoff), `stadiums.csv` (41 stadiums, roof type) and `refresh_report.json` (the evidence). Data files are rebuilt by re-running; they are not in git.
- `scripts/odds_check.py`: one-call FanDuel props check. 1 of 500 credits used this month.
- 18 automated tests, including a leakage test proven to catch a deliberate leak.

**Plan in one line:** 1 Data refresh ✅ → 2 Calibration backtest (2a baseline, 2b adjustments) → 3 Real-price test on the 27 saved games → 4 Email + pick log → 5 Live paper run.

**Still needed from gp4vp:**
1. **Find the old Codex work** (MVP1_F3D code and the 27 saved FanDuel games, Weeks 6–7). Needed for Step 3, not Step 2.
2. Later decisions (not needed for Step 2): where the live run lives, email method, the Step 3 "go" rule.

**Open items for Step 2:**
- Add the 3,979 "played but no stat row" games back as zero-stat games (recommended).
- Missing wind is missing; 2022 and 2026 wind coverage is partial.
- Old F3D work already viewed 2024/25, so the 2023–25 backtest is a sanity check, not clean validation.

**Next:** Step 2a (baseline calibration backtest), in a new session.
