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


def test_old_cut_is_by_date_oct_9_2026():
    """Old audit pulled data on Oct 9, 2026: only games played by then count (not 'week 5')."""
    players, schedule = fixtures()
    extra_s = pd.DataFrame([sched_row(2026, 5, "h5", "2026-10-08", "AAA", "BBB"),
                            sched_row(2026, 5, "h5b", "2026-10-11", "CCC", "DDD")])
    early = players.iloc[[0, 1]].copy()
    early["season"], early["week"], early["game_id"] = 2026, 5, "h5"
    late = early.copy()
    late["game_id"], late["team"], late["opponent_team"] = "h5b", "CCC", "DDD"
    counts = old_cut_counts(pd.concat([players, early, late]), pd.concat([schedule, extra_s]))
    assert counts == {"regular_season_rows": 8, "completed_games": 4}


# ---------- Task 3: usage, lags, leakage ----------
from props.player_games import LAG_STATS, add_lagged_features, add_snaps  # noqa: E402


def pg_rows(spec):
    """spec: list of (player, season, week, gameday, value). All LAG_STATS set to value."""
    rows = []
    for pid, season, week, day, v in spec:
        r = dict(player_id=pid, season=season, week=week, gameday=day, game_id=f"{season}_{week}_{pid}")
        r.update({s: v for s in LAG_STATS})
        rows.append(r)
    return pd.DataFrame(rows)


def test_lagging_prevents_current_yards_leakage():
    pg, _ = attach_games(*fixtures())
    for s in LAG_STATS:
        if s not in pg:
            pg[s] = 1.0
    out = add_lagged_features(pg)
    p1 = out[out.player_id == "p1"].sort_values("week")
    assert pd.isna(p1.iloc[0]["prior5_receiving_yards"])
    assert p1.iloc[1]["prior5_receiving_yards"] == 20
    assert p1.iloc[2]["prior5_receiving_yards"] == 35
    assert p1.iloc[2]["prior5_targets"] == 1.5


def test_first_game_has_no_history():
    out = add_lagged_features(pg_rows([("a", 2022, 1, "2022-09-11", 10)]))
    assert out.iloc[0]["prior_games"] == 0
    assert all(pd.isna(out.iloc[0][f"prior5_{s}"]) for s in LAG_STATS)


def test_week_w_features_ignore_week_w_and_later():
    spec = []
    for pid in ["a", "b", "c"]:
        for season, start in [(2022, "2022-09-"), (2023, "2023-09-")]:
            for week, day in [(1, "10"), (2, "17"), (4, "29")]:
                spec.append((pid, season, week, start + day, float(hash((pid, season, week)) % 100)))
    pg = pg_rows(spec)
    feats = [c for c in add_lagged_features(pg).columns if c.startswith("prior")]
    base = add_lagged_features(pg).set_index("game_id")[feats]
    for _, row in pg.iterrows():
        mutated = pg.copy()
        later = mutated["gameday"] >= row["gameday"]
        mutated.loc[later, LAG_STATS] = 9999.0
        after = add_lagged_features(mutated).set_index("game_id")[feats]
        pd.testing.assert_series_equal(after.loc[row["game_id"]], base.loc[row["game_id"]])


def test_missing_stat_stays_missing():
    pg = pg_rows([("a", 2022, 1, "2022-09-11", np.nan), ("a", 2022, 2, "2022-09-18", 5.0)])
    out = add_lagged_features(pg)
    assert pd.isna(out.iloc[1]["prior5_receiving_yards"])


def test_bye_week_lag_uses_previous_played_game():
    pg = pg_rows([("a", 2022, 1, "2022-09-11", 40.0), ("a", 2022, 3, "2022-09-25", 70.0)])
    out = add_lagged_features(pg)
    assert out.iloc[1]["prior5_receiving_yards"] == 40.0
    assert out.iloc[1]["prior_games"] == 1


def test_unmatched_snap_rows_counted():
    pg = pd.DataFrame([dict(player_id="g1", game_id="G"), dict(player_id="g2", game_id="G")])
    snaps = pd.DataFrame([dict(game_id="G", pfr_player_id="P1", offense_snaps=50, offense_pct=0.8),
                          dict(game_id="G", pfr_player_id="PX", offense_snaps=3, offense_pct=0.05)])
    ids = pd.DataFrame([dict(gsis_id="g1", pfr_id="P1"), dict(gsis_id="g2", pfr_id=None)])
    out, report = add_snaps(pg, snaps, ids)
    assert report["snap_rows_unmatched"] == 1
    assert report["player_games_without_snaps"] == 1
    assert out.set_index("player_id").loc["g1", "offense_pct"] == 0.8
    assert pd.isna(out.set_index("player_id").loc["g2", "offense_pct"])


def test_game_id_conflict_found_with_gappy_index():
    players, schedule = fixtures()
    post = players.iloc[[0]].assign(season_type="POST")
    players = pd.concat([post, post, post, players], ignore_index=True)  # REG rows get labels 3..8
    players.loc[3, "game_id"] = "WRONG"
    _, report = attach_games(players, schedule)
    assert report["source_game_id_conflicts"] == 1


# ---------- Step 2a Task 1: played-but-no-stats zero rows ----------
from props.player_games import add_played_zero_rows  # noqa: E402


def zero_fixture(offense_snaps=12, pfr_link="P9"):
    players, schedule = fixtures()
    pg, _ = attach_games(players, schedule)
    snaps = pd.DataFrame([dict(game_id="g1", game_type="REG", season=2022, week=1, pfr_player_id="P9",
                               player="Backup Guy", position="WR", team="AAA", opponent="BBB",
                               offense_snaps=offense_snaps, offense_pct=0.2),
                          dict(game_id="g1", game_type="REG", season=2022, week=1, pfr_player_id="P1",
                               player="P1", position="WR", team="AAA", opponent="BBB",
                               offense_snaps=50, offense_pct=0.8)])
    ids = pd.DataFrame([dict(gsis_id="p9", pfr_id=pfr_link), dict(gsis_id="p1", pfr_id="P1")])
    return pg, snaps, ids, schedule


def test_played_without_stats_becomes_zero_row():
    pg, snaps, ids, schedule = zero_fixture()
    out, report = add_played_zero_rows(pg, snaps, ids, schedule)
    added = out[out.zero_stat_added]
    assert report["zero_rows_added"] == 1 and len(added) == 1
    row = added.iloc[0]
    assert row.player_id == "p9" and row.receiving_yards == 0 and row.receptions == 0
    assert row.offense_snaps == 12 and row.is_home == True and row.opponent_team == "BBB"  # noqa: E712
    assert row.gameday == "2022-09-11" and row.total_line == 44.5
    assert not out[~out.zero_stat_added].empty


def test_no_snaps_means_no_row():
    pg, snaps, ids, schedule = zero_fixture(offense_snaps=0)
    out, report = add_played_zero_rows(pg, snaps, ids, schedule)
    assert report["zero_rows_added"] == 0 and len(out) == len(pg)


def test_unlinked_snap_row_counted_not_added():
    pg, snaps, ids, schedule = zero_fixture(pfr_link=None)
    out, report = add_played_zero_rows(pg, snaps, ids, schedule)
    assert report["skipped_no_id_link"] == 1 and report["zero_rows_added"] == 0


def test_existing_stat_row_untouched():
    pg, snaps, ids, schedule = zero_fixture()
    out, _ = add_played_zero_rows(pg, snaps, ids, schedule)
    assert out.duplicated(["game_id", "player_id"]).sum() == 0
    assert out[(out.player_id == "p1") & (out.game_id == "g1")].receiving_yards.iloc[0] == 20
