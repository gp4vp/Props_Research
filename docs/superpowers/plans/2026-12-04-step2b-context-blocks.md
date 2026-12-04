# Step 2b — Context Blocks Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use `- [ ]`.

**Goal:** Start from v0-candidate (pulled hit rate, k = 7), try five context blocks once each in a fixed order, keep those that help on 2024–25, and freeze the result as v1.

**Architecture:** `props/context.py` builds pregame-only features per leg. `props/adjust.py` fits a small per-market logistic adjustment on 2023 that nudges v0-candidate's chance up or down (v0-candidate is the starting point, fixed; only the block's features are fitted). `scripts/backtest_2b.py` walks blocks (a)→(e), applies the keep rule on 2024–25, freezes v1 and reports v1 next to v0-candidate.

**Tech Stack:** Python 3.12 (uv), pandas, numpy, pytest. No new dependencies (the logistic fit is ~15 lines of numpy Newton steps).

**Spec:** docs/SPEC.md, docs/PLAN.md Step 2 (2b); gp4vp's 2b rules (2026-12-04 message), copied to DECISIONS.md in Task 1.

## Global Constraints
- 2023–25 have been seen: Step 2b is a sanity check. Steps 3 and 5 are the clean tests.
- Every feature uses only information available before kickoff. Missing is missing, never zero.
- Each block gets one try. No retries, no variants, no tuning after the run. FTN/scheme skipped.

## Pre-registered design (copied to DECISIONS.md in Task 1, pushed before any run)
- **Legs:** exactly the Step 2a redo legs (zero-snap games removed, 80/100/120% lines, ≥3 same-season games). Starting chance = v0-candidate = (hits + 3.5)/(n + 7).
- **How a block adjusts the chance:** per market, `logit(p) = logit(p_current) + Σ c_j · z_j`. `z_j` = feature standardised with its 2023 mean and SD for that market. Coefficients `c_j` are fitted on 2023 legs only (logistic regression with `logit(p_current)` as a fixed offset, no intercept), so the starting estimate is never refitted. A kept block's features stay in the model; the next block refits on 2023 with all kept features plus its own.
- **Missing feature value → that feature adds nothing for that leg** (z treated as 0 = no nudge). Never a 0 value for the raw feature.
- **Features by block:**
  - **(a) Game total and spread:** `total_line`; `team_spread` = how many points the player's team is favoured by (from the schedule's spread line, sign flipped for the away team). These are the schedule's pregame betting lines.
  - **(b) Role/usage:** the player's average over his last 5 played games of target share, carry share (his carries ÷ his team's carries in that game), and snap %. All strictly before the game.
  - **(c) Opponent defence vs position:** the average of this stat that the opponent allowed to players of this position over the opponent's last 5 games, strictly before the game.
  - **(d) Weather:** `wind` (mph); dome or closed roof = 0 wind (a known zero); outdoor game with no wind recorded = missing. Plus an `indoor` flag. Precipitation is not in the free data.
  - **(e) Teammate injuries:** vacated target share and vacated carry share = the sum, over teammates listed **Out** on that week's injury report, of each one's last-5-games average share (strictly before the game). A teammate with no earlier games vacates 0.
- **Keep rule (gp4vp's rule 2):** keep a block only if, on 2024–25, (1) the overall Brier score across all four markets is lower than without the block, **and** (2) no market's worst band gap gets larger (compared at 0.1-point precision). Otherwise drop it and move to the next block.
- **Pass bar (rule 3):** on 2024–25, every band within ±5 points in each of the four markets (bands under 100 legs merge toward 50%), and a lower Brier than the plain hit rate.
- **Stop after (e).** v1 = v0-candidate + kept blocks, frozen whether or not it passes.

## Review Focus
1. A feature computed from the game itself or a later game (e.g. carry share using this game's carries) → leakage. Perturbation test in Task 2.
2. Away team spread sign → favoured team gets a positive number. Test in Task 2.
3. Outdoor game with no wind → missing, not 0; dome → 0. Test in Task 2.
4. Player listed Out who has no earlier games → vacates 0, no crash. Test in Task 2.
5. Missing feature → no nudge, and a market with no 2023 data for a feature doesn't crash the fit. Test in Task 3.

---

### Task 1: Pre-register (DECISIONS.md) and push
- [ ] Append gp4vp's 5 rules plus the design above under `2026-12-04 — Step 2b pre-registration`. Commit, push. Quote the hash in the report.

### Task 2: Pregame features
**Files:** Create `props/context.py`, `tests/test_context.py`.
**Interfaces:**
- Produces: `add_context(legs, pg, injuries) -> pd.DataFrame` adding columns `total_line, team_spread, prior5_target_share, prior5_carry_share, prior5_offense_pct, opp_allowed_prior5, wind_eff, indoor, vacated_target_share, vacated_carry_share`.
- Produces: `BLOCKS = {"a_game": ["total_line","team_spread"], "b_role": ["prior5_target_share","prior5_carry_share","prior5_offense_pct"], "c_opponent": ["opp_allowed_prior5"], "d_weather": ["wind_eff","indoor"], "e_injuries": ["vacated_target_share","vacated_carry_share"]}` (ordered).
- [ ] Failing tests: `test_team_spread_sign`, `test_carry_share_uses_only_earlier_games` (set the game's and later carries to 9999 → feature unchanged), `test_opponent_allowed_uses_only_earlier_games`, `test_dome_wind_zero_outdoor_missing_stays_missing`, `test_vacated_share_sums_out_teammates`, `test_out_teammate_without_history_vacates_zero` → FAIL → implement → PASS → commit.

### Task 3: Adjustment fit
**Files:** Create `props/adjust.py`, `tests/test_adjust.py`.
**Interfaces:**
- Produces: `fit_block(train, features, base_col) -> dict` (per market: means, SDs, coefficients); `apply_block(legs, model, base_col) -> pd.Series`.
- [ ] Failing tests: `test_no_features_returns_base_unchanged`, `test_recovers_known_effect` (simulated data with a true coefficient of 0.5 → fitted within 0.1), `test_missing_feature_means_no_nudge`, `test_feature_absent_in_market_is_skipped` → FAIL → implement → PASS → commit.

### Task 4: Block walk and keep rule
**Files:** Create `props/blocks.py`, `tests/test_blocks.py`.
**Interfaces:**
- Produces: `keep_block(before: dict, after: dict) -> bool` (verdict dicts from `calibration.verdict`); `walk_blocks(train, test, blocks) -> tuple[list[str], list[dict]]` (kept block names; one log row per block).
- [ ] Failing tests: `test_keep_needs_lower_brier`, `test_keep_rejects_any_worse_market_band` (0.1-point precision), `test_kept_features_carry_into_next_block` → FAIL → implement → PASS → commit.

### Task 5: Run once, freeze v1, report
- [ ] `scripts/backtest_2b.py`: legs as in the redo; features; walk (a)→(e) on 2023 fit / 2024–25 check; print each block's decision, then v1 vs v0-candidate band tables and verdict. Run once.
- [ ] Append "v1 frozen" (kept blocks, coefficients file, results) to DECISIONS.md. Update STATUS. One reviewer. Commit and push.
