# PLAN — NFL Props Research Tool build

**Date:** 2026-12-04 · **Status:** Approved by gp4vp 2026-12-04. Nothing built yet.
**Implements:** SPEC.md v1 (approved). No spec decisions reopened.

## Bottom line
- **First real answer (step 3) is about 1.5 working days away**, if the 27 saved FanDuel games can be found (see Blockers). Fast path: Step 1 → baseline model only (2a) → Step 3. The adjusted model (2b) gets its own pass afterward.
- **Cost: $0** through step 5.
- **Honest limit:** 27 games is roughly 75–135 legs. At 100 legs the hit rate is only known to about ±5 points, so step 3 can show a big edge or a clear miss, not a small edge. It is a first answer, not proof.

## Blockers and decisions
1. **BLOCKER for step 3: the old code and the 27 saved games have not been found.** The Downloads zip `NFL_Research_Feasibility_Audit_v0.1` and the Oct 10 / Oct 19 handoff docs contain no data, no MVP1_F3D code and no Phase 1D.2 line files. The handoffs say the code and raw data live in a separate Codex repository. Nothing on gp4vp's Mac (Documents, Downloads, Desktop) contains FanDuel lines, and the Codex folders there are empty. The 27 saved games cannot be recreated: historical FanDuel lines cost money.
2. **Odds API key (free):** needed on day 1 for a one-call check that the free plan returns FanDuel player props (1–6 credits). The old notes say this was never confirmed. If it fails, steps 4–5 change, so check first.
3. **Where the live run lives (step 4). Recommendation: a private GitHub repo with scheduled GitHub Actions (free).** It runs with the laptop closed and keeps the pick log in the repo. The alternative is a cron job on the Mac, which only works if the Mac is awake 80 minutes before every window.
4. **How the email is sent (step 4):** recommend Gmail SMTP with an app password (5 minutes, stored as a secret).
5. **What counts as "go" at step 3 (decide before running it).** Recommendation: go if the hit rate beats the average FanDuel implied chance **and** beats both baselines (LinesMate rule, favorites rule). Anything else means stop and rethink before building steps 4–5.
6. **Inactives source (step 4).** Choose between nflverse inactives and the free ESPN feed after checking timing in step 1.

## Global constraints (from SPEC.md)
- Only information available before kickoff. Missing data is missing, never zero.
- Thresholds are set before seeing results and frozen. Never tune on the games used for scoring.
- Pick rule: value ≥ 5 points, estimated chance ≥ 40%, max one leg per player, 3–5 legs plus one 2–3 leg parlay.
- Odds API free plan: 500 credits/month, 6 credits per game. Stop at 450.
- Graded per leg, never per parlay. Stakes $1–2. Tool never places bets.

## Reuse from the old work
| Item | Status | Use |
|---|---|---|
| nflreadpy loaders (`load_player_stats`, `load_schedules`) | Found in the v0.1 audit script | Reuse as is |
| Lagged-feature logic and its 4 leakage/duplicate tests | Found in the v0.1 audit | Port the tests, keep the idea |
| Smoothed hit rate (F3D, "Jeffreys" historical rate) | Described in handoff docs; **code not found** | Re-implement. It is a few lines. Confirm against the old code if found. |
| 27 saved FanDuel games, Weeks 6–7 | **Not found** | Blocker 1 |
| Review gates, hashes, sign-offs | Skipped | Per gp4vp's instruction |

---

## Step 1 — Data refresh (~4 hours)
**Builds:** a loader that pulls nflverse for 2022 through Week 13 of 2026: weekly player stats, schedules (include game total, spread, roof, wind, temp), snap counts, injuries and inactives, FTN charting where it exists. It also builds the stadium/dome table and runs one Odds API check (Blocker 2). Output is one clean player-game table where every predictor is lagged to before kickoff.
**Check it worked:**
- Re-running the old cut (through Oct 9, 2026) reproduces the old audit counts: 76,974 weekly rows and 1,152 completed games.
- 2026 now reaches Week 13. It stops at Week 5 today.
- No duplicate player-games, and unmatched rows are counted, not dropped silently.
- A leakage test proves no week-*w* feature uses week *w* or later.
- The Odds API check returns FanDuel player props, or we learn it doesn't.

## Step 2 — Calibration backtest, 2023–2025 (~1 day, in two parts)
**Builds:**
- **2a baseline:** the smoothed hit-rate estimator, walked forward week by week. No real 2023–25 prices exist, so lines are a **proxy**: each player's own recent median, rounded to a .5 line, set by a rule written down before the run. This tests whether our probabilities are honest, not whether we beat FanDuel.
- **2b adjustments:** role/usage, opponent, game total and spread, weather, teammate injuries, added one block at a time. A block stays only if it improves calibration on an earlier fold and holds on the later one. Scheme/FTN is tested last and dropped if it adds nothing.
**Check it worked:** the spec's pass bar. Every probability band is within ±5 points of reality (bands with fewer than 100 legs get pooled), and it beats the plain hit-rate baseline. The output is a calibration table per market.
**Caveat:** the old F3D work already looked at 2024 and 2025, so these years are a sanity check, not clean validation. Steps 3 and 5 are the clean tests.
**Freeze point:** at the end, v0 (baseline) and v1 (baseline plus kept adjustments) are frozen in DECISIONS.md. Nothing changes after that.

## Step 3 — Real-price test on the 27 saved games (~4 hours, once lines are found)
**Builds:** a loader for the saved lines (passing, rushing, receiving yards; no receptions) and conversion to implied chance (remove the vig when both sides are saved, flag it when only one is). It runs frozen v0 first, which is the fast-path answer, then v1. Both are scored once and reported separately. It applies the pick rule, grades each leg against actual results, and runs the LinesMate-rule and favorites-rule baselines on the same games.
**Check it worked:**
- Output is hit rate vs average implied chance, flat $1 profit/loss, and a bootstrap range, per version.
- Leg count lands near 75–135.
- Lines were captured 60 minutes before kickoff, but the live tool runs at 80. Noted as a small mismatch.
- Spot-check 5 legs by hand against box scores.
**Result:** a one-page answer: clear edge, unclear, or no edge, read against the "go" rule (Blocker 5).

## Step 4 — Email delivery and pick logging (~1 day)
**Builds:** a runner that finds each kickoff window from the schedule and fires at T−80 min. It calls the Odds API (6 credits per game, with a credit-budget stop), applies the frozen model, builds the parlay (2–3 legs, different games when possible, never opposing legs), emails the picks, and appends every pick to a log. A grader then scores each pick once nflverse has the stats (they can lag into the next day). The email carries the SPEC.md fields plus a running track record.
**Check it worked:**
- Dry-run on a saved game sends a real email.
- Tests cover one-leg-per-player, no opposing parlay legs, implied-chance math and the credit cap.
- A graded pick matches the box score.
- Two runs for the same window don't duplicate log entries.
- A window with no qualifying legs sends fewer legs and says so.

## Step 5 — Live paper run, rest of 2026 season and playoffs (build ~0; about 15 min/week from gp4vp)
**Builds:** nothing new. It runs on its schedule. A weekly check confirms the emails fired, the grading ran and credits are within budget.
**Check it worked:** 100% of windows produce an email or a logged "nothing qualified"; every pick gets graded; the track record updates.
**Timing:** about 5 regular-season weeks remain (Weeks 14–18), at roughly 10–15 legs a week. **The 100-leg go/no-go read lands around the playoffs, near the Super Bowl.** The 250-leg read is next season. Credits fit: about 4 December weeks × ~96 = ~385 of 500.

## Schedule if started now
| When | What |
|---|---|
| Fri night–Sat | Step 1; blockers resolved |
| Sat–Mon | Step 2a, step 3 on v0 → **first answer** |
| Mon–Tue | Step 2b, step 3 on v1 |
| Wed Dec 9 | Step 4 done, if the answer is "go". First live window could be TNF Dec 10. |

Calendar depends on how quickly Blocker 1 is resolved.

## Review focus (inputs most likely to bite)
1. Player with no snaps, DNP or inactive: treated as missing, never a zero-yard "under" win.
2. Traded or newly promoted player with under 3 games of history: abstain or heavily shrink, and flag it.
3. Bye weeks and playoff weeks: lags skip byes correctly, and week numbering doesn't break the window finder.
4. Prop line missing or moved at pull time: skip the leg, never use a stale price.
5. Late news after the email (inactive, wind): status flag on the leg; log the pick as sent.

*Task-level steps are written at the start of each step, not now.*
