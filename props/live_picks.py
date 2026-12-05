"""Step 5: picks for one window from four pre-declared strategies, the emailed legs and parlay, the pick log.

Rules: docs/DECISIONS.md "Step 5 pre-registration" (4-6). Reuses the frozen Step 3 code unchanged.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from props.baseline import drop_zero_snap_games
from props.fanduel import fanduel_lines, match_names
from props.realprice import _sides, estimate, linesmate, pick_legs

LOG_KEY = ["window_id", "strategy", "player_id", "market"]
COLS = ["window_id", "week", "strategy", "game_id", "gameday", "player_id", "name", "team", "market", "line", "side",
        "price", "our_chance", "implied", "edge", "n_prior", "hits_prior", "emailed"]
MAX_EMAIL, MIN_EMAIL = 5, 3


def latest_rosters(rosters: pd.DataFrame, week: int) -> pd.DataFrame:
    """The latest 2026 weekly roster at or before `week`, relabelled as that week (rosters can lag)."""
    r = rosters[(rosters["season"] == 2026) & (rosters["week"] <= week)]
    return r[r["week"] == r["week"].max()].assign(week=week)


def favorites_live(cands: pd.DataFrame, n: int) -> pd.DataFrame:
    """Shortest price; ties -> Under, then name. One leg per player."""
    s = _sides(cands, pd.Series(np.nan, index=cands.index)).assign(under_first=lambda d: d["side"] != "Under")
    s = s.sort_values(["raw_implied", "under_first", "name", "market", "line"],
                      ascending=[False, True, True, True, True])
    return s.drop_duplicates("player_id").head(n)


def build_picks(window: pd.Series, responses: dict, pg_all: pd.DataFrame, rosters: pd.DataFrame,
                schedule: pd.DataFrame, model: dict) -> pd.DataFrame:
    lines = fanduel_lines(responses)
    sch = schedule.set_index("game_id")
    games = {g: {"week": int(sch.at[g, "week"]), "home_team": sch.at[g, "home_team"],
                 "away_team": sch.at[g, "away_team"]} for g in responses}
    matched, report = match_names(lines, latest_rosters(rosters, int(window["week"])), games)
    matched["gameday"] = matched["game_id"].map(sch["gameday"])
    pg, _ = drop_zero_snap_games(pg_all)
    cands = estimate(matched, pg, model)
    if cands.empty:
        return pd.DataFrame(columns=COLS)
    v1 = pick_legs(cands, "p_over_v1")
    n = len(v1)
    if n == 0:
        return pd.DataFrame(columns=COLS)
    v0 = pick_legs(cands, "p_over_v0").sort_values(["value", "name"], ascending=[False, True]).head(n)
    lm = linesmate(cands, pg, n).assign(our_chance=lambda d: d["baseline_score"])
    fav = favorites_live(cands, n).assign(our_chance=lambda d: d["raw_implied"])
    emailed = set(v1.sort_values(["value", "name"], ascending=[False, True]).head(MAX_EMAIL)["player_id"])
    out = []
    for name, legs in [("v1", v1), ("v0_candidate", v0), ("linesmate", lm), ("favorites", fav)]:
        legs = legs.assign(strategy=name, window_id=window["window_id"], week=int(window["week"]),
                           edge=lambda d: d["our_chance"] - d["implied"],
                           emailed=(name == "v1") & legs["player_id"].isin(emailed))
        out.append(legs[COLS])
    picks = pd.concat(out, ignore_index=True)
    picks.attrs["match_report"] = report
    return picks


def _reason(r) -> str:
    return (f"Went over {r.line:g} in {int(r.hits_prior)} of {int(r.n_prior)} games this season; "
            f"FanDuel implies {r.implied:.0%}, we estimate {r.our_chance:.0%}.")


def _opposing(a, b) -> bool:
    return a.game_id == b.game_id and a.team == b.team and a.side != b.side


def email_legs(v1: pd.DataFrame):
    """Top 3-5 v1 legs by value with a reason each, and a 2-3 leg parlay (different games first, never opposing)."""
    if "value" not in v1:
        v1 = v1.assign(value=v1["our_chance"] - v1["implied"])
    legs = v1.sort_values(["value", "name"], ascending=[False, True]).head(MAX_EMAIL).reset_index(drop=True)
    legs = legs.assign(reason=[_reason(r) for r in legs.itertuples()])
    chosen = []
    for same_game_ok in (False, True):
        for r in legs.itertuples():
            if len(chosen) == 3 or any(r.Index == c.Index for c in chosen):
                continue
            if any(_opposing(r, c) for c in chosen):
                continue
            if not same_game_ok and any(r.game_id == c.game_id for c in chosen):
                continue
            chosen.append(r)
    parlay = legs.loc[[c.Index for c in chosen]] if len(chosen) >= 2 else None
    return legs, parlay


def append_log(picks: pd.DataFrame, path: Path) -> pd.DataFrame:
    """Append, never duplicating a window's pick (safe if a window runs twice)."""
    path = Path(path)
    old = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=COLS)
    new = picks[COLS] if len(picks) else pd.DataFrame(columns=COLS)
    both = pd.concat([old, new], ignore_index=True) if len(old) else new
    both = both.drop_duplicates(LOG_KEY, keep="first")
    path.parent.mkdir(parents=True, exist_ok=True)
    both.to_csv(path, index=False)
    return both
