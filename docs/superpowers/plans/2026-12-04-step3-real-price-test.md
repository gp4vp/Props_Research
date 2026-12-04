# Step 3 — Real-Price Test Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use `- [ ]`.

**Goal:** Score frozen v1 (primary) and v0-candidate (secondary) once against the real FanDuel lines saved ~60 minutes before 27 games (2026 Weeks 6–7), against two baselines, and give a GO / NO-GO.

**Architecture:** `props/fanduel.py` loads the saved responses (FanDuel only, timely games only), removes the vig and matches player names exactly to the 2026 weekly roster. `props/realprice.py` estimates each player-line with v1/v0-candidate, picks legs, builds the two baselines, grades against nflverse results and bootstraps by game. `scripts/step3_real_price.py` runs it once.

**Tech Stack:** Python 3.12 (uv), pandas, numpy, pytest. No Odds API calls.

**Spec:** docs/SPEC.md (Test plan 2), docs/PLAN.md Step 3; gp4vp's 7 rules (2026-12-04), copied to DECISIONS.md in Task 1. Data: `reference/old-codex/outputs/phase1d2/` (28/28 files match their saved SHA256).

## Global Constraints
- One run, no tuning. A bug found later is fixed test-first and reported openly.
- Only the 27 timely games (receipt before the T−60 cutoff in `pilot_plan.json`); Houston–Jacksonville excluded. FanDuel only. Passing, rushing, receiving yards only.
- Names matched exactly (after normalising case, punctuation and Jr/Sr/II/III); no guessed matches. Unmatched and ambiguous are counted and reported.
- Missing is missing: a matched player with no stat row and no offensive snaps did not play → the leg is void (not graded, counted). 0 offensive snaps → excluded (Step 2a redo rule).

## Pre-registered rules (Task 1 → DECISIONS.md, pushed before any scoring)
gp4vp's rules 1–7 verbatim in substance, plus these implementation details:
- **Timely:** a game counts only if its saved response's receipt time is before that game's `decision_cutoff_utc`; computed from the manifest, not taken from the old report.
- **Name match:** a FanDuel player name matches a player on either team's 2026 weekly roster for that week if the normalised `full_name`, or normalised `football_name + last_name`, is equal. 0 matches = unmatched; 2+ different players = ambiguous. Both are dropped and counted.
- **Eligible player-lines:** spec v1 market/position pairs only (passing: QB; rushing: QB, RB; receiving: RB, WR, TE). Others are counted as out of scope. Estimates need ≥3 earlier games in 2026 (same rule as Step 2), else abstain (counted).
- **Our chance of the over:** v0-candidate = (games in 2026 so far over the line + 3.5) / (games + 7); v1 = v0-candidate plus the frozen role nudge from `models/v1.json`. Chance of the under = 1 − chance of the over.
- **Implied chance:** both sides saved → over and under each divided by their sum (vig removed). One side only → raw implied chance, flagged.
- **Pick rule (rule 3):** for each player-line, take the side whose value (our chance − implied chance) ≥ 5 points with our chance ≥ 40%; if both qualify, the larger value. Max one leg per player across his markets: highest value. Ties → player name order.
- **Baselines (rule 4), same eligible player-lines, same N as the version they are compared with, one leg per player:**
  - *LinesMate rule:* for each side, the player's hit rate over his last 10 played games before kickoff (any season; over = stat > line, under = stat < line). Take the N highest. Ties → shorter price, then name.
  - *Favorites rule:* the N sides with the shortest FanDuel price (highest raw implied chance). Ties → name.
- **Grading:** over hits if stat > line, under if stat < line; equal = push (out of the hit rate; stake returned in P/L). P/L: flat $1 at the saved American odds.
- **Measures (rule 5):** per version and per baseline, pooled and per market: legs, pushes, hit rate, average implied chance (vig-free, of the picked side), edge = hit rate − average implied chance, P/L and ROI. Bootstrap: resample the 27 games with replacement, 2,000 times, fixed seed 20261204; 95% range for edge and P/L. Fewer than 40 legs → "too thin to read".
- **GO rule (rule 6):** v1's pooled edge > 0 **and** > both baselines' pooled edge (baselines at v1's N) → GO; otherwise NO-GO. If v1's edge bootstrap range includes 0, also say "unclear". No market subset chosen after seeing results.

## Review Focus
1. Name collision (two "Mike Williams") → ambiguous, dropped and counted. Test in Task 2.
2. Whole-number line with the stat exactly on it → push, excluded from hit rate, $0 in P/L. Test in Task 3.
3. Player inactive (no stat row, no snaps) → void, not a loss for the over. Test in Task 3.
4. Same player in two markets → only his highest-value leg. Test in Task 3.
5. Late game (Houston–Jacksonville) → never loaded. Test in Task 2.

---

### Task 1: Pre-register and push
- [ ] Append the rules above to DECISIONS.md (`2026-12-04 — Step 3 pre-registration`). Commit, push, quote the hash.

### Task 2: Load FanDuel lines and match names
**Files:** Create `props/fanduel.py`, `tests/test_fanduel.py`.
**Interfaces:** `timely_games(plan, manifest) -> dict[game_id, raw_path]`; `fanduel_lines(responses) -> pd.DataFrame` (`game_id, market, name, line, over_price, under_price, one_sided`); `devig(over_price, under_price) -> tuple[float, float]`; `match_names(lines, rosters_week) -> tuple[pd.DataFrame, dict]` (adds `player_id, team`; report `matched, unmatched, ambiguous` with the names).
- [ ] Failing tests: `test_late_game_excluded`, `test_devig_both_sides` (−110/−110 → .5/.5), `test_one_sided_uses_raw_and_flags`, `test_fanduel_only`, `test_exact_name_match_with_suffix`, `test_ambiguous_name_dropped_and_counted`, `test_unmatched_counted` → FAIL → implement → PASS → commit.

### Task 3: Estimates, picks, baselines, grading, bootstrap
**Files:** Create `props/realprice.py`, `tests/test_realprice.py`.
**Interfaces:** `estimate(lines, pg, model, k=7) -> pd.DataFrame` (adds `p_over_v0, p_over_v1, n_prior`); `pick_legs(cands, prob_col) -> pd.DataFrame`; `linesmate(cands, pg, n)`, `favorites(cands, n)`; `grade(legs, pg) -> pd.DataFrame` (`result` in win/loss/push/void, `pnl`); `summarise(graded, seed=20261204) -> dict`; `american_to_profit(price) -> float`.
- [ ] Failing tests: `test_estimate_uses_only_earlier_2026_games`, `test_pick_needs_5_points_and_40pct`, `test_one_leg_per_player`, `test_push_excluded_from_hit_rate_and_zero_pnl`, `test_void_when_did_not_play`, `test_linesmate_last10_any_season`, `test_favorites_shortest_price`, `test_baselines_same_n`, `test_profit_from_american_odds` (+150 → 1.5, −120 → 0.8333), `test_bootstrap_resamples_games` → FAIL → implement → PASS → commit.

### Task 4: Run once and report
- [ ] `scripts/step3_real_price.py`: load, match, estimate, pick (v1 and v0-candidate), baselines at each version's N, grade, summarise; print verdict first, then tables; write `data/processed/step3_results.json` and the graded legs.
- [ ] Spot-check 5 legs against public box scores in the browser (player, stat, line, result).
- [ ] DECISIONS.md result + verdict; STATUS.md; one reviewer; commit, push. Do not start Step 4.
