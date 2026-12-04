"""Step 2a: baseline calibration backtest, 2023-2025. Run once; rules are pre-registered in DECISIONS.md."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from props.baseline import MARKETS, build_legs  # noqa: E402
from props.calibration import band_table, brier, verdict  # noqa: E402

SEASONS = [2023, 2024, 2025]


def split(legs, col):
    out = {}
    for (market, key), q in legs.groupby(["market", col]):
        t = band_table(q)
        out[f"{market} / {key}"] = {"legs": len(q), "worst_gap_points": round(float(t.gap_points.abs().max()), 1),
                                   "brier_jeffreys": round(brier(q, "jeffreys"), 4),
                                   "brier_plain": round(brier(q, "plain"), 4)}
    return out


def main():
    pg = pd.read_parquet(ROOT / "data/processed/player_games.parquet")
    pg = pg[pg["season"] <= max(SEASONS)]  # 2026 never feeds this backtest
    legs = build_legs(pg, SEASONS)
    v = verdict(legs)
    if set(v["markets"]) != set(MARKETS):
        raise RuntimeError(f"missing markets: {set(MARKETS) - set(v['markets'])}")
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                            cwd=ROOT).stdout.strip()
    report = {"code_commit": commit, "seasons": SEASONS, "legs_total": len(legs),
              "legs_by_line_pct": {int(k): int(n) for k, n in legs.line_pct.value_counts().sort_index().items()},
              "legs_on_zero_stat_games": int(legs.merge(pg[["game_id", "player_id", "zero_stat_added"]],
                                                        on=["game_id", "player_id"]).zero_stat_added.sum()),
              **v, "by_season_info_only": split(legs, "season"), "by_position_info_only": split(legs, "position")}
    out = ROOT / "data/processed"
    legs.to_parquet(out / "legs_2a.parquet", index=False)
    (out / "calibration_2a.json").write_text(json.dumps(report, indent=2, default=float))
    for market, m in v["markets"].items():
        print(f"\n== {market}: {m['legs']} legs | bands pass {m['bands_pass']} (worst {m['worst_gap_points']:.1f} pts)"
              f" | Brier jeffreys {m['brier_jeffreys']:.4f} vs plain {m['brier_plain']:.4f} | PASS {m['pass']}")
        print(pd.DataFrame(m["bands"]).round(3).to_string(index=False))
    print("\nOVERALL PASS:", v["overall_pass"], "| legs:", len(legs), "| by line %:", report["legs_by_line_pct"],
          "| legs on zero-stat games:", report["legs_on_zero_stat_games"])


if __name__ == "__main__":
    main()
