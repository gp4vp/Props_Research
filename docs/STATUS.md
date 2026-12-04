# STATUS — NFL Props Research Tool

**Updated:** 2026-12-04 (evening)

**Where we are:** Spec v1 and PLAN.md approved. All building happens in Claude Code only. The project folder `~/Documents/nfl-props-tool` is set up with docs, `CLAUDE.md`, `.gitignore` and a `.env` placeholder. No analysis code written yet.

**Plan in one line:** 1 Data refresh → 2 Calibration backtest (2a baseline, 2b adjustments) → 3 Real-price test on the 27 saved games → 4 Email + pick log → 5 Live paper run. Fast path to the first real answer: about 1.5 working days. Cost $0.

**Still needed from gp4vp:**
1. Create the empty private GitHub repo and share its URL (Claude Code connects the folder to it).
2. Get the free Odds API key and paste it into `.env` (open the file in TextEdit, paste after `ODDS_API_KEY=`).
3. Install the superpowers plugin inside Claude Code (two commands in README.md).
4. **Find the old Codex work**: the MVP1_F3D code and the 27 saved FanDuel games (Weeks 6–7). Not on this Mac in Documents, Downloads or Desktop; the Codex folders there are empty. Needed for Step 3, not for Step 1.
5. Later decisions (not needed for Step 1): where the live run lives, email method, the step 3 "go" rule.

**Open items carried over:**
- Game-day inactives source: choose after checking timing in step 1.
- FTN charting coverage: checked in step 1, tested last in 2b.
- About 5 regular-season weeks left, so the 100-leg go/no-go read lands around the playoffs.
- Old F3D work already viewed 2024/25, so the 2023–25 backtest is a sanity check, not clean validation. Steps 3 and 5 are the clean tests.

**Next:** open Claude Code in `~/Documents/nfl-props-tool`, paste the prompt from `FIRST_PROMPT.md`. When Step 1 finishes, copy STATUS and DECISIONS back into the claude.ai project.
