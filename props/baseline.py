"""Step 2a baseline: proxy lines and the old F3D Jeffreys estimate (reference/old-codex/scripts/mvp1_f3d.py).

Rules are pre-registered in docs/DECISIONS.md (2026-12-04, Step 2a pre-registration).
"""
import math

import numpy as np
import pandas as pd

# market -> (stat column, positions, minimum line)
MARKETS = {
    "passing_yards": ("passing_yards", ["QB"], 100.5),
    "rushing_yards": ("rushing_yards", ["QB", "RB"], 5.5),
    "receiving_yards": ("receiving_yards", ["RB", "WR", "TE"], 5.5),
    "receptions": ("receptions", ["RB", "WR", "TE"], 1.5),
}
LINE_PCTS = (80, 100, 120)
MIN_LINE_GAMES = 3
MIN_SEASON_GAMES = 3
LEG_COLS = ["season", "week", "game_id", "gameday", "player_id", "position", "market", "line_pct", "line",
            "n_prior_season", "hits_prior_season", "jeffreys", "plain", "actual", "hit"]


def proxy_lines(prior_values: list[float]) -> list[tuple[int, float]]:
    """(pct, line) for 80/100/120% of the median of the last 5 values; needs >=3 non-missing."""
    recent = [v for v in list(prior_values)[-5:] if not pd.isna(v)]
    if len(recent) < MIN_LINE_GAMES:
        return []
    median = float(np.median(recent))
    out, seen = [], set()
    for pct in LINE_PCTS:
        line = math.floor(median * pct / 100) + 0.5
        if line not in seen:
            seen.add(line)
            out.append((pct, line))
    return out


def build_legs(pg: pd.DataFrame, seasons: list[int]) -> pd.DataFrame:
    rows = []
    df = pg.sort_values(["gameday", "game_id"])
    for player_id, games in df.groupby("player_id", sort=False):
        games = games.reset_index(drop=True)
        for i, game in games.iterrows():
            if int(game["season"]) not in seasons:
                continue
            prior = games.iloc[:i]
            prior = prior[prior["gameday"] < game["gameday"]]  # strictly earlier games only
            same_season = prior[prior["season"] == game["season"]]
            if len(same_season) < MIN_SEASON_GAMES:
                continue
            for market, (stat, positions, floor_line) in MARKETS.items():
                if game["position"] not in positions:
                    continue
                history = same_season[stat].dropna()
                for pct, line in proxy_lines(prior[stat].tolist()):
                    if line < floor_line or len(history) < MIN_SEASON_GAMES:
                        continue
                    hits = int((history > line).sum())
                    n = len(history)
                    actual = game[stat]
                    rows.append({
                        "season": int(game["season"]), "week": int(game["week"]), "game_id": game["game_id"],
                        "gameday": game["gameday"], "player_id": player_id, "position": game["position"],
                        "market": market, "line_pct": pct, "line": line,
                        "n_prior_season": n, "hits_prior_season": hits,
                        "jeffreys": (hits + 0.5) / (n + 1), "plain": hits / n,
                        "actual": actual, "hit": float(actual > line) if not pd.isna(actual) else np.nan,
                    })
    return pd.DataFrame(rows, columns=LEG_COLS)


def drop_zero_snap_games(pg: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Step 2a redo: a game with 0 offensive snaps is not an offensive game (no leg, no history).

    A missing snap value is kept: unknown is not zero.
    """
    zero = pg["offense_snaps"] == 0
    return pg[~zero].copy(), int(zero.sum())


def pulled_estimate(hits, n, k):
    """(hits + 0.5k) / (n + k). k = 1 is the old F3D Jeffreys formula; larger k pulls toward 50%."""
    return (hits + 0.5 * k) / (n + k)
