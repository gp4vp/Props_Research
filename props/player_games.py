"""Build the player-game table. Ported from the v0.1 audit (reference/, read-only).

Same-game stats are OUTCOMES. Only `prior*` columns may be used as predictors.
"""
import pandas as pd

GAME_COLS = ["game_id", "gameday", "spread_line", "total_line", "roof", "surface", "temp", "wind",
             "stadium_id", "stadium"]
PG_KEY = ["season", "week", "game_id", "player_id"]


def completed_reg_games(schedules: pd.DataFrame) -> pd.DataFrame:
    s = schedules[(schedules["game_type"] == "REG") & schedules["home_score"].notna()].copy()
    s["season"] = s["season"].astype(int)
    s["week"] = s["week"].astype(int)
    return s


def _fixture(games: pd.DataFrame) -> pd.DataFrame:
    """One row per team-game: (season, week, team, opponent_team) -> game columns."""
    cols = ["season", "week"] + GAME_COLS
    home = games[cols + ["home_team", "away_team"]].rename(
        columns={"home_team": "team", "away_team": "opponent_team"}).assign(is_home=True)
    away = games[cols + ["home_team", "away_team"]].rename(
        columns={"away_team": "team", "home_team": "opponent_team"}).assign(is_home=False)
    fx = pd.concat([home, away], ignore_index=True)
    if fx.duplicated(["season", "week", "team", "opponent_team"]).any():
        raise ValueError("Ambiguous schedule: duplicate team/opponent/week games.")
    return fx


def attach_games(player_stats: pd.DataFrame, schedules: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    p = player_stats[player_stats["season_type"] == "REG"].copy()
    p["season"] = p["season"].astype(int)
    p["week"] = p["week"].astype(int)
    fx = _fixture(completed_reg_games(schedules))
    src_gid = p.pop("game_id") if "game_id" in p else None
    joined = p.merge(fx, on=["season", "week", "team", "opponent_team"], how="left",
                     validate="many_to_one")
    matched = joined["game_id"].notna()
    conflicts = int((matched & src_gid.notna() & (src_gid.values != joined["game_id"])).sum()) \
        if src_gid is not None else 0
    null_id = matched & joined["player_id"].isna()
    pg = joined[matched & ~null_id]
    dup = pg.duplicated(PG_KEY, keep=False)
    pg = pg[~dup].sort_values(["gameday", "game_id", "player_id"]).reset_index(drop=True)
    report = {
        "player_rows_reg": int(len(p)),
        "unmatched_rows": int((~matched).sum()),
        "source_game_id_conflicts": conflicts,
        "null_player_id_rows": int(null_id.sum()),
        "duplicate_player_game_rows_removed": int(dup.sum()),
        "player_game_rows": int(len(pg)),
    }
    return pg, report


def old_cut_counts(player_stats: pd.DataFrame, schedules: pd.DataFrame) -> dict:
    """Counts for the old audit's cut: 2022-2025 plus 2026 weeks 1-5 (data as of Oct 9, 2026)."""
    def in_cut(df):
        season, week = df["season"].astype(int), df["week"].astype(int)
        return season.between(2022, 2025) | ((season == 2026) & (week <= 5))

    p = player_stats[(player_stats["season_type"] == "REG") & in_cut(player_stats)]
    g = completed_reg_games(schedules)
    return {"regular_season_rows": int(len(p)), "completed_games": int(g[in_cut(g)]["game_id"].nunique())}


LAG_STATS = ["passing_yards", "rushing_yards", "receiving_yards", "receptions", "targets", "carries",
             "target_share", "offense_pct"]


def add_snaps(pg: pd.DataFrame, snap_counts: pd.DataFrame, ids: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Attach offense snaps via pfr_id -> gsis_id. Unmatched snap rows are counted; missing stays NaN."""
    idmap = ids.dropna(subset=["gsis_id", "pfr_id"]).drop_duplicates("pfr_id")[["pfr_id", "gsis_id"]]
    s = snap_counts.merge(idmap, left_on="pfr_player_id", right_on="pfr_id", how="left")
    s = s.rename(columns={"gsis_id": "player_id"})[["game_id", "player_id", "offense_snaps", "offense_pct"]]
    keys = pg[["game_id", "player_id"]].drop_duplicates()
    hit = s.merge(keys, on=["game_id", "player_id"], how="left", indicator=True)["_merge"] == "both"
    s = s[hit.values].drop_duplicates(["game_id", "player_id"], keep=False)
    out = pg.drop(columns=["offense_snaps", "offense_pct"], errors="ignore").merge(
        s, on=["game_id", "player_id"], how="left", validate="one_to_one")
    report = {"snap_rows_unmatched": int((~hit).sum()),
              "player_games_without_snaps": int(out["offense_pct"].isna().sum())}
    return out, report


def add_lagged_features(pg: pd.DataFrame, window: int = 5) -> pd.DataFrame:
    """prior{window}_{stat}: mean of the player's previous `window` games (by date, across seasons).

    The current game is never included (shift(1)). NaN stays NaN; byes are skipped naturally
    because only played games have rows.
    """
    out = pg.sort_values(["gameday", "game_id", "player_id"]).reset_index(drop=True)
    g = out.groupby("player_id", sort=False)
    out["prior_games"] = g.cumcount()
    for stat in LAG_STATS:
        out[f"prior{window}_{stat}"] = g[stat].transform(
            lambda z: z.shift(1).rolling(window, min_periods=1).mean())
    return out
