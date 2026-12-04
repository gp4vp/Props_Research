"""Step 2b: try context blocks (a)-(e) once each on top of v0-candidate (k = 7); freeze v1. Run once.

Rules: docs/DECISIONS.md "Step 2b pre-registration".
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from props.adjust import apply_block, fit_block  # noqa: E402
from props.baseline import build_legs, drop_zero_snap_games, pulled_estimate  # noqa: E402
from props.blocks import overall_brier, walk_blocks  # noqa: E402
from props.calibration import verdict  # noqa: E402
from props.context import BLOCKS, add_context  # noqa: E402

K = 7
DATA = ROOT / "data"


def show(title, v):
    print(f"\n#### {title}: OVERALL PASS {v['overall_pass']}")
    for market, m in v["markets"].items():
        print(f"== {market}: {m['legs']} legs | worst {m['worst_gap_points']:.1f} pts | Brier {m['brier_jeffreys']:.4f}"
              f" vs plain {m['brier_plain']:.4f} | PASS {m['pass']}")
        print(pd.DataFrame(m["bands"]).round(3).to_string(index=False))


def main():
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                            cwd=ROOT).stdout.strip()
    pg = pd.read_parquet(DATA / "processed/player_games.parquet")
    pg, _ = drop_zero_snap_games(pg[pg["season"] <= 2025])
    legs = build_legs(pg, [2023, 2024, 2025])
    legs["v0"] = pulled_estimate(legs["hits_prior_season"], legs["n_prior_season"], K)
    legs = add_context(legs, pg, pd.read_parquet(DATA / "raw/injuries.parquet"),
                       pd.read_parquet(DATA / "raw/schedules.parquet"))
    train, test = legs[legs.season == 2023], legs[legs.season.isin([2024, 2025])]
    coverage = {f: {int(s): round(float(legs.loc[legs.season == s, f].notna().mean()), 3) for s in (2023, 2024, 2025)}
                for feats in BLOCKS.values() for f in feats}

    kept, log, model = walk_blocks(train, test, BLOCKS, "v0", cannot_keep={"e_injuries"})

    # information only: block (e) on 2024, the one check season with injury timestamps
    kept_feats = [f for b in kept for f in BLOCKS[b]]
    t24 = test[test.season == 2024]
    e_model = fit_block(train, kept_feats + BLOCKS["e_injuries"], "v0")
    before24 = verdict(t24.assign(p=apply_block(t24, model, "v0")), prob_col="p")
    after24 = verdict(t24.assign(p=apply_block(t24, e_model, "v0")), prob_col="p")
    e_info = {"brier_2024_without": overall_brier(before24), "brier_2024_with": overall_brier(after24),
              "worst_gap_2024_without": {k: round(x["worst_gap_points"], 1) for k, x in before24["markets"].items()},
              "worst_gap_2024_with": {k: round(x["worst_gap_points"], 1) for k, x in after24["markets"].items()}}

    v0 = verdict(test, prob_col="v0")
    v1 = verdict(test.assign(v1=apply_block(test, model, "v0")), prob_col="v1")
    (ROOT / "models").mkdir(exist_ok=True)
    (ROOT / "models/v1.json").write_text(json.dumps({"base": f"pulled hit rate, k={K}", "kept_blocks": kept,
                                                     "features": kept_feats, "model": model, "code_commit": commit},
                                                    indent=2))
    report = {"code_commit": commit, "legs_train_2023": len(train), "legs_test_2024_25": len(test),
              "feature_coverage": coverage, "block_log": log, "kept": kept, "e_info_2024_only": e_info,
              "v0_candidate": v0, "v1": v1}
    (DATA / "processed/backtest_2b.json").write_text(json.dumps(report, indent=2, default=float))

    print("feature coverage (share of legs with a value):", json.dumps(coverage))
    for r in log:
        print(f"block {r['block']}: {r['decision']} | Brier {r['brier_before']:.5f} -> {r['brier_after']:.5f}"
              f" | worst gaps {r['worst_gap_before']} -> {r['worst_gap_after']}")
    print("block e, 2024 only (info):", json.dumps(e_info))
    show("v0-candidate (2024-25)", v0)
    show(f"v1 = v0-candidate + {kept or 'no blocks'} (2024-25)", v1)


if __name__ == "__main__":
    main()
