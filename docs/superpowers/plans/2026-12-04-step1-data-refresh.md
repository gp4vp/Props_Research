# Step 1 — Data Refresh Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One clean player-game table (2022 → latest completed 2026 game) where every predictor is lagged to before kickoff, plus a stadium/roof table and a one-call answer on whether the free Odds API returns FanDuel player props.

**Architecture:** A small `props/` Python package. `sources.py` pulls nflverse via nflreadpy into a local parquet cache. `player_games.py` ports the old audit's join/dedupe/lag logic and extends it to all v1 positions and stats. `scripts/refresh_data.py` runs everything and writes a JSON report that is the evidence for PLAN.md's checks.

**Tech Stack:** Python 3.12 via `uv` (system Python 3.9 is too old for nflreadpy), pandas, nflreadpy, pyarrow, requests, python-dotenv, pytest.

**Spec:** docs/SPEC.md, docs/PLAN.md (Step 1). Old code: `reference/NFL_Research_Feasibility_Audit_v0.1.zip` (`scripts/audit_player_games.py`, `tests/test_audit.py`), read-only.

## Global Constraints
- Only information available before kickoff. Missing data is missing, never zero.
- Odds API: stop at 450 of 500 credits a month. Never print or commit the key; it lives in `.env`.
- Free data only. `reference/` is read-only. `data/raw/` and `data/processed/` are git-ignored (reproducible).
- Seasons 2022–2026, regular season only (`season_type == 'REG'`).

## Review Focus
1. Player with a stat row of NaN (or no snap row) → lag stays NaN, never 0. Test in Task 3.
2. Bye weeks and season boundaries → lags use the player's previous *played* game, ordered by date, not week number. Test in Task 3.
3. Same player twice in one game (source duplicate) → both rows removed and counted. Test in Task 2.
4. Player row whose team/opponent/week matches no scheduled game → counted as unmatched, not silently dropped. Test in Task 2.
5. Snap-count row with no gsis↔pfr ID match → counted, snap_pct left NaN. Test in Task 3.

---

### Task 1: Project setup + Odds API check (run first, ~1 credit)

**Files:**
- Create: `pyproject.toml`, `props/__init__.py`, `props/odds_check.py`, `scripts/odds_check.py`, `tests/test_odds_check.py`
- Modify: `.gitignore` (add `data/processed/`)

**Interfaces:**
- Produces: `load_api_key(env_path: Path = Path('.env')) -> str`; `check_fanduel_props(api_key: str, get=requests.get) -> dict` returning `{events_found:int, event_checked:str, fanduel_present:bool, markets_returned:list[str], outcomes:int, credits_used:int, credits_remaining:int}`. The key never appears in the dict.

- [ ] **Step 1: Write failing tests** (fake `get`, no network)
  - `test_result_never_contains_key`: `KEY not in json.dumps(result)`.
  - `test_refuses_when_credits_used_at_450`: events response header `x-requests-used: 450` → raises `BudgetStop`, odds endpoint never called.
  - `test_reports_fanduel_present`: fake odds payload with bookmaker `fanduel` and market `player_reception_yds` → `fanduel_present is True`, `outcomes == 2`.
- [ ] **Step 2: Run** `uv run pytest tests/test_odds_check.py -v` → FAIL (module missing).
- [ ] **Step 3: Implement.** Call 1: `GET /v4/sports/americanfootball_nfl/events` (free, 0 credits) → read `x-requests-used`, stop if ≥ 450. Call 2: `GET /v4/sports/americanfootball_nfl/events/{first upcoming id}/odds?regions=us&bookmakers=fanduel&markets=player_reception_yds&oddsFormat=american` (1 credit). Script prints the dict only.
- [ ] **Step 4: Run tests** → PASS. Then run the real check once: `uv run python scripts/odds_check.py`. Record result in DECISIONS.md.
- [ ] **Step 5: Commit.**

### Task 2: Load nflverse + game join (port of old loader and its 4 tests)

**Files:**
- Create: `props/sources.py`, `props/player_games.py`, `tests/test_player_games.py`

**Interfaces:**
- Produces: `load_raw(seasons: list[int], cache_dir: Path) -> dict[str, pd.DataFrame]` with keys `player_stats, schedules, snap_counts, injuries, rosters_weekly, ftn_charting, ids` (writes parquet + `manifest.json`: UTC time, nflreadpy version, rows per source; FTN missing for a season → recorded, not an error).
- Produces: `attach_games(player_stats, schedules) -> tuple[pd.DataFrame, dict]`. Keeps REG rows, joins on `season, week, team, opponent_team` to completed games (`home_score` not null), adds `game_id, gameday, is_home, spread_line, total_line, roof, surface, temp, wind`. Report dict keys: `player_rows_reg, unmatched_rows, null_player_id_rows, duplicate_player_game_rows_removed`.
- Produces: `old_cut_counts(player_stats, schedules) -> dict` → `{regular_season_rows, completed_games}` for 2022–2025 plus 2026 weeks 1–5.

- [ ] **Step 1: Write failing tests** (synthetic fixtures copied from old `test_audit.py`)
  - `test_unknown_schedule_counted`: one row with opponent `'NOPE'` → `unmatched_rows == 1`, output has 5 rows.
  - `test_duplicate_removed_and_counted`: duplicate one row → `duplicate_player_game_rows_removed == 2`.
  - `test_future_game_excluded`: a game with null `home_score` contributes 0 rows.
  - `test_old_cut_filters_2026_week_6_plus`: rows in 2026 week 6 not counted.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** (port join/validate logic from old `build_audit`; generalise beyond WR).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit.**

### Task 3: Usage + lagged features + leakage test

**Files:**
- Modify: `props/player_games.py`, `tests/test_player_games.py`

**Interfaces:**
- Produces: `add_snaps(pg, snap_counts, ids) -> tuple[pd.DataFrame, dict]` → adds `offense_snaps, offense_pct` via `ids` gsis_id↔pfr_id; report `snap_rows_unmatched, player_games_without_snaps`.
- Produces: `add_lagged_features(pg, window: int = 5) -> pd.DataFrame`. For each of `passing_yards, rushing_yards, receiving_yards, receptions, targets, carries, target_share, offense_pct`: `prior{window}_{stat}` = mean of the player's previous `window` games (sorted by `gameday, game_id`, crossing seasons), plus `prior_games` count. NaN stays NaN. Same-game outcome columns keep their names and are outcomes only.
- Produces: `assert_no_leakage(build: Callable, pg) -> None` used by the test.

- [ ] **Step 1: Write failing tests**
  - Ported: `test_lagging_prevents_current_yards_leakage` (old values: wk1 NaN, wk2 20, wk3 35, targets 1.5) and `test_opponent_prior_allowance_is_lagged` → becomes `test_first_game_has_no_history`.
  - New `test_week_w_features_ignore_week_w_and_later`: for every game in a 3-player, 2-season fixture, set all outcomes at that game and later to 9999; features for that game are unchanged.
  - New `test_missing_stat_stays_missing`: only prior game has NaN receiving_yards → feature NaN, not 0.
  - New `test_bye_week_lag_uses_previous_played_game`: player plays wk 1 and wk 3 → wk 3 lag = wk 1 value.
  - New `test_unmatched_snap_rows_counted`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit.**

### Task 4: Stadium table + refresh script + live run (the evidence)

**Files:**
- Create: `props/stadiums.py`, `scripts/refresh_data.py`, `tests/test_stadiums.py`

**Interfaces:**
- Produces: `build_stadium_table(schedules) -> pd.DataFrame` with `stadium_id, stadium, roof_latest, roof_values, home_teams, first_season, last_season` (from nflverse only; lat/lon deferred to when a weather API is needed).
- Produces: `data/processed/player_games.parquet`, `data/processed/stadiums.csv`, `data/processed/refresh_report.json` (old-cut counts, latest 2026 week reached, games per 2026 week, duplicates, unmatched counts, coverage of snaps/injuries/inactives/FTN per season).

- [ ] **Step 1: Failing test** `test_roof_change_is_kept`: a stadium listed `outdoors` in 2022 and `dome` in 2024 → `roof_latest == 'dome'`, both in `roof_values`.
- [ ] **Step 2–4:** implement, PASS.
- [ ] **Step 5: Live run** `uv run python scripts/refresh_data.py`. Expected: old cut 76,974 rows / 1,152 games (any difference explained by upstream stat corrections, with the delta shown); 2026 reaches the latest completed week (Week 12 complete; Week 13 only the games already played by run time); 0 duplicate player-games; unmatched counted.
- [ ] **Step 6:** Full `uv run pytest -v`. Update STATUS.md and DECISIONS.md (inactives-source timing finding, FTN coverage, Odds API result). Commit and push.
