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
    p = player_stats[player_stats["season_type"] == "REG"].reset_index(drop=True)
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


OLD_AUDIT_PULL_DATE = "2026-10-09"


def old_cut_counts(player_stats: pd.DataFrame, schedules: pd.DataFrame) -> dict:
    """Counts as of the old audit's pull date: completed REG games played on or before Oct 9, 2026."""
    g = completed_reg_games(schedules)
    cut_ids = set(g.loc[g["gameday"].astype(str) <= OLD_AUDIT_PULL_DATE, "game_id"])
    p = player_stats[(player_stats["season_type"] == "REG") & player_stats["game_id"].isin(cut_ids)]
    return {"regular_season_rows": int(len(p)), "completed_games": len(cut_ids)}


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


ZERO_STATS = ["passing_yards", "rushing_yards", "receiving_yards", "receptions", "targets", "carries",
              "target_share"]
OFFENSE_POSITIONS = ["QB", "RB", "FB", "WR", "TE"]


def add_played_zero_rows(pg: pd.DataFrame, snap_counts: pd.DataFrame, ids: pd.DataFrame,
                         schedules: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Add a zero-stat row when snap data shows an offensive player on the field but he has no stat row.

    No snaps (or no snap row) means did-not-play: nothing is added. Unlinked IDs are counted, not added.
    """
    s = snap_counts[(snap_counts["game_type"] == "REG") & (snap_counts["offense_snaps"] > 0)
                    & snap_counts["position"].isin(OFFENSE_POSITIONS)]
    idmap = ids.dropna(subset=["gsis_id", "pfr_id"]).drop_duplicates("pfr_id")[["pfr_id", "gsis_id"]]
    s = s.merge(idmap, left_on="pfr_player_id", right_on="pfr_id", how="left")
    no_link = s["gsis_id"].isna()
    s = s[~no_link].rename(columns={"gsis_id": "player_id", "player": "player_display_name"})
    have = set(zip(pg["game_id"], pg["player_id"]))
    s = s[[k not in have for k in zip(s["game_id"], s["player_id"])]]
    s = s.drop_duplicates(["game_id", "player_id"], keep=False)

    games = completed_reg_games(schedules)[["game_id", "home_team", "away_team"] + GAME_COLS[1:]]
    s = s[["game_id", "season", "week", "player_id", "player_display_name", "position", "team",
           "offense_snaps", "offense_pct"]].merge(games, on="game_id", how="inner")
    in_game = (s["team"] == s["home_team"]) | (s["team"] == s["away_team"])
    s = s[in_game]
    s["is_home"] = s["team"] == s["home_team"]
    s["opponent_team"] = s["away_team"].where(s["is_home"], s["home_team"])
    s = s.drop(columns=["home_team", "away_team"]).assign(**{c: 0.0 for c in ZERO_STATS},
                                                           zero_stat_added=True)
    out = pd.concat([pg.assign(zero_stat_added=False), s], ignore_index=True)
    out = out.sort_values(["gameday", "game_id", "player_id"]).reset_index(drop=True)
    report = {"zero_rows_added": int(len(s)), "skipped_no_id_link": int(no_link.sum()),
              "skipped_team_not_in_game": int((~in_game).sum())}
    return out, report
