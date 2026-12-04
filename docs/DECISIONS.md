# DECISIONS — NFL Props Research Tool

Append-only. Newest at the bottom.

## 2026-12-04 — Spec v1 approved
- **Goal:** before each NFL kickoff window, email gp4vp 3–5 FanDuel player-prop legs plus one suggested 2–3 leg parlay. The tool never places bets.
- **"Good" means beating the price.** A leg is good when its estimated chance of hitting is higher than the chance FanDuel's odds imply. It is graded per leg, never per parlay. The track record is always shown.
- **Streaks are shown, not trusted.** The ChatGPT research found streaks predict poorly, so picks are ranked by value, not by streak.
- **Markets (v1):**
  - QB: passing yards, rushing yards
  - RB: rushing yards, receiving yards, receptions
  - WR/TE: receiving yards, receptions
  - Standard over/under lines only.
- **Deferred:** milestone lines ("20+ yards") need the paid odds plan. TDs come after that. Moneylines and spreads come later.
- **Timing:** one run per window, about 80 min before kickoff (after inactives are posted), by email. No night-before preview in v1.
- **Money:** free data only (The Odds API free plan, about 360 of 500 credits/month). The $30/month plan is reconsidered only after the 27-game real-price test and the live paper test show an edge. Stakes stay $1–2 for the first season.
- **Process:** drop the ChatGPT-era review gates and hash bureaucracy. Keep the honest-testing rules: only use information available before kickoff, set thresholds before seeing results, and treat missing data as missing, not zero.

## 2026-12-04 — Build plan approved (PLAN.md)
- **Order:** 1 data refresh → 2 calibration backtest → 3 real-price test on the 27 saved games → 4 email and pick logging → 5 live paper run. Fast path: run step 3 on the baseline model (2a) first, then the adjusted model.
- **Building happens only in Claude Code**, never in Claude chat/Work. Chat is for planning, docs and decisions.
- **Still open:** location of the old Codex repo and the 27 saved FanDuel games; Odds API key; where the live run lives (recommended: private GitHub repo plus GitHub Actions); email method (recommended: Gmail SMTP app password); the step 3 "go" rule (recommended: beats average implied chance and both baselines).

## 2026-12-04 — Setup done in chat, not building
- gp4vp creates the GitHub repo and gets the Odds API key. Claude (chat) does the rest of the setup: project folder `~/Documents/nfl-props-tool`, docs, `CLAUDE.md`, `.gitignore`, `.env` placeholder, and organizing old work into `reference/`. Setup is not building; no analysis code was written.
- The API key never goes through chat. gp4vp pastes it into the local `.env` file himself.

## 2026-12-04 — Skills choice
- **Superpowers is the main skill set** (planning, test-first, debugging, verify-before-done). The Karpathy-style guidelines are not installed as a separate plugin; their four principles are copied into CLAUDE.md in our own words, to avoid two overlapping rule sets.
- GitHub repo: https://github.com/gp4vp/Props_Research (local folder already has this as its `origin`; the first push happens from Claude Code).

## 2026-12-04 — Step 1 (data refresh) findings and decisions
- **Odds API: the free plan returns FanDuel player props.** One check on Dec 4 (Lions at Falcons, Dec 6): `player_reception_yds` from FanDuel, 16 outcomes (8 players, two days before kickoff). Cost 1 credit; 499 left. Blocker 2 is resolved: Steps 4–5 stand as planned.
- **Old audit counts reproduced exactly** (76,974 rows, 1,152 games, and every season's count). The old cut was "games played by the Oct 9, 2026 pull date" (only Thursday's Week 5 game), not "Weeks 1–5". The plan text was corrected in code.
- **Table scope:** QB, RB, FB, WR, TE regular-season player-games, 2022 through the last played 2026 game. Lags (last 5 games, by date, crossing seasons) for passing/rushing/receiving yards, receptions, targets, carries, target share and snap %.
- **Eligibility gap, for Step 2 to settle:** 3,979 offensive player-games (2022–26) show the player on the field (median ~14% of snaps) but with no stat row, so their true 0-yard games are absent. Left out of the table for now (counted, not dropped silently). Recommendation for Step 2: add them back as played-with-zero games, since leaving them out makes hit rates on overs look better than they are.
- **Inactives source (Blocker 6):** nflverse weekly rosters mark inactives (`INA`) but carry **no timestamp**, and nflverse injury reports have a `date_modified` timestamp only for 2022–2024 (none for 2025–26). Neither proves the data is out 80 minutes before kickoff. Recommendation: use the ESPN feed for live inactives in Step 4; check its timing then.
- **Weather in the schedule is patchy:** wind is filled for 96/187 outdoor games in 2022, ~97% in 2024–25, and 44/123 in 2026. Step 2b must treat missing wind as missing. Stadium coordinates are not added yet (no sourced list); needed only if a weather API is used.
- **FTN charting** exists for every season 2022–2026.
