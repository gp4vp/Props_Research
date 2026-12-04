"""Step 2b pregame context features. Every feature uses only games/reports before kickoff.

Rules: docs/DECISIONS.md "Step 2b pre-registration".
"""
import numpy as np
import pandas as pd

BLOCKS = {
    "a_game": ["total_line", "team_spread"],
    "b_role": ["prior5_target_share", "prior5_carry_share", "prior5_offense_pct"],
    "c_opponent": ["opp_allowed_prior5"],
    "d_weather": ["wind_eff", "indoor"],
    "e_injuries": ["vacated_target_share", "vacated_carry_share"],
}
STAT_OF_MARKET = {"passing_yards": "passing_yards", "rushing_yards": "rushing_yards",
                  "receiving_yards": "receiving_yards", "receptions": "receptions"}


def _prior5(df: pd.DataFrame, by: list[str], col: str) -> pd.Series:
    """Mean of the previous 5 rows' `col` within `by`, rows ordered by gameday (current row excluded)."""
    return df.groupby(by, sort=False)[col].transform(lambda z: z.shift(1).rolling(5, min_periods=1).mean())


def _kickoffs(schedules: pd.DataFrame) -> pd.DataFrame:
    g = schedules[schedules["game_type"] == "REG"]
    kick = pd.to_datetime(g["gameday"] + " " + g["gametime"]).dt.tz_localize("America/New_York")
    base = g[["season", "week"]].assign(kickoff=kick.dt.tz_convert("UTC"))
    return pd.concat([base.assign(team=g["home_team"]), base.assign(team=g["away_team"])], ignore_index=True)


def _vacated(pg: pd.DataFrame, injuries: pd.DataFrame, schedules: pd.DataFrame) -> tuple[pd.DataFrame, set]:
    """Per (season, week, team, player_id): share vacated by OTHER teammates listed Out before kickoff."""
    inj = injuries[(injuries["game_type"] == "REG") & (injuries["report_status"] == "Out")].copy()
    stamped = pd.to_datetime(injuries["date_modified"], utc=True)
    timed_seasons = set(injuries.loc[stamped.notna(), "season"].astype(int))
    inj["date_modified"] = pd.to_datetime(inj["date_modified"], utc=True)
    inj = inj.merge(_kickoffs(schedules), on=["season", "week", "team"], how="left")
    inj = inj[inj["date_modified"].notna() & inj["kickoff"].notna() & (inj["date_modified"] < inj["kickoff"])]

    hist = pg.sort_values("gameday")
    out = []
    for r in inj.itertuples(index=False):
        game_day = r.kickoff.tz_convert("America/New_York").strftime("%Y-%m-%d")
        h = hist[(hist["player_id"] == r.gsis_id) & (hist["gameday"] < game_day)].tail(5)
        out.append({"season": int(r.season), "week": int(r.week), "team": r.team, "out_id": r.gsis_id,
                    "t": float(h["target_share"].mean()) if len(h) else 0.0,
                    "c": float(h["carry_share"].mean()) if len(h) else 0.0})
    return pd.DataFrame(out, columns=["season", "week", "team", "out_id", "t", "c"]), timed_seasons


def add_context(legs: pd.DataFrame, pg: pd.DataFrame, injuries: pd.DataFrame,
                schedules: pd.DataFrame) -> pd.DataFrame:
    pg = pg.sort_values(["gameday", "game_id", "player_id"]).reset_index(drop=True)
    team_carries = pg.groupby(["game_id", "team"])["carries"].transform("sum")
    pg["carry_share"] = (pg["carries"] / team_carries).where(team_carries > 0)
    for col in ["target_share", "carry_share", "offense_pct"]:
        pg[f"prior5_{col}"] = _prior5(pg, ["player_id"], col)

    keep = ["game_id", "player_id", "team", "opponent_team", "is_home", "total_line", "spread_line", "roof",
            "wind", "prior5_target_share", "prior5_carry_share", "prior5_offense_pct"]
    out = legs.merge(pg[keep], on=["game_id", "player_id"], how="left", validate="many_to_one")

    # (a) game: positive spread_line = home favoured (checked against results)
    out["team_spread"] = np.where(out["is_home"], out["spread_line"], -out["spread_line"])

    # (c) opponent: what the defence allowed to this position in its previous 5 games
    allowed = (pg.groupby(["game_id", "gameday", "opponent_team", "position"])[list(STAT_OF_MARKET.values())]
               .sum().reset_index().sort_values(["gameday", "game_id"]))
    for stat in STAT_OF_MARKET.values():
        allowed[f"prior5_{stat}"] = _prior5(allowed, ["opponent_team", "position"], stat)
    allowed = allowed.rename(columns={"opponent_team": "def_team"})
    out = out.merge(allowed[["game_id", "def_team", "position"] + [f"prior5_{s}" for s in STAT_OF_MARKET.values()]],
                    left_on=["game_id", "opponent_team", "position"], right_on=["game_id", "def_team", "position"],
                    how="left")
    out["opp_allowed_prior5"] = [r[f"prior5_{STAT_OF_MARKET[m]}"] for m, (_, r) in zip(out["market"], out.iterrows())]
    out = out.drop(columns=["def_team"] + [f"prior5_{s}" for s in STAT_OF_MARKET.values()])

    # (d) weather: dome/closed = known zero wind; outdoor with no reading stays missing
    indoor = out["roof"].isin(["dome", "closed"])
    out["wind_eff"] = out["wind"].where(~indoor, 0.0)
    out["indoor"] = indoor.astype(float).where(out["roof"].notna())

    # (e) injuries: only Out statuses stamped before kickoff; seasons with no timestamps are missing
    vac, timed = _vacated(pg, injuries, schedules)
    # one row per player-game (not per leg), so a player's several legs don't multiply the sum
    v = out[["season", "week", "team", "player_id"]].drop_duplicates().merge(
        vac, on=["season", "week", "team"], how="left")
    v = v[v["out_id"] != v["player_id"]]
    sums = v.groupby(["season", "week", "team", "player_id"])[["t", "c"]].sum().reset_index()
    out = out.merge(sums, on=["season", "week", "team", "player_id"], how="left")
    has_timing = out["season"].astype(int).isin(timed)
    out["vacated_target_share"] = out["t"].fillna(0.0).where(has_timing)
    out["vacated_carry_share"] = out["c"].fillna(0.0).where(has_timing)
    return out.drop(columns=["t", "c"])
