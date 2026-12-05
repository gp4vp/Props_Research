"""Step 5: grade logged picks once nflverse has the game's stats; running table; the Week 18 stop rule.

Rules: docs/DECISIONS.md "Step 5 pre-registration" (7-8). Grading reuses the frozen Step 3 `grade`.
"""
import pandas as pd

from props.realprice import grade, summarise

STRATEGIES = ["v1", "v0_candidate", "linesmate", "favorites"]
GO_EDGE = 0.03


def grade_open(log: pd.DataFrame, pg_all: pd.DataFrame) -> pd.DataFrame:
    """Grade only ungraded picks whose game has published stats. Graded picks are never re-graded."""
    log = log.copy()
    for c in ["actual", "result", "pnl", "graded_utc"]:
        log[c] = log[c].astype("object") if c in log else pd.Series([pd.NA] * len(log), dtype="object")
    todo = log["result"].isna() & log["game_id"].isin(set(pg_all["game_id"]))
    if todo.any():
        g = grade(log[todo], pg_all)
        log.loc[todo, ["actual", "result", "pnl"]] = g[["actual", "result", "pnl"]].to_numpy()
        log.loc[todo, "graded_utc"] = pd.Timestamp.now(tz="UTC").isoformat()
    return log


def running_table(log: pd.DataFrame, reps: int = 2000) -> dict:
    done = log[log["result"].notna()].copy()
    done["pnl"] = done["pnl"].astype(float)
    games = sorted(done["game_id"].unique())
    sets = {s: done[done["strategy"] == s] for s in STRATEGIES}
    sets["v1_emailed_only"] = done[(done["strategy"] == "v1") & done["emailed"].astype(str).isin(["True", "true"])]
    return {s: summarise(q, games, reps=reps) for s, q in sets.items() if len(q)}


def stop_rule(table: dict) -> dict:
    """GO only if a strategy's pooled edge >= 3 points and its whole 95% range is above 0."""
    passing = [s for s, t in table.items() if s != "v1_emailed_only"  # a reported subset, not a strategy
               and t["pooled"]["edge"] >= GO_EDGE and t["pooled"]["edge_range"]
               and t["pooled"]["edge_range"][0] > 0]
    return {"passing": passing, "verdict": "GO" if passing else "CLOSE"}
