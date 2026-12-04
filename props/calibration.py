"""Step 2a scoring: 10-point calibration bands (sparse ones pooled toward 50%), Brier, pass/fail.

Pass bar is pre-registered in docs/DECISIONS.md (2026-12-04, Step 2a pre-registration).
"""
import numpy as np
import pandas as pd

MAX_GAP_POINTS = 5.0
MIN_BAND_N = 100


def _groups(counts: dict[int, int], min_n: int) -> list[list[int]]:
    """Group 10-point bands (0..9) so each group has >= min_n legs, pooling from the edges toward 50%."""
    def side(order):
        closed, current = [], []
        for b in order:
            if counts.get(b, 0) == 0 and not current:
                continue
            current.append(b)
            if sum(counts.get(x, 0) for x in current) >= min_n:
                closed.append(current)
                current = []
        return closed, current

    low, low_left = side(range(0, 5))
    high, high_left = side(range(9, 4, -1))
    left = low_left + high_left
    if left:  # sparse middle: merge across 50% with the innermost group
        if high:
            high[-1] += left
        elif low:
            low[-1] += left
        else:
            low.append(left)
    return [sorted(g) for g in low + high[::-1]]


def band_table(legs: pd.DataFrame, prob_col: str = "jeffreys", min_n: int = MIN_BAND_N) -> pd.DataFrame:
    legs = legs.dropna(subset=[prob_col, "hit"])
    band = np.minimum((legs[prob_col].to_numpy(float) * 10).astype(int), 9)
    counts = pd.Series(band).value_counts().to_dict()
    rows = []
    for g in _groups(counts, min_n):
        cell = legs[np.isin(band, g)]
        mean_est, actual = float(cell[prob_col].mean()), float(cell["hit"].mean())
        rows.append({"band": f"{min(g) * 10}-{(max(g) + 1) * 10}%", "n": len(cell),
                     "mean_estimate": mean_est, "actual_rate": actual,
                     "gap_points": (actual - mean_est) * 100})
    return pd.DataFrame(rows, columns=["band", "n", "mean_estimate", "actual_rate", "gap_points"])


def brier(legs: pd.DataFrame, prob_col: str) -> float:
    legs = legs.dropna(subset=[prob_col, "hit"])
    return float(((legs[prob_col] - legs["hit"]) ** 2).mean())


def verdict(legs: pd.DataFrame, prob_col: str = "jeffreys", baseline_col: str = "plain") -> dict:
    """Per-market pass/fail. `brier_jeffreys` holds the Brier of `prob_col` (name kept for the first 2a run)."""
    markets = {}
    for market, q in legs.groupby("market"):
        t = band_table(q, prob_col)
        worst = float(t.gap_points.abs().max())
        bj, bp = brier(q, prob_col), brier(q, baseline_col)
        bands_pass = bool(worst <= MAX_GAP_POINTS)
        beats_plain = bool(bj < bp)
        markets[market] = {"legs": int(len(q)), "bands_pass": bands_pass, "worst_gap_points": worst,
                           "brier_jeffreys": bj, "brier_plain": bp, "beats_plain": beats_plain,
                           "pass": bands_pass and beats_plain, "bands": t.to_dict("records")}
    return {"markets": markets, "overall_pass": bool(markets) and all(m["pass"] for m in markets.values())}


def choose_k(legs: pd.DataFrame, ks) -> tuple[int, pd.DataFrame]:
    """Pick one global pull strength k: smallest worst band gap over all markets; ties -> lower Brier, smaller k."""
    from props.baseline import pulled_estimate

    rows = []
    for k in ks:
        q = legs.assign(pulled=pulled_estimate(legs["hits_prior_season"], legs["n_prior_season"], k))
        worst = max(float(band_table(m, "pulled").gap_points.abs().max()) for _, m in q.groupby("market"))
        rows.append({"k": k, "worst_gap_points": worst, "brier": brier(q, "pulled")})
    table = pd.DataFrame(rows)
    best = table.assign(w=table.worst_gap_points.round(9), b=table.brier.round(12)).sort_values(["w", "b", "k"])
    return int(best.k.iloc[0]), table.sort_values("k").reset_index(drop=True)
