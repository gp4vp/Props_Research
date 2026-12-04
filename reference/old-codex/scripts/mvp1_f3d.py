#!/usr/bin/env python3
"""Reproducible F3D chronological probability baselines."""
from __future__ import annotations

import json
import math
from bisect import bisect_left
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from mvp1_f3a import ROOT, sha256
from mvp1_f3c import source_histories, verify_inputs

OUT = ROOT / "outputs/mvp1_f3d"
SPEC = ROOT / "research/sprints/MVP1_F3D_EXPERIMENT_SPEC.md"
THRESHOLDS = {"QB_passing": (180, 230, 280), "RB_rushing": (10, 30, 60),
              "WR_receiving": (15, 35, 60), "TE_receiving": (10, 20, 40)}
METHODS = ("frequency_raw", "frequency_jeffreys", "normal_season")
REPS, SEED = 2000, 20261017


def residual_spreads(f3a):
    """Sample SD from scored forecast errors in completed, strictly earlier weeks."""
    observed = f3a.loc[f3a.outcome_state.eq("recorded_value") & f3a.season_mean.notna()].copy()
    observed["residual"] = observed.yards - observed.season_mean
    pool = defaultdict(list)
    table = {}
    for (season, week), block in f3a.groupby(["season", "week"], sort=True):
        for market in THRESHOLDS:
            values = pool[market]
            table[(int(season), int(week), market)] = (len(values), float(np.std(values, ddof=1))
                                                      if len(values) >= 30 else np.nan)
        prior_block = observed.loc[observed.season.eq(season) & observed.week.eq(week)]
        for market, q in prior_block.groupby("market"):
            pool[market].extend(q.residual.astype(float).tolist())
    return table


def predict(f3a, histories, spreads):
    # Outcome fields are deliberately absent from the objects inspected here.
    candidates = f3a.drop(columns=["outcome_state", "yards", "stat_team", "stat_position",
                                   "stat_position_disagrees"])
    rows = []
    for row in candidates.itertuples(index=False):
        market = row.market
        prior_all = histories[(row.roster_position, int(row.season), row.player_id)]
        cut = bisect_left([x[0] for x in prior_all], int(row.week))
        prior = prior_all[:cut]
        if cut != row.prior_observed_games or (prior and prior[-1][0] >= row.week):
            raise ValueError("F3A history count/chronology mismatch")
        spread_n, spread = spreads[(int(row.season), int(row.week), market)]
        for threshold in THRESHOLDS[market]:
            hits = sum(x[2] >= threshold for x in prior)
            raw = hits / cut if cut else np.nan
            smooth = (hits + .5) / (cut + 1) if cut else np.nan
            normal = (.5 * math.erfc((threshold - .5 - row.season_mean) / (spread * math.sqrt(2)))
                      if cut and spread_n >= 30 and np.isfinite(spread) and spread > 0 else np.nan)
            rows.append({"game_id": row.game_id, "player_id": row.player_id,
                         "threshold_yards": threshold, "prior_source_game_ids": ",".join(x[1] for x in prior),
                         "max_prior_source_week": prior[-1][0] if prior else np.nan,
                         "prior_attainments": hits, "spread_prior_residual_n": spread_n,
                         "spread_yards": spread, "frequency_raw": raw,
                         "frequency_jeffreys": smooth, "normal_season": normal})
    pred = candidates.merge(pd.DataFrame(rows), on=["game_id", "player_id"], validate="one_to_many")
    labels = f3a[["game_id", "player_id", "outcome_state", "yards"]]
    pred = pred.merge(labels, on=["game_id", "player_id"], validate="many_to_one")
    pred["attained"] = np.where(pred.outcome_state.eq("recorded_value"),
                                (pred.yards >= pred.threshold_yards).astype(float), np.nan)
    return pred


def groups(frame):
    for (period, market, threshold), q in frame.groupby(["period", "market", "threshold_yards"], sort=True):
        yield period, "pooled", market, threshold, q
    for (season, market, threshold), q in frame.groupby(["season", "market", "threshold_yards"], sort=True):
        yield q.period.iloc[0], str(season), market, threshold, q


def losses(p, y):
    p = np.asarray(p, float)
    y = np.asarray(y, float)
    brier = (p - y) ** 2
    clipped = np.clip(p, 1e-6, 1 - 1e-6)
    logloss = -(y * np.log(clipped) + (1 - y) * np.log1p(-clipped))
    return brier, logloss


def interval(values, blocks):
    if not len(values):
        return np.nan, np.nan
    grouped = pd.DataFrame({"value": values, "block": blocks}).groupby("block").value.agg(["sum", "count"])
    rng = np.random.default_rng(SEED)
    ids = rng.integers(0, len(grouped), size=(REPS, len(grouped)))
    sampled = grouped["sum"].to_numpy()[ids].sum(axis=1) / grouped["count"].to_numpy()[ids].sum(axis=1)
    return tuple(float(v) for v in np.quantile(sampled, [.025, .975]))


def wilson(events, n):
    if not n:
        return np.nan, np.nan
    z = 1.959963984540054
    p = events / n
    center = (p + z*z/(2*n)) / (1 + z*z/n)
    half = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
    return center-half, center+half


def summarize(frame):
    score, reliability, paired = [], [], []
    for period, season, market, threshold, q in groups(frame):
        recorded = q.outcome_state.eq("recorded_value")
        cold = q.prior_observed_games.eq(0)
        for method in METHODS:
            available = q[method].notna()
            s = q.loc[available & recorded].copy()
            brier, logloss = losses(s[method], s.attained)
            blocks = s.season.astype(str) + "-W" + s.week.astype(str).str.zfill(2)
            low, high = interval(brier, blocks)
            bins = np.minimum((s[method].to_numpy(float)*5).astype(int), 4) if len(s) else np.array([], int)
            ece = 0.0
            for bin_id in range(5):
                cell = s.loc[bins == bin_id]
                n = len(cell)
                events = int(cell.attained.sum())
                obs = float(cell.attained.mean()) if n else np.nan
                forecast = float(cell[method].mean()) if n else np.nan
                ci_lo, ci_hi = wilson(events, n)
                if n:
                    ece += n / len(s) * abs(obs - forecast)
                reliability.append({"period": period, "season": season, "market": market,
                                    "threshold_yards": threshold, "method": method, "bin": bin_id,
                                    "bin_low": bin_id/5, "bin_high": (bin_id+1)/5,
                                    "n": n, "event_n": events, "mean_probability": forecast,
                                    "observed_rate": obs, "observed_wilson95_low": ci_lo,
                                    "observed_wilson95_high": ci_hi, "sparse_lt30": n < 30})
            score.append({"period": period, "season": season, "market": market,
                          "threshold_yards": threshold, "method": method,
                          "candidate_n": len(q), "act_n": int(q.roster_status.eq("ACT").sum()),
                          "ina_n": int(q.roster_status.eq("INA").sum()), "cold_start_n": int(cold.sum()),
                          "additional_abstention_n": int((~cold & ~available).sum()),
                          "forecast_available_n": int(available.sum()),
                          "available_unresolved_n": int((available & ~recorded).sum()),
                          "available_missing_stat_row_n": int((available & q.outcome_state.eq("missing_stat_row")).sum()),
                          "available_source_null_n": int((available & q.outcome_state.eq("source_null")).sum()),
                          "available_team_conflict_n": int((available & q.outcome_state.eq("team_conflict")).sum()),
                          "scored_n": len(s), "event_n": int(s.attained.sum()),
                          "season_week_blocks": int(blocks.nunique()),
                          "brier": float(brier.mean()) if len(s) else np.nan,
                          "brier_ci95_low": low, "brier_ci95_high": high,
                          "log_loss": float(logloss.mean()) if len(s) else np.nan,
                          "mean_probability": float(s[method].mean()) if len(s) else np.nan,
                          "observed_rate": float(s.attained.mean()) if len(s) else np.nan,
                          "ece_5bin": ece if len(s) else np.nan})
        common = q.loc[recorded & q.normal_season.notna() & q.frequency_jeffreys.notna()]
        if len(common):
            nb, nl = losses(common.normal_season, common.attained)
            rb, rl = losses(common.frequency_jeffreys, common.attained)
            delta = nb - rb
            blocks = common.season.astype(str) + "-W" + common.week.astype(str).str.zfill(2)
            low, high = interval(delta, blocks)
            paired.append({"period": period, "season": season, "market": market,
                           "threshold_yards": threshold, "common_scored_n": len(common),
                           "season_week_blocks": int(blocks.nunique()),
                           "jeffreys_brier": float(rb.mean()), "normal_brier": float(nb.mean()),
                           "normal_minus_jeffreys_brier": float(delta.mean()),
                           "delta_ci95_low": low, "delta_ci95_high": high,
                           "normal_minus_jeffreys_log_loss": float((nl-rl).mean())})
    return pd.DataFrame(score), pd.DataFrame(reliability), pd.DataFrame(paired)


def main():
    checked = verify_inputs()
    f3a = pd.read_parquet(ROOT / "outputs/mvp1_f3a/candidate_forecasts.parquet")
    spreads = residual_spreads(f3a)
    frame = predict(f3a, source_histories(), spreads)
    score, reliability, paired = summarize(frame)
    OUT.mkdir(parents=True, exist_ok=True)
    files = {"candidate_probabilities.parquet": frame, "threshold_scorecard.csv": score,
             "calibration_reliability.csv": reliability, "paired_comparisons.csv": paired}
    for name, data in files.items():
        if name.endswith("parquet"):
            data.to_parquet(OUT / name, index=False)
        else:
            data.to_csv(OUT / name, index=False, float_format="%.9f")
    manifest = {"experiment": "MVP1-F3D", "source_vintage": "pinned_final_historical",
                "input_sha256": checked, "spec_sha256": sha256(SPEC),
                "script_sha256": sha256(Path(__file__)),
                "thresholds": THRESHOLDS, "bootstrap": {"reps": REPS, "seed": SEED},
                "output_sha256": {name: sha256(OUT / name) for name in files}}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(score.loc[score.season.eq("pooled") & score.period.eq("later_2025")].to_string(index=False))


if __name__ == "__main__":
    main()
