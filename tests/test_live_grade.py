import numpy as np
import pandas as pd

from props.live_grade import grade_open, running_table, stop_rule


def log_row(pid, game, strategy="v1", side="Over", line=50.5, market="receiving_yards", emailed=True):
    return dict(window_id="w", week=13, strategy=strategy, game_id=game, gameday="2026-12-06", player_id=pid,
                name=pid, team="T", market=market, line=line, side=side, price=-110, our_chance=.6, implied=.5,
                edge=.1, n_prior=5, hits_prior=4, emailed=emailed)


def pg_row(pid, game, yards, snaps=40.0):
    return dict(game_id=game, player_id=pid, receiving_yards=yards, rushing_yards=0.0, passing_yards=0.0,
                offense_snaps=snaps)


def test_ungraded_until_stats_exist():
    log = pd.DataFrame([log_row("a", "g1"), log_row("b", "g2")])
    pg = pd.DataFrame([pg_row("a", "g1", 70)])           # g2 stats not published yet
    out = grade_open(log, pg).set_index("player_id")
    assert out.loc["a", "result"] == "win" and np.isclose(out.loc["a", "pnl"], 100 / 110)
    assert pd.isna(out.loc["b", "result"])


def test_inactive_player_void_once_game_has_stats():
    log = pd.DataFrame([log_row("a", "g1"), log_row("z", "g1")])
    out = grade_open(log, pd.DataFrame([pg_row("a", "g1", 70)])).set_index("player_id")
    assert out.loc["z", "result"] == "void"


def test_regrade_is_stable():
    log = grade_open(pd.DataFrame([log_row("a", "g1")]), pd.DataFrame([pg_row("a", "g1", 70)]))
    again = grade_open(log, pd.DataFrame([pg_row("a", "g1", 10)]))   # a later stat correction does not flip it
    assert again.iloc[0].result == "win" and again.iloc[0].graded_utc == log.iloc[0].graded_utc


def test_table_per_strategy_and_market():
    rows = [log_row("a", "g1"), log_row("b", "g1", strategy="favorites", side="Under"),
            log_row("c", "g2", market="rushing_yards", emailed=False)]
    pg = pd.DataFrame([pg_row("a", "g1", 70), pg_row("b", "g1", 70), dict(pg_row("c", "g2", 0), rushing_yards=80)])
    t = running_table(grade_open(pd.DataFrame(rows), pg), reps=200)
    assert t["v1"]["pooled"]["legs"] == 2 and t["v1"]["pooled"]["hit_rate"] == 1.0
    assert set(t["v1"]) == {"pooled", "receiving_yards", "rushing_yards"}
    assert t["favorites"]["pooled"]["hit_rate"] == 0.0
    assert t["v1_emailed_only"]["pooled"]["legs"] == 1


def test_stop_rule_needs_3_points_and_range_above_zero():
    table = {"a": {"pooled": {"edge": .05, "edge_range": [.01, .09]}},
             "b": {"pooled": {"edge": .05, "edge_range": [-.01, .09]}},
             "c": {"pooled": {"edge": .029, "edge_range": [.001, .05]}}}
    assert stop_rule(table) == {"passing": ["a"], "verdict": "GO"}
    assert stop_rule({"b": table["b"]})["verdict"] == "CLOSE"


def test_grades_log_read_back_from_csv(tmp_path):
    p = tmp_path / "picks.csv"
    pd.DataFrame([log_row("a", "g1")]).assign(result=np.nan, actual=np.nan, pnl=np.nan, graded_utc=np.nan).to_csv(p, index=False)
    out = grade_open(pd.read_csv(p), pd.DataFrame([pg_row("a", "g1", 70)]))
    assert out.iloc[0].result == "win"
