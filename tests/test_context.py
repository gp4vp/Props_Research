import numpy as np
import pandas as pd

from props.context import BLOCKS, add_context

STATS = ["passing_yards", "rushing_yards", "receiving_yards", "receptions", "carries", "target_share",
         "offense_pct"]


def day(week):
    return (pd.Timestamp("2023-09-10") + pd.Timedelta(days=7 * (week - 1))).strftime("%Y-%m-%d")


def row(pid, week, team="AAA", opp="BBB", home=True, position="RB", **stats):
    r = dict(season=2023, week=week, game_id=f"g{week}", gameday=day(week), player_id=pid, position=position,
             team=team, opponent_team=opp, is_home=home, spread_line=3.0, total_line=44.5, roof="outdoors",
             wind=8.0)
    r.update({s: 0.0 for s in STATS})
    r.update(stats)
    return r


def schedule(weeks):
    return pd.DataFrame([dict(season=2023, week=w, game_type="REG", game_id=f"g{w}", gameday=day(w),
                              gametime="13:00", home_team="AAA", away_team="BBB") for w in weeks])


def leg(pid, week, market="rushing_yards", position="RB"):
    return dict(season=2023, week=week, game_id=f"g{week}", gameday=day(week), player_id=pid,
                market=market, position=position)


NO_INJ = pd.DataFrame(columns=["season", "week", "game_type", "team", "gsis_id", "report_status",
                               "date_modified"])


def ctx(legs, pg, injuries=NO_INJ, weeks=range(1, 8)):
    return add_context(pd.DataFrame(legs), pd.DataFrame(pg), injuries, schedule(weeks))


def test_blocks_order_and_features():
    assert list(BLOCKS) == ["a_game", "b_role", "c_opponent", "d_weather", "e_injuries"]
    assert BLOCKS["a_game"] == ["total_line", "team_spread"]


def test_team_spread_sign():
    pg = [row("a", 1), row("b", 1, team="BBB", opp="AAA", home=False)]
    out = ctx([leg("a", 1), leg("b", 1)], pg).set_index("player_id")
    assert out.loc["a", "team_spread"] == 3.0 and out.loc["b", "team_spread"] == -3.0


def test_carry_share_uses_only_earlier_games():
    pg = []
    for w in range(1, 7):
        pg += [row("a", w, carries=10.0 + w), row("b", w, carries=10.0)]
    base = ctx([leg("a", 5)], pg).iloc[0]
    assert np.isclose(base.prior5_carry_share, np.mean([(10 + w) / (20 + w) for w in range(1, 5)]))
    mutated = [dict(r, carries=9999.0) if r["week"] >= 5 else r for r in pg]
    assert ctx([leg("a", 5)], mutated).iloc[0].prior5_carry_share == base.prior5_carry_share


def test_opponent_allowed_uses_only_earlier_games():
    pg = []
    for w in range(1, 7):  # AAA's RB 'x' runs against BBB every week; 'a' is BBB's opponent too
        pg += [row("x", w, rushing_yards=10.0 * w), row("a", w, rushing_yards=5.0)]
    base = ctx([leg("a", 5)], pg).iloc[0]
    # BBB allowed to RBs in weeks 1-4: (10w + 5) summed per game, averaged
    assert np.isclose(base.opp_allowed_prior5, np.mean([10.0 * w + 5 for w in range(1, 5)]))
    mutated = [dict(r, rushing_yards=9999.0) if r["week"] >= 5 else r for r in pg]
    assert ctx([leg("a", 5)], mutated).iloc[0].opp_allowed_prior5 == base.opp_allowed_prior5


def test_dome_wind_zero_outdoor_missing_stays_missing():
    pg = [row("a", 1, roof="dome", wind=np.nan), row("a", 2, wind=np.nan), row("a", 3, wind=12.0)]
    out = ctx([leg("a", 1), leg("a", 2), leg("a", 3)], pg).set_index("week")
    assert out.loc[1, "wind_eff"] == 0 and out.loc[1, "indoor"] == 1
    assert pd.isna(out.loc[2, "wind_eff"]) and out.loc[2, "indoor"] == 0
    assert out.loc[3, "wind_eff"] == 12.0


def injuries(rows):
    return pd.DataFrame([dict(season=2023, game_type="REG", team="AAA", report_status="Out", **r) for r in rows])


def kick(week, hours_before):
    return (pd.Timestamp(f"{day(week)} 13:00", tz="America/New_York")
            - pd.Timedelta(hours=hours_before)).tz_convert("UTC")


def test_vacated_share_sums_out_teammates():
    pg = []
    for w in range(1, 4):
        pg += [row("a", w), row("t1", w, target_share=0.2), row("t2", w, target_share=0.1)]
    pg += [row("a", 4)]
    inj = injuries([dict(week=4, gsis_id="t1", date_modified=kick(4, 40)),
                    dict(week=4, gsis_id="t2", date_modified=kick(4, 40))])
    out = ctx([leg("a", 4, market="receptions")], pg, inj).iloc[0]
    assert np.isclose(out.vacated_target_share, 0.3)


def test_out_teammate_without_history_vacates_zero():
    pg = [row("a", w) for w in range(1, 5)]
    inj = injuries([dict(week=4, gsis_id="rookie", date_modified=kick(4, 40))])
    out = ctx([leg("a", 4)], pg, inj).iloc[0]
    assert out.vacated_target_share == 0 and out.vacated_carry_share == 0


def test_status_updated_after_kickoff_does_not_count():
    pg = []
    for w in range(1, 4):
        pg += [row("a", w), row("t1", w, target_share=0.2)]
    pg += [row("a", 4)]
    inj = injuries([dict(week=4, gsis_id="t1", date_modified=kick(4, -2))])  # stamped 2h after kickoff
    out = ctx([leg("a", 4)], pg, inj).iloc[0]
    assert out.vacated_target_share == 0


def test_season_without_timestamps_is_missing_not_zero():
    pg = []
    for w in range(1, 4):
        pg += [row("a", w), row("t1", w, target_share=0.2)]
    pg += [row("a", 4)]
    inj = injuries([dict(week=4, gsis_id="t1", date_modified=pd.NaT)])
    out = ctx([leg("a", 4)], pg, inj).iloc[0]
    assert pd.isna(out.vacated_target_share) and pd.isna(out.vacated_carry_share)


def test_vacated_share_not_multiplied_by_number_of_legs():
    pg = []
    for w in range(1, 4):
        pg += [row("a", w), row("t1", w, target_share=0.2)]
    pg += [row("a", 4)]
    inj = injuries([dict(week=4, gsis_id="t1", date_modified=kick(4, 40))])
    legs = [dict(leg("a", 4, market=m), line_pct=p) for m in ("receptions", "receiving_yards") for p in (80, 100, 120)]
    out = ctx(legs, pg, inj)
    assert len(out) == 6
    assert np.allclose(out.vacated_target_share, 0.2)
