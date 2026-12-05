"""Step 3: estimate real FanDuel lines with v1 / v0-candidate, pick legs, baselines, grade, summarise.

Rules: docs/DECISIONS.md "Step 3 pre-registration".
"""
import numpy as np
import pandas as pd

from props.adjust import apply_block
from props.fanduel import raw_implied

POSITIONS = {"passing_yards": ["QB"], "rushing_yards": ["QB", "RB"], "receiving_yards": ["RB", "WR", "TE"]}
MIN_GAMES = 3
MIN_VALUE, MIN_CHANCE = 0.05, 0.40
ROLE = ["target_share", "carry_share", "offense_pct"]


def american_to_profit(price: float) -> float:
    return price / 100 if price > 0 else 100 / -price


def _with_carry_share(pg: pd.DataFrame) -> pd.DataFrame:
    pg = pg.copy()
    team = pg.groupby(["game_id", "team"])["carries"].transform("sum")
    pg["carry_share"] = (pg["carries"] / team).where(team > 0)
    return pg.sort_values("gameday")


def estimate(lines: pd.DataFrame, pg: pd.DataFrame, model: dict, k: int = 7) -> pd.DataFrame:
    """Chance of the over from earlier 2026 games only (>= 3 needed); v1 adds the frozen role nudge."""
    pg = _with_carry_share(pg)
    rows = []
    for r in lines.itertuples(index=False):
        if r.roster_position not in POSITIONS.get(r.market, []):
            continue
        before = pg[(pg["player_id"] == r.player_id) & (pg["gameday"] < r.gameday)]
        season = before[before["season"] == 2026][r.market].dropna()
        if len(season) < MIN_GAMES:
            continue
        hits, n = int((season > r.line).sum()), len(season)
        last5 = before.tail(5)
        rows.append({**r._asdict(), "n_prior": n, "hits_prior": hits, "p_over_v0": (hits + 0.5 * k) / (n + k),
                     **{f"prior5_{c}": float(last5[c].mean()) if len(last5) else np.nan for c in ROLE}})
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    out["p_over_v1"] = apply_block(out, model, "p_over_v0").to_numpy()
    return out


def _sides(c: pd.DataFrame, p_over: pd.Series) -> pd.DataFrame:
    over = c.assign(side="Over", price=c["over_price"], implied=c["p_over_implied"], our_chance=p_over)
    under = c.assign(side="Under", price=c["under_price"], implied=c["p_under_implied"], our_chance=1 - p_over)
    s = pd.concat([over, under], ignore_index=True)
    return s[s["price"].notna()].assign(value=lambda d: d["our_chance"] - d["implied"],
                                        raw_implied=lambda d: d["price"].map(raw_implied))


def _one_per_player(s: pd.DataFrame, score: list[str], ascending: list[bool]) -> pd.DataFrame:
    s = s.sort_values(score + ["name", "market", "line", "side"], ascending=ascending + [True] * 4)
    return s.drop_duplicates("player_id", keep="first")


def pick_legs(cands: pd.DataFrame, prob_col: str) -> pd.DataFrame:
    s = _sides(cands, cands[prob_col])
    s = s[(s["value"] >= MIN_VALUE - 1e-12) & (s["our_chance"] >= MIN_CHANCE)]
    return _one_per_player(s, ["value"], [False]).reset_index(drop=True)


def linesmate(cands: pd.DataFrame, pg: pd.DataFrame, n: int) -> pd.DataFrame:
    """Highest hit rate over the player's last 10 played games (any season) at that line."""
    pg = pg.sort_values("gameday")
    s = _sides(cands, pd.Series(np.nan, index=cands.index))
    scores = []
    for r in s.itertuples(index=False):
        last10 = pg[(pg["player_id"] == r.player_id) & (pg["gameday"] < r.gameday)][r.market].dropna().tail(10)
        hit = (last10 > r.line) if r.side == "Over" else (last10 < r.line)
        scores.append(float(hit.mean()) if len(last10) else np.nan)
    s = s.assign(baseline_score=scores).dropna(subset=["baseline_score"])
    s = _one_per_player(s, ["baseline_score", "raw_implied"], [False, False])
    return s.sort_values(["baseline_score", "raw_implied", "name"], ascending=[False, False, True]).head(n)


def favorites(cands: pd.DataFrame, n: int) -> pd.DataFrame:
    s = _sides(cands, pd.Series(np.nan, index=cands.index))
    s = _one_per_player(s, ["raw_implied"], [False])
    return s.sort_values(["raw_implied", "name"], ascending=[False, True]).head(n)


def grade(legs: pd.DataFrame, pg: pd.DataFrame) -> pd.DataFrame:
    """Uses the unfiltered table: no row = did not play (void); 0 offensive snaps = excluded."""
    idx = pg.set_index(["game_id", "player_id"])
    results, pnls, actuals = [], [], []
    for r in legs.itertuples(index=False):
        key = (r.game_id, r.player_id)
        if key not in idx.index:
            res, actual = "void", np.nan
        else:
            row = idx.loc[key]
            row = row.iloc[0] if isinstance(row, pd.DataFrame) else row
            actual = row[r.market]
            if row["offense_snaps"] == 0:
                res = "excluded_zero_snaps"
            elif actual == r.line:
                res = "push"
            else:
                res = "win" if (actual > r.line) == (r.side == "Over") else "loss"
        results.append(res)
        actuals.append(actual)
        pnls.append(american_to_profit(r.price) if res == "win" else -1.0 if res == "loss" else 0.0)
    return legs.assign(actual=actuals, result=results, pnl=pnls)


def _measures(g: pd.DataFrame) -> dict:
    live = g[g["result"].isin(["win", "loss", "push"])]
    decided = live[live["result"] != "push"]
    hit = float((decided["result"] == "win").mean()) if len(decided) else np.nan
    implied = float(decided["implied"].mean()) if len(decided) else np.nan
    return {"legs": len(live), "pushes": int((live["result"] == "push").sum()),
            "voids": int((~g["result"].isin(["win", "loss", "push"])).sum()),
            "wins": int((decided["result"] == "win").sum()), "hit_rate": hit, "avg_implied": implied,
            "edge": hit - implied, "pnl": float(live["pnl"].sum()),
            "roi": float(live["pnl"].sum() / len(live)) if len(live) else np.nan}


def summarise(graded: pd.DataFrame, games: list[str], seed: int = 20261204, reps: int = 2000) -> dict:
    out = {}
    groups = [("pooled", graded)] + [(m, q) for m, q in graded.groupby("market")]
    rng = np.random.default_rng(seed)
    draws = [rng.choice(games, size=len(games), replace=True) for _ in range(reps)]
    by_game = {g: q for g, q in graded.groupby("game_id")}
    for name, q in groups:
        m = _measures(q)
        edges, pnls = [], []
        for d in draws:
            parts = [by_game[g] for g in d if g in by_game]
            sample = pd.concat(parts) if parts else graded.iloc[0:0]
            if name != "pooled":
                sample = sample[sample["market"] == name]
            s = _measures(sample)
            if not np.isnan(s["edge"]):
                edges.append(s["edge"])
            pnls.append(s["pnl"])
        m["edge_range"] = [float(np.quantile(edges, 0.025)), float(np.quantile(edges, 0.975))] if edges else None
        m["pnl_range"] = [float(np.quantile(pnls, 0.025)), float(np.quantile(pnls, 0.975))]
        m["thin"] = m["legs"] < 40
        out[name] = m
    return out
