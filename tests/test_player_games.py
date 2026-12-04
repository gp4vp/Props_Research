import numpy as np
import pandas as pd

from props.player_games import attach_games, old_cut_counts


def sched_row(season, week, gid, day, home, away, home_score=20.0):
    return dict(season=season, week=week, game_id=gid, gameday=day, home_team=home, away_team=away,
                game_type="REG", home_score=home_score, away_score=home_score, spread_line=-3.0,
                total_line=44.5, roof="outdoors", surface="grass", temp=60.0, wind=5.0,
                stadium_id="S1", stadium="Field")


def fixtures():
    """Ported from the old audit's test fixtures: 2 WRs, 3 weeks."""
    schedule = pd.DataFrame([
        sched_row(2022, 1, "g1", "2022-09-11", "AAA", "BBB"),
        sched_row(2022, 2, "g2", "2022-09-18", "BBB", "AAA"),
        sched_row(2022, 3, "g3", "2022-09-25", "AAA", "BBB"),
    ])
    rows = []
    for w, a, b in [(1, 20, 70), (2, 50, 80), (3, 100, 90)]:
        gid = f"g{w}"
        rows.append(dict(player_id="p1", player_display_name="P1", season=2022, week=w, season_type="REG",
                         game_id=gid, team="AAA", opponent_team="BBB", position="WR",
                         receiving_yards=a, targets=w))
        rows.append(dict(player_id="p2", player_display_name="P2", season=2022, week=w, season_type="REG",
                         game_id=gid, team="BBB", opponent_team="AAA", position="WR",
                         receiving_yards=b, targets=w + 1))
    return pd.DataFrame(rows), schedule


def test_unknown_schedule_counted():
    players, schedule = fixtures()
    players.loc[0, "opponent_team"] = "NOPE"
    pg, report = attach_games(players, schedule)
    assert report["unmatched_rows"] == 1
    assert len(pg) == 5


def test_duplicate_removed_and_counted():
    players, schedule = fixtures()
    players = pd.concat([players, players.iloc[[0]]], ignore_index=True)
    pg, report = attach_games(players, schedule)
    assert report["duplicate_player_game_rows_removed"] == 2
    assert len(pg) == 5


def test_future_game_excluded():
    players, schedule = fixtures()
    schedule.loc[2, "home_score"] = np.nan
    pg, report = attach_games(players, schedule)
    assert "g3" not in set(pg["game_id"])
    assert len(pg) == 4


def test_postseason_rows_ignored():
    players, schedule = fixtures()
    players.loc[0, "season_type"] = "POST"
    _, report = attach_games(players, schedule)
    assert report["player_rows_reg"] == 5


def test_game_context_attached():
    players, schedule = fixtures()
    pg, _ = attach_games(players, schedule)
    row = pg[(pg.player_id == "p1") & (pg.week == 1)].iloc[0]
    assert row["is_home"] == True  # noqa: E712
    assert row["total_line"] == 44.5
    assert row["roof"] == "outdoors"


def test_old_cut_filters_2026_week_6_plus():
    players, schedule = fixtures()
    extra_s = pd.DataFrame([sched_row(2026, 5, "h5", "2026-10-08", "AAA", "BBB"),
                            sched_row(2026, 6, "h6", "2026-10-15", "AAA", "BBB")])
    extra_p = players.iloc[[0, 1]].copy()
    extra_p["season"], extra_p["week"], extra_p["game_id"] = 2026, 5, "h5"
    late = extra_p.copy()
    late["week"], late["game_id"] = 6, "h6"
    counts = old_cut_counts(pd.concat([players, extra_p, late]), pd.concat([schedule, extra_s]))
    assert counts == {"regular_season_rows": 8, "completed_games": 4}
