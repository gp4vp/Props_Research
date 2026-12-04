# Step 2a Redo — Stronger Pull Toward the Middle

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use `- [ ]`.

**Goal:** Re-test the baseline with one global pull strength `k` (chosen on 2023 only), scored once on 2024–25.
**Architecture:** Reuse `props/baseline.py` legs (hits, n per leg). Add `pulled_estimate(hits, n, k)` and `choose_k(...)`; make `verdict` take the probability column. New runner `scripts/backtest_2a_redo.py`.
**Spec:** docs/SPEC.md, docs/PLAN.md Step 2a; rules in docs/DECISIONS.md "Step 2a redo pre-registration" (approved by gp4vp 2026-12-04).

## Global Constraints
- Rules pushed before any run. 2024–25 scored once. If it fails: no third variant; report and stop.
- Missing stays missing: a player-game with a missing snap value is kept (unknown ≠ 0).

## Review Focus
1. 0-offensive-snap game (returner) → no leg and not in history/line. Test in Task 1.
2. Missing snap value → kept. Test in Task 1.
3. `k` chosen without looking at 2024–25 → runner builds 2023 legs separately and freezes `k` before 2024–25 legs are scored. Asserted in Task 3 (k written to the report before scoring).
4. Tie between two `k` values → smaller `k` (less change from the old method). Test in Task 2.
5. `k = 1` reproduces the old Jeffreys number exactly. Test in Task 2.

### Task 1: Exclude 0-offensive-snap games
- Produces: `drop_zero_snap_games(pg) -> tuple[pd.DataFrame, int]` in `props/baseline.py` (drops rows with `offense_snaps == 0`, keeps NaN).
- [ ] Tests `test_zero_snap_game_gives_no_leg_and_no_history`, `test_missing_snap_value_kept` → FAIL → implement → PASS → commit.

### Task 2: Pull strength and chooser
- Produces: `pulled_estimate(hits, n, k) = (hits + 0.5*k) / (n + k)`; `choose_k(legs, ks) -> tuple[int, pd.DataFrame]` (lowest worst band gap across all markets; ties → lower total Brier, then smaller k); `verdict(legs, prob_col="jeffreys", baseline_col="plain")`.
- [ ] Tests `test_k1_equals_jeffreys`, `test_larger_k_pulls_toward_half`, `test_choose_k_minimises_worst_gap`, `test_choose_k_tie_prefers_smaller`, `test_verdict_uses_given_column` → FAIL → implement → PASS → commit.

### Task 3: Run once
- [ ] `uv run python scripts/backtest_2a_redo.py`: build legs 2023–25 from the filtered table; choose `k` on 2023 legs only over `k = 1..40`; write `k` and the 2023 table to the report; then score 2024–25 legs with that `k`; print per-market bands, Brier pulled vs plain, verdict.
- [ ] Freeze v0 in DECISIONS.md only if it passes. Update STATUS. One reviewer. Commit, push.
