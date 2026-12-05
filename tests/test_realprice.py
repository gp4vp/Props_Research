import numpy as np
import pandas as pd

from props.realprice import (american_to_profit, estimate, favorites, grade, linesmate, pick_legs,
                             summarise)


def day(season, week):
    return (pd.Timestamp(f"{season}-09-10") + pd.Timedelta(days=7 * (week - 1))).strftime("%Y-%m-%d")


def pg_rows(pid, values, season=2026, stat="receiving_yards", position="WR", team="AAA", snaps=40.0):
    rows = []
    for i, v in enumerate(values):
        w = i + 1
        r = dict(season=season, week=w, game_id=f"{season}_{w:02d}_{team}", gameday=day(season, w),
                 player_id=pid, position=position, team=team, passing_yards=0.0, rushing_yards=0.0,
                 receiving_yards=0.0, carries=0.0, target_share=0.1, offense_pct=0.5, offense_snaps=snaps)
        r[stat] = v
        rows.append(r)
    return rows


def cand(pid="a", line=50.5, week=5, market="receiving_yards", over=-110, under=-110, name=None, pos="WR"):
    from props.fanduel import devig
    po, pu = devig(over, under)
    return dict(game_id=f"2026_{week:02d}_AAA", gameday=day(2026, week), player_id=pid, name=name or pid,
                market=market, line=line, over_price=over, under_price=under, p_over_implied=po,
                p_under_implied=pu, roster_position=pos, team="AAA")


EMPTY_MODEL = {}


def test_estimate_uses_only_earlier_2026_games():
    pg = pd.DataFrame(pg_rows("a", [60, 70, 40, 80, 9999, 9999]) + pg_rows("a", [100] * 5, season=2025))
    out = estimate(pd.DataFrame([cand(week=5)]), pg, EMPTY_MODEL).iloc[0]
    assert out.n_prior == 4 and out.hits_prior == 3  # 60, 70, 80 over 50.5; 2025 not used
    assert np.isclose(out.p_over_v0, (3 + 3.5) / (4 + 7))
    assert np.isclose(out.p_over_v1, out.p_over_v0)  # empty model = no nudge


def test_estimate_abstains_under_3_games():
    pg = pd.DataFrame(pg_rows("a", [60, 70]))
    out = estimate(pd.DataFrame([cand(week=3)]), pg, EMPTY_MODEL)
    assert out.empty


def test_out_of_scope_market_position_dropped():
    pg = pd.DataFrame(pg_rows("a", [60, 70, 40, 80], stat="rushing_yards"))
    out = estimate(pd.DataFrame([cand(week=5, market="rushing_yards", pos="WR")]), pg, EMPTY_MODEL)
    assert out.empty


def picks_input(rows):
    return pd.DataFrame(rows)


def test_pick_needs_5_points_and_40pct():
    base = cand()
    rows = [dict(base, player_id="a", name="a", p=0.56),   # over value 6 pts -> pick over
            dict(base, player_id="b", name="b", p=0.54),   # 4 pts -> no pick
            dict(base, player_id="c", name="c", p=0.30)]   # under chance .70, value 20 -> pick under
    legs = pick_legs(picks_input(rows), "p").set_index("player_id")
    assert sorted(legs.index) == ["a", "c"]
    assert legs.loc["a", "side"] == "Over" and legs.loc["c", "side"] == "Under"
    assert np.isclose(legs.loc["c", "our_chance"], 0.70)


def test_pick_requires_40pct_chance():
    rows = [dict(cand(over=400, under=-600), p=0.39)]  # implied over ~0.19: value 20 pts but chance < 40%
    assert pick_legs(picks_input(rows), "p").empty


def test_one_leg_per_player():
    a = dict(cand(), p=0.60)
    b = dict(cand(market="rushing_yards", line=10.5), p=0.70)
    legs = pick_legs(picks_input([a, b]), "p")
    assert len(legs) == 1 and legs.iloc[0].market == "rushing_yards"


def test_linesmate_last10_any_season():
    pg = pd.DataFrame(pg_rows("a", [100] * 8, season=2025) + pg_rows("a", [0, 0, 0, 0])
                      + pg_rows("b", [100] * 4, team="BBB"))
    cands = pd.DataFrame([cand("a", week=5), dict(cand("b", week=5), game_id="2026_05_BBB")])
    legs = linesmate(cands, pg, 1)
    # a: last 10 = 6 games of 100 (2025) + 4 of 0 -> over 60%, under 40%; b: over 4/4 = 100%
    assert list(legs.player_id) == ["b"] and legs.iloc[0].side == "Over"
    a_only = linesmate(cands.iloc[[0]], pg, 1).iloc[0]
    assert a_only.side == "Over" and np.isclose(a_only.baseline_score, 0.6)


def test_favorites_shortest_price():
    cands = pd.DataFrame([cand("a", over=-200, under=160), cand("b", over=-130, under=110),
                          cand("c", over=150, under=-400)])
    legs = favorites(cands, 2)
    assert list(legs.player_id) == ["c", "a"] and list(legs.side) == ["Under", "Over"]


def test_baselines_same_n():
    cands = pd.DataFrame([cand(p, over=-110 - i) for i, p in enumerate("abcde")])
    pg = pd.DataFrame(sum([pg_rows(p, [60, 40, 55, 45]) for p in "abcde"], []))
    assert len(favorites(cands, 3)) == 3 and len(linesmate(cands, pg, 3)) == 3


def leg(pid, side, line, price=-110, market="receiving_yards", week=5, implied=0.5):
    return dict(game_id=f"2026_{week:02d}_AAA", player_id=pid, market=market, line=line, side=side,
                price=price, implied=implied)


def test_push_excluded_from_hit_rate_and_zero_pnl():
    pg = pd.DataFrame(pg_rows("a", [0, 0, 0, 0, 50]) + pg_rows("b", [0, 0, 0, 0, 60], team="AAA"))
    g = grade(pd.DataFrame([leg("a", "Over", 50.0), leg("b", "Over", 50.0, price=150)]), pg)
    assert list(g.result) == ["push", "win"] and list(g.pnl) == [0.0, 1.5]
    s = summarise(g, games=["2026_05_AAA"])["pooled"]
    assert s["legs"] == 2 and s["pushes"] == 1 and s["hit_rate"] == 1.0


def test_void_when_did_not_play():
    pg = pd.DataFrame(pg_rows("a", [10, 10, 10, 10]))  # no week-5 row
    g = grade(pd.DataFrame([leg("a", "Over", 50.5)]), pg)
    assert g.iloc[0].result == "void" and g.iloc[0].pnl == 0


def test_zero_offensive_snaps_excluded():
    rows = pg_rows("a", [10, 10, 10, 10, 0])
    rows[-1]["offense_snaps"] = 0.0
    g = grade(pd.DataFrame([leg("a", "Under", 50.5)]), pd.DataFrame(rows))
    assert g.iloc[0].result == "excluded_zero_snaps" and g.iloc[0].pnl == 0


def test_profit_from_american_odds():
    assert american_to_profit(150) == 1.5 and np.isclose(american_to_profit(-120), 100 / 120)


def test_summary_edge_and_bootstrap_resamples_games():
    rows = [dict(leg(f"p{i}", "Over", 50.5, week=w), result=r, pnl=0.91 if r == "win" else -1.0)
            for i, (w, r) in enumerate([(5, "win"), (5, "loss"), (6, "win"), (6, "win")])]
    s = summarise(pd.DataFrame(rows), games=["2026_05_AAA", "2026_06_AAA"], reps=500)
    p = s["pooled"]
    assert p["legs"] == 4 and np.isclose(p["hit_rate"], 0.75) and np.isclose(p["edge"], 0.25)
    assert p["thin"] is True  # fewer than 40 legs
    lo, hi = p["edge_range"]
    assert lo <= p["edge"] <= hi and lo >= -0.5 and hi <= 0.5  # game-level resampling: edges can only be 0, .25 or .5
