# Step 5 — Live Paper Run (built small) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use `- [ ]`.

**Goal:** From Sunday Dec 6 (Week 13, 1pm window) through Week 18, capture FanDuel lines ~90 min before each kickoff window, log picks from four pre-declared strategies, email v1 paper picks, grade everything from nflverse, and apply a pre-registered stop rule after Week 18.

**Architecture:** One GitHub Actions workflow wakes every 30 min in game hours. `scripts/live_run.py` finds a window starting in 75–120 min that has no capture yet. It then captures (Odds API), picks (reusing `props/fanduel.py` and `props/realprice.py`), logs, emails and commits `logs/`. A daily job grades the open picks; on Tuesday it also emails the weekly summary.

**Tech Stack:** Python 3.12 (uv), pandas, requests, smtplib (stdlib), GitHub Actions. Free only.

**Spec:** docs/SPEC.md; docs/PLAN.md Steps 4–5 (merged here at gp4vp's request, 2026-12-04); his Step 5 brief (2026-12-04).

## Global Constraints
- Paper only. Never bet; no money spent. Every email subject and body contains `PAPER PICKS - DO NOT BET`.
- Secrets only from env vars (`ODDS_API_KEY`, `GMAIL_USER`, `GMAIL_APP_PASSWORD`, `EMAIL_TO`). The key is never logged; saved files hold response bodies only, never request URLs.
- **Credits** (checked 2026-12-04 from saved headers): the events list costs 0, each per-game props call with 3 markets costs 3, and one bulk totals+spreads call per window costs 2 (to be confirmed on first run from `x-requests-last`). Remaining season ≈ 62 games in Dec → ~230 credits; ~31 in Jan → ~115. Stop rule: before every paid call, if this month's `x-requests-used` + the call's cost would pass 400, skip and log `budget_stop`.
- Only information available before kickoff. Missing is missing. Frozen v1 / v0-candidate; no tuning.
- Markets: passing, rushing and receiving yards (as Step 3).

## Rules to pre-register (Task 1 → DECISIONS.md, pushed before the first live capture)
1. **Windows:** REG games grouped by start date and time (ET) from the nflverse schedule, re-read every run (Week 18 times are TBD and will change). Sunday 16:05 and 16:25 form one "Sun 4pm" window, captured before 16:05. Christmas Friday and Saturday windows count like any other.
2. **Capture:** once per window, when kickoff is 75–120 min away (target 90). A late or missed capture is logged as `missed`, never back-filled.
3. **Candidates:** exactly as Step 3 (de-vig, exact name match against the latest weekly roster ≤ that week, positions, ≥3 earlier 2026 games).
4. **Strategies, per window, one leg per player per window:** v1 picks (value ≥ 5 pts, chance ≥ 40%) → N legs. v0-candidate: its own qualifying legs, top N by value. LinesMate rule: top N. Favorites rule: top N, ties → the Under, then name (fixes Step 3's Over-tilt). All four use the same N. N = 0 → the window logs "nothing qualified".
5. **Email:** v1's top 3–5 legs by value (fewer if fewer qualify, and the email says so), plus one 2–3 leg parlay from those legs. Parlay legs come from different games where possible and never pair opposing legs in the same game. Each leg gets a one-line reason built from the data (e.g. "over in 5 of 7 games this season; FanDuel implies 48%, we estimate 59%").
6. **Grading:** per leg, never per parlay; as Step 3 (push excluded from hit rate, stake back; void if not played; 0 snaps excluded). Measures per strategy, pooled and per market: legs, hit rate, average implied, edge, 95% bootstrap range by game (2,000 reps, seed 20261204), $1 P/L.
7. **Stop rule (after Week 18 is graded):** GO only if a strategy's **pooled** edge (all logged legs) is ≥ 3 points **and** its bootstrap 95% range lies entirely above 0. Otherwise close the project. Per-market results are reported but cannot trigger GO. Note: with four strategies there are four chances to pass by luck. This will be stated in the final report.

## Review Focus
1. The workflow fires twice for one window → no duplicate captures, picks or emails (idempotent by window id). Test in Task 3.
2. Credit header missing → treated as a stop, not as zero (reuse `BudgetStop`). Test in Task 2.
3. An Odds API event's team names don't map to an nflverse game → logged as unmatched, not guessed. Test in Task 2.
4. Weekly roster for this week not yet published → fall back to the latest earlier week. Test in Task 3.
5. Week 18 times change after a run → the window is recomputed each run; a capture is keyed by game ids, not by time. Test in Task 2.

---

### Task 1: Pre-register and push
- [ ] Append the rules above to DECISIONS.md (`2026-12-04 — Step 5 pre-registration`). Commit, push.

### Task 2: Windows and odds capture — `props/live_odds.py`, `tests/test_live_odds.py`
**Interfaces:** `windows(schedule) -> pd.DataFrame` (window_id, kickoff_utc, game_ids); `due_window(windows, now, captured_ids) -> row | None`; `capture(window, api_key, get, credits_log) -> dict` (saves `logs/odds/<window_id>/<game_id>.json` and `totals_spreads.json`, appends `logs/credits.jsonl`: time, call, cost, used, remaining); `BudgetStop`.
- [ ] Failing tests: `test_sunday_4pm_merged`, `test_due_only_75_to_120_min`, `test_already_captured_not_due`, `test_event_maps_to_game_by_teams_and_date`, `test_unmapped_event_logged`, `test_budget_stop_before_passing_400`, `test_missing_credit_header_stops`, `test_saved_file_has_no_key` → FAIL → implement → PASS → commit.

### Task 3: Picks log — `props/live_picks.py`, `tests/test_live_picks.py`
**Interfaces:** `build_picks(window, responses, pg, rosters, schedule, model) -> pd.DataFrame` (strategy, window_id, game_id, player_id, name, market, line, side, price, our_chance, implied, edge, emailed); `email_legs(v1_picks) -> (legs, parlay)`; `append_log(picks, path)` (idempotent on window_id+strategy+player_id+market).
- [ ] Failing tests: `test_four_strategies_same_n`, `test_one_leg_per_player_per_window`, `test_favorites_tie_goes_under`, `test_roster_falls_back_to_earlier_week`, `test_append_is_idempotent`, `test_parlay_different_games_no_opposing_legs`, `test_fewer_than_3_legs_flagged` → FAIL → implement → PASS → commit.

### Task 4: Grading and running table — `props/live_grade.py`, `tests/test_live_grade.py`
**Interfaces:** `grade_open(log, pg) -> log` (grades only rows whose game has stats; leaves the rest open); `running_table(log) -> dict` (reuses `realprice.summarise`), written to `logs/summary.json` and `logs/summary.md`.
- [ ] Failing tests: `test_ungraded_until_stats_exist`, `test_regrade_is_stable`, `test_table_per_strategy_and_market` → FAIL → implement → PASS → commit.

### Task 5: Email — `props/mailer.py`, `tests/test_mailer.py`
**Interfaces:** `window_email(window, legs, parlay, track) -> EmailMessage`; `weekly_email(table) -> EmailMessage`; `send(msg, env, smtp_factory)` (Gmail SMTP SSL 465; `DRY_RUN=1` writes `.eml` instead).
- [ ] Failing tests: `test_subject_and_body_say_paper_picks`, `test_reason_line_per_leg`, `test_no_password_in_message`, `test_send_uses_env_creds` (fake SMTP) → FAIL → implement → PASS → commit.

### Task 6: Runner and schedule — `scripts/live_run.py`, `scripts/live_grade.py`, `.github/workflows/live.yml`
- [ ] The runner refreshes nflverse (`load_raw`, 2025–2026 only), then: due window → capture → picks → log → email → write `logs/runs.jsonl` (time, window, status). It is safe to re-run.
- [ ] Workflow: cron `7,37 15-23,0-2 * * *` (UTC) → live_run; `17 11 * * *` → live_grade (and the weekly email on Tuesday); `workflow_dispatch` with a `test_email` option; `permissions: contents: write`; commits `logs/` only. Secrets come only via `env:`.
- [ ] **Dry run, 0 credits:** replay one saved Phase 1D.2 game through the whole pipeline with `DRY_RUN=1`. Check the `.eml`, the log rows and the idempotency (run twice).
- [ ] **Live check, 0 credits:** a free events call maps every Week 13 Sunday/Monday game.
- [ ] STATUS.md, DECISIONS.md, commit, push. One reviewer (opus). Hand gp4vp the checklist.
- [ ] After secrets are set: run the `test_email` dispatch once and confirm the email arrived.
