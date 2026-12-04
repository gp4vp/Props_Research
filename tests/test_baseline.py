import numpy as np
import pandas as pd

from props.baseline import MARKETS, build_legs, proxy_lines

STATS = ["passing_yards", "rushing_yards", "receiving_yards", "receptions"]


def games(values, season=2023, start_week=1, pid="a", position="WR", stat="receiving_yards", other=0.0):
    """One row per value, weekly, for one player. Other stats set to `other`."""
    rows = []
    for i, v in enumerate(values):
        week = start_week + i
        day = (pd.Timestamp(f"{season}-09-07") + pd.Timedelta(days=7 * (week - 1))).strftime("%Y-%m-%d")
        r = dict(season=season, week=week, game_id=f"{season}_{week:02d}_{pid}", gameday=day, player_id=pid,
                 position=position)
        r.update({s: other for s in STATS})
        r[stat] = v
        rows.append(r)
    return pd.DataFrame(rows)


def legs_for(df, market="receiving_yards"):
    out = build_legs(df, seasons=[2023])
    return out[out.market == market]


def test_proxy_lines_rule():
    assert proxy_lines([40, 47, 55]) == [(80, 37.5), (100, 47.5), (120, 56.5)]
    assert proxy_lines([40, 47.5, 48, 50, 60]) == [(80, 38.5), (100, 48.5), (120, 57.5)]
    assert proxy_lines([10, 20]) == []
    assert proxy_lines([1000, 40, 47, 55, 60, 70]) == [(80, 44.5), (100, 55.5), (120, 66.5)]


def test_proxy_lines_need_3_non_missing_in_last_5():
    assert proxy_lines([10, 20, np.nan, np.nan, 30]) == [(80, 16.5), (100, 20.5), (120, 24.5)]
    assert proxy_lines([10, 20, 30, np.nan, np.nan, np.nan]) == []


def test_duplicate_lines_dropped():
    assert proxy_lines([2, 2, 2]) == [(80, 1.5), (100, 2.5)]


def test_markets_cover_spec_positions():
    assert MARKETS["passing_yards"] == ("passing_yards", ["QB"], 100.5)
    assert MARKETS["receptions"] == ("receptions", ["RB", "WR", "TE"], 1.5)
    assert set(MARKETS) == {"passing_yards", "rushing_yards", "receiving_yards", "receptions"}


def test_jeffreys_matches_old_formula():
    # 4 earlier games; line at 100% of median(10,50,50,50) = 50 -> 50.5? use values giving 3 of 4 over.
    df = games([60, 70, 80, 10, 999])
    leg = legs_for(df)
    leg = leg[(leg.week == 5) & (leg.line_pct == 100)].iloc[0]
    # last5 prior = 60,70,80,10 -> median 65 -> line 65.5; over: 70, 80 -> 2 of 4
    assert leg.line == 65.5
    assert leg.n_prior_season == 4 and leg.hits_prior_season == 2
    assert leg.jeffreys == (2 + 0.5) / (4 + 1)
    assert leg.plain == 0.5


def test_abstains_under_3_season_games():
    last_season = games([50, 50, 50, 50, 50], season=2022)
    this_season = games([50, 50, 50], season=2023)
    legs = legs_for(pd.concat([last_season, this_season]))
    assert set(legs.week) == set()  # weeks 1-3 have 0, 1, 2 same-season games


def test_week_4_with_3_season_games_has_legs():
    legs = legs_for(games([50, 40, 60, 55]))
    assert set(legs.week) == {4}
    assert set(legs.line_pct) == {80, 100, 120}


def test_future_and_current_games_do_not_change_estimate():
    base = games([30, 60, 45, 80, 20, 55, 70])
    cols = ["line", "n_prior_season", "hits_prior_season", "jeffreys", "plain"]
    before = legs_for(base).set_index(["game_id", "line_pct"])[cols]
    for i in range(len(base)):
        mutated = base.copy()
        mutated.loc[i:, STATS] = 9999.0
        after = legs_for(mutated).set_index(["game_id", "line_pct"])[cols]
        gid = base.loc[i, "game_id"]
        if gid in before.index.get_level_values(0):
            pd.testing.assert_frame_equal(after.loc[gid], before.loc[gid])


def test_line_floor_skips_tiny_lines():
    rec = legs_for(games([1, 1, 1, 1], stat="receptions"), market="receptions")
    assert list(rec.line) == [1.5]  # 0.5 (80%) below floor, 120% duplicates 1.5
    assert legs_for(games([0, 0, 0, 0], stat="receptions"), market="receptions").empty


def test_position_limits_markets():
    qb = games([250, 260, 270, 280], position="QB", stat="passing_yards", other=20.0)
    legs = build_legs(qb, seasons=[2023])
    assert set(legs.market) == {"passing_yards", "rushing_yards"}


def test_hit_is_strictly_over():
    legs = legs_for(games([47, 47, 48, 48]))  # median 47.5 -> line 47.5 at 100%
    leg = legs[legs.line_pct == 100].iloc[0]
    assert leg.line == 47.5 and leg.actual == 48 and leg.hit == 1
    assert (legs.actual != legs.line).all()


# ---------- Step 2a redo ----------
from props.baseline import drop_zero_snap_games, pulled_estimate  # noqa: E402


def test_zero_snap_game_gives_no_leg_and_no_history():
    df = games([50, 0, 40, 60, 55])
    df["offense_snaps"] = [40, 0, 40, 40, 40]  # week 2: returner-only game
    kept, dropped = drop_zero_snap_games(df)
    assert dropped == 1
    legs = legs_for(kept)
    assert 2 not in set(legs.week)
    leg = legs[(legs.week == 5) & (legs.line_pct == 100)].iloc[0]
    assert leg.n_prior_season == 3  # weeks 1, 3, 4 only
    assert leg.line == 50.5  # median of 50, 40, 60


def test_missing_snap_value_kept():
    df = games([50, 40, 60, 55])
    df["offense_snaps"] = [40, np.nan, 40, 40]
    kept, dropped = drop_zero_snap_games(df)
    assert dropped == 0 and len(kept) == 4


def test_k1_equals_jeffreys():
    assert pulled_estimate(3, 4, 1) == (3 + 0.5) / (4 + 1)


def test_larger_k_pulls_toward_half():
    a, b = pulled_estimate(4, 5, 1), pulled_estimate(4, 5, 10)
    assert 0.5 < b < a
    assert pulled_estimate(1, 5, 10) > pulled_estimate(1, 5, 1)
