"""Step 1 data refresh: pull nflverse, build the lagged player-game table, write evidence report."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from props.player_games import (LAG_STATS, PG_KEY, add_lagged_features, add_played_zero_rows,  # noqa: E402
                                add_snaps, attach_games, old_cut_counts)
from props.sources import load_raw  # noqa: E402
from props.stadiums import build_stadium_table  # noqa: E402

SEASONS = [2022, 2023, 2024, 2025, 2026]
POSITIONS = ["QB", "RB", "FB", "WR", "TE"]
OLD_AUDIT = {"regular_season_rows": 76974, "completed_games": 1152}
OUTCOMES = ["passing_yards", "rushing_yards", "receiving_yards", "receptions", "targets", "carries",
            "target_share", "offense_snaps", "offense_pct"]


def per_season(df, col="season"):
    return {int(k): int(v) for k, v in df.groupby(col).size().items()}


def main():
    raw = load_raw(SEASONS, ROOT / "data/raw")
    ps, sch = raw["player_stats"], raw["schedules"]

    pg, join_report = attach_games(ps, sch)
    pg, snap_report = add_snaps(pg, raw["snap_counts"], raw["ids"])
    pg, zero_report = add_played_zero_rows(pg, raw["snap_counts"], raw["ids"], sch)
    pg = pg[pg["position"].isin(POSITIONS)]
    pg = add_lagged_features(pg)

    reg26 = sch[(sch.season == 2026) & (sch.game_type == "REG")]
    done26 = reg26[reg26.home_score.notna()]
    outdoor = sch[(sch.game_type == "REG") & sch.home_score.notna() & (sch.roof.isin(["outdoors", "open"]))]
    rw, inj, ftn = raw["rosters_weekly"], raw["injuries"], raw["ftn_charting"]

    # Offensive players who were on the field but have no stat row: the "eligibility universe" gap.
    sc, ids = raw["snap_counts"], raw["ids"]
    idmap = ids.dropna(subset=["gsis_id", "pfr_id"]).drop_duplicates("pfr_id")[["pfr_id", "gsis_id"]]
    off = sc[(sc.game_type == "REG") & sc.position.isin(POSITIONS) & (sc.offense_snaps > 0)].merge(
        idmap, left_on="pfr_player_id", right_on="pfr_id", how="left")
    stat_keys = set(zip(ps.game_id, ps.player_id))
    has_stat = [k in stat_keys for k in zip(off.game_id, off.gsis_id)]
    snap_gap = {
        "offense_skill_snap_rows": len(off),
        "no_id_link": int(off.gsis_id.isna().sum()),
        "played_but_no_stat_row": int((off.gsis_id.notna() & ~pd.Series(has_stat, index=off.index)).sum()),
    }

    report = {
        "manifest": json.loads((ROOT / "data/raw/manifest.json").read_text()),
        "check_old_cut": {"now": old_cut_counts(ps, sch), "old_audit": OLD_AUDIT},
        "check_2026_reach": {
            "latest_week_with_player_stats": int(ps[(ps.season == 2026) & (ps.season_type == "REG")].week.max()),
            "completed_games_by_week": {int(k): int(v) for k, v in done26.groupby("week").size().items()},
            "scheduled_games_by_week": {int(k): int(v) for k, v in reg26.groupby("week").size().items()},
        },
        "check_duplicates_and_unmatched": {
            **join_report, **snap_report, "offense_snap_gap": snap_gap, "zero_stat_rows": zero_report,
            "final_duplicate_player_games": int(pg.duplicated(PG_KEY).sum()),
            "final_same_player_same_day_rows": int(pg.duplicated(["player_id", "gameday"]).sum()),
        },
        "table": {"rows": len(pg), "rows_by_season": per_season(pg),
                  "rows_by_position": {k: int(v) for k, v in pg.position.value_counts().items()},
                  "missing_rate_by_column": {c: round(float(pg[c].isna().mean()), 4) for c in OUTCOMES}},
        "coverage": {
            "outdoor_games_with_wind_by_season": {int(k): f"{int(v.wind.notna().sum())}/{len(v)}"
                                                  for k, v in outdoor.groupby("season")},
            "games_with_total_line_by_season": {int(k): f"{int(v.total_line.notna().sum())}/{len(v)}"
                                                for k, v in sch[sch.game_type == "REG"].groupby("season")},
            "injury_rows_by_season": per_season(inj),
            "injuries_latest_2026_week": int(inj[inj.season == 2026].week.max()),
            "inactive_INA_rows_by_season": per_season(rw[rw.status == "INA"]),
            "rosters_latest_2026_week": int(rw[rw.season == 2026].week.max()),
            "inactives_have_timestamp": any("date" in c or "time" in c for c in rw.columns if c != "birth_date"),
            "injury_rows_with_date_modified_by_season": {int(k): f"{int(v.date_modified.notna().sum())}/{len(v)}"
                                                         for k, v in inj.groupby("season")},
            "ftn_rows_by_season": per_season(ftn) if len(ftn) else {},
            "ftn_missing_seasons": raw["ftn_charting"].attrs.get("missing_seasons", []),
        },
    }

    out = ROOT / "data/processed"
    out.mkdir(parents=True, exist_ok=True)
    keep = ["season", "week", "game_id", "gameday", "player_id", "player_display_name", "position", "team",
            "opponent_team", "is_home", "spread_line", "total_line", "roof", "surface", "temp", "wind",
            "stadium_id", "zero_stat_added", "prior_games"] + [f"prior5_{s}" for s in LAG_STATS] + OUTCOMES
    pg[keep].to_parquet(out / "player_games.parquet", index=False)
    build_stadium_table(sch).to_csv(out / "stadiums.csv", index=False)
    (out / "refresh_report.json").write_text(json.dumps(report, indent=2, default=str))
    print(json.dumps({k: v for k, v in report.items() if k != "manifest"}, indent=2, default=str))


if __name__ == "__main__":
    main()
