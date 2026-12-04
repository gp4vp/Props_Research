# Step 2a — Baseline Calibration Backtest Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Walk 2023–2025 week by week, estimate each player's chance of going over a proxy line with the old F3D Jeffreys method, and check whether those chances are honest (calibrated) and better than the plain hit rate.

**Architecture:** Step 1's table gains the "played but no stats" games as zero-stat rows. A new `props/baseline.py` turns each player-game into legs (one per market) with a proxy line and two estimates (Jeffreys, plain hit rate), using only earlier games. `props/calibration.py` scores the legs into a per-market band table plus a pass/fail verdict. `scripts/backtest_2a.py` runs it and writes the report.

**Tech Stack:** Python 3.12 (uv), pandas, pytest. No new dependencies.

**Spec:** docs/SPEC.md (Test plan 1), docs/PLAN.md (Step 2a). Old method: `scripts/mvp1_f3d.py` in the old Codex folder (`~/iCloud Drive (Archive)/Documents/NFL-Prop_research/NFL_Research_Feasibility_Audit_v0.1/`), copied read-only to `reference/old-codex/`.

## Global Constraints
- Only games before kickoff feed a leg. Missing is missing, never zero. A player-game with no stat row **and** no offensive snaps is not added (DNP = void, never a 0-yard "under" win).
- Rules below are written to DECISIONS.md and committed **before** the first backtest run. They are not changed after seeing results. 2023–25 are scored once.
- `reference/` is read-only (adding the found old code there is allowed; existing files are not edited).

## Pre-registered rules (copied to DECISIONS.md in Task 2, before any run)
- **Markets (spec v1):** passing yards (QB); rushing yards (QB, RB); receiving yards (RB, WR, TE); receptions (RB, WR, TE). FB excluded (not a spec position).
- **Line proxy:** median of the player's last 5 played games for that stat (any season), needing at least 3 of them. Line = `floor(median) + 0.5` (always a .5 line, so no pushes). E.g. median 47 or 47.5 → 47.5.
- **Realistic-line floor (assumption, not verified against FanDuel):** skip a leg when the line is below passing 100.5, rushing 5.5, receiving yards 5.5, receptions 1.5. These are small lines a book is unlikely to post.
- **Estimate (old F3D, unchanged):** over the player's prior games **in the same season**: `jeffreys = (hits + 0.5) / (n + 1)`, `plain = hits / n`, where hit = stat > line. Needs n ≥ 3 (PLAN.md review focus #2: under 3 games of history → abstain).
- **Scored seasons:** 2023, 2024, 2025 regular season. 2022 only feeds lines and history.
- **Bands:** 10-point bands of the estimate (0–10%, …, 90–100%). A band with fewer than 100 legs is pooled with its neighbour toward 50% until it has 100.
- **Pass bar (per market, pooled 2023–25):** every band's actual hit rate is within ±5 points of its average estimate, **and** Jeffreys Brier score < plain-hit-rate Brier score on the same legs. Step 2a passes only if all four markets pass. Position and season splits are shown for information only.
- **If it fails:** nothing is tuned on 2023–25. Report and stop; the fix is a decision for gp4vp.

## Review Focus
1. Player listed but did not play (no stat row, no snaps) → never becomes a 0 row. Test in Task 1.
2. Player with 1–2 games of history (week 2–3, new team, rookie) → abstains, not a 0%/100% estimate. Test in Task 3.
3. Week 1 → line may come from last season, but the same-season estimate abstains. Test in Task 3.
4. Stat exactly equal to the line → impossible by construction (.5 lines); asserted in Task 3.
5. A sparse extreme band (e.g. 90–100% with 40 legs) → pooled, never judged on its own. Test in Task 4.

---

### Task 1: Add played-but-no-stats games as zero-stat rows

**Files:** Modify `props/player_games.py`, `scripts/refresh_data.py`, `tests/test_player_games.py`. Create `reference/old-codex/` (copy of `mvp1_f3d.py`, `test_mvp1_f3d.py`, `MVP1_F3D_*.md`, plus a README pointing to the full old folder).

**Interfaces:**
- Produces: `add_played_zero_rows(pg, snap_counts, ids, schedules) -> tuple[pd.DataFrame, dict]`. For REG snap rows with `offense_snaps > 0`, position in QB/RB/FB/WR/TE, a gsis ID link, and no row in `pg` → add a row with all stat columns = 0, `offense_snaps/offense_pct` from snaps, game context from the schedule, `zero_stat_added = True` (False for all existing rows). Report: `zero_rows_added`, `skipped_no_id_link`.
- `refresh_data.py` calls it after `add_snaps` and before `add_lagged_features`.

- [ ] **Step 1: Failing tests**
  - `test_played_without_stats_becomes_zero_row`: snap row with 12 offense snaps, no stat row → 1 row added, `receiving_yards == 0`, `zero_stat_added`.
  - `test_no_snaps_means_no_row`: snap row with `offense_snaps == 0` (or no snap row) → nothing added.
  - `test_unlinked_snap_row_counted_not_added`: pfr ID with no gsis link → `skipped_no_id_link == 1`, nothing added.
  - `test_existing_stat_row_untouched`: player who has a stat row → no duplicate.
- [ ] **Step 2: Run** `uv run pytest tests/test_player_games.py -q` → FAIL (function missing).
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run all tests** → PASS. Re-run `uv run python scripts/refresh_data.py`. Expected: `zero_rows_added` close to the 3,979 found in Step 1 (fewer for FB/2026 rows outside REG is fine; the difference is reported), 0 duplicates.
- [ ] **Step 5: Commit.**

### Task 2: Pre-register the rules (before any backtest code runs on real data)

- [ ] Append the "Pre-registered rules" block above to `docs/DECISIONS.md` under `2026-12-04 — Step 2a pre-registration`. Commit and push. This commit's hash is quoted in the final report as proof the rules came first.

### Task 3: Legs, proxy lines and the Jeffreys / plain estimates

**Files:** Create `props/baseline.py`, `tests/test_baseline.py`.

**Interfaces:**
- Produces: `MARKETS: dict[str, tuple[str, list[str], float]]` = `{"passing_yards": ("passing_yards", ["QB"], 100.5), "rushing_yards": ("rushing_yards", ["QB","RB"], 5.5), "receiving_yards": ("receiving_yards", ["RB","WR","TE"], 5.5), "receptions": ("receptions", ["RB","WR","TE"], 1.5)}`.
- Produces: `proxy_line(prior_values: list[float]) -> float | None` (last ≤5 values, needs ≥3 non-missing; `floor(median) + 0.5`).
- Produces: `build_legs(pg: pd.DataFrame, seasons: list[int]) -> pd.DataFrame` with columns `season, week, game_id, gameday, player_id, position, market, line, n_prior_season, hits_prior_season, jeffreys, plain, actual, hit`. Only rows in `seasons` are legs; prior games come from the whole table and strictly earlier `gameday`.

- [ ] **Step 1: Failing tests**
  - `test_proxy_line_rule`: `[40, 47, 55]` → 47.5; `[40, 47.5, 48, 50, 60]` → 48.5; `[10, 20]` → None; last 5 only (6th-oldest ignored).
  - `test_jeffreys_matches_old_formula`: 4 same-season prior games, 3 over the line → jeffreys 0.7, plain 0.75.
  - `test_abstains_under_3_season_games`: week 3 player with 2 prior same-season games → no leg (even though last season gives a line).
  - `test_future_and_current_games_do_not_change_estimate` (port of old F3D chronology test): set the target game's and all later stats to 9999 → `line, jeffreys, plain` unchanged for the target leg.
  - `test_line_floor_skips_tiny_lines`: receptions median 1 → line 1.5 kept; median 0 → 0.5 skipped.
  - `test_hit_is_strictly_over`: actual 48 vs line 47.5 → hit 1; actual 47 → hit 0; no actual equals a line.
- [ ] **Step 2: Run** `uv run pytest tests/test_baseline.py -q` → FAIL.
- [ ] **Step 3: Implement** (loop per player in date order; plain Python is fine at ~55k rows).
- [ ] **Step 4: Run** → PASS. Mutation check: change `<` (strictly earlier) to `<=` → chronology test fails; restore.
- [ ] **Step 5: Commit.**

### Task 4: Calibration table and pass/fail verdict

**Files:** Create `props/calibration.py`, `tests/test_calibration.py`.

**Interfaces:**
- Produces: `band_table(legs: pd.DataFrame, prob_col: str = "jeffreys", min_n: int = 100) -> pd.DataFrame` with `band, n, mean_estimate, actual_rate, gap_points` (pooled bands named like `"80-100%"`).
- Produces: `brier(legs, prob_col) -> float`.
- Produces: `verdict(legs) -> dict`: per market `{bands_pass: bool, worst_gap_points: float, brier_jeffreys, brier_plain, beats_plain: bool, legs: int, pass: bool}` plus `overall_pass`.

- [ ] **Step 1: Failing tests**
  - `test_sparse_band_pooled_toward_middle`: 40 legs at 0.95 and 200 at 0.85 → one band `"80-100%"` with n 240.
  - `test_gap_in_points`: band mean estimate .60, actual .66 → gap 6.0 → `bands_pass False`.
  - `test_brier_and_beats_plain`: plain hit rates 0/1 on a 50% event lose to jeffreys .5.
  - `test_overall_pass_requires_every_market`.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run all** → PASS. **Step 5: Commit.**

### Task 5: Run once, report, freeze v0 if it passes

**Files:** Create `scripts/backtest_2a.py`. Outputs (git-ignored): `data/processed/legs_2a.parquet`, `data/processed/calibration_2a.json`.

- [ ] **Step 1:** `uv run python scripts/backtest_2a.py` → prints per-market band tables (Jeffreys), Brier Jeffreys vs plain, leg counts, verdict; also season-by-season and position splits (information only).
- [ ] **Step 2:** Spot-check 3 legs by hand from the table (line from last 5 games, hits counted from same-season games).
- [ ] **Step 3:** If `overall_pass`: append "v0 frozen" to DECISIONS.md (rules, commit hash, results). If not: append the result with no freeze and no tuning.
- [ ] **Step 4:** Update STATUS.md (incl. the old Codex folder location for Step 3), full `uv run pytest -q`, one fresh-reviewer pass, commit and push.
