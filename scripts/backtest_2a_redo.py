"""Step 2a redo: choose one global pull strength k on 2023, then score 2024-25 once.

Rules: docs/DECISIONS.md "Step 2a redo pre-registration".
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from props.baseline import MARKETS, build_legs, drop_zero_snap_games, pulled_estimate  # noqa: E402
from props.calibration import choose_k, verdict  # noqa: E402

KS = range(1, 41)
OUT = ROOT / "data/processed"


def main():
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                            cwd=ROOT).stdout.strip()
    pg = pd.read_parquet(OUT / "player_games.parquet")
    pg = pg[pg["season"] <= 2025]
    pg, dropped = drop_zero_snap_games(pg)

    # 1) choose k on 2023 only, and write it down before any 2024-25 leg exists
    legs23 = build_legs(pg, [2023])
    k, k_table = choose_k(legs23, KS)
    choice = {"code_commit": commit, "zero_snap_games_dropped": dropped, "legs_2023": len(legs23), "k": k,
              "k_table_2023": k_table.round(4).to_dict("records")}
    (OUT / "k_choice_2a_redo.json").write_text(json.dumps(choice, indent=2))
    print(f"k chosen on 2023: {k} (worst 2023 gap {k_table.set_index('k').loc[k, 'worst_gap_points']:.1f} pts)")

    # 2) score 2024-25 once with that k
    legs = build_legs(pg, [2024, 2025])
    legs["pulled"] = pulled_estimate(legs["hits_prior_season"], legs["n_prior_season"], k)
    v = verdict(legs, prob_col="pulled")
    if set(v["markets"]) != set(MARKETS):
        raise RuntimeError("missing markets")
    legs.to_parquet(OUT / "legs_2a_redo.parquet", index=False)
    (OUT / "calibration_2a_redo.json").write_text(json.dumps({**choice, "legs_2024_25": len(legs), **v},
                                                             indent=2, default=float))
    for market, m in v["markets"].items():
        print(f"\n== {market}: {m['legs']} legs | bands pass {m['bands_pass']} (worst {m['worst_gap_points']:.1f})"
              f" | Brier pulled {m['brier_jeffreys']:.4f} vs plain {m['brier_plain']:.4f} | PASS {m['pass']}")
        print(pd.DataFrame(m["bands"]).round(3).to_string(index=False))
    print("\nOVERALL PASS:", v["overall_pass"], "| legs 2024-25:", len(legs), "| k:", k)


if __name__ == "__main__":
    main()
