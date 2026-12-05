import pandas as pd

from props.live_picks import append_log, build_picks, email_legs, favorites_live, latest_rosters

WEEK = 5
GID = "2026_05_AAA_BBB"
SCHED = pd.DataFrame([dict(season=2026, game_type="REG", week=WEEK, game_id=GID, gameday="2026-10-08",
                           gametime="13:00", away_team="AAA", home_team="BBB")])
WINDOW = pd.Series({"window_id": "2026-10-08_1300", "week": WEEK, "game_ids": [GID]})


def day(w):
    return (pd.Timestamp("2026-09-10") + pd.Timedelta(days=7 * (w - 1))).strftime("%Y-%m-%d")


def pg_rows(pid, stat, values, team="AAA", pos="WR"):
    rows = []
    for i, v in enumerate(values):
        w = i + 1
        r = dict(season=2026, week=w, game_id=f"2026_{w:02d}_{team}", gameday=day(w), player_id=pid, position=pos,
                 team=team, passing_yards=0.0, rushing_yards=0.0, receiving_yards=0.0, carries=1.0,
                 target_share=0.1, offense_pct=0.5, offense_snaps=40.0)
        r[stat] = v
        rows.append(r)
    return rows


def roster(week, players):
    return pd.DataFrame([dict(season=2026, week=week, team=t, gsis_id=pid, full_name=name,
                              football_name=name.split()[0], last_name=name.split()[1], position=pos)
                         for pid, name, t, pos in players])


def response(outcomes):
    markets = {}
    for k, n, side, price, pt in outcomes:
        markets.setdefault(k, []).append({"name": side, "description": n, "price": price, "point": pt})
    return {GID: {"bookmakers": [{"key": "fanduel",
                                  "markets": [{"key": k, "outcomes": v} for k, v in markets.items()]}]}}


def two_sided(market, name, line, over=-110, under=-110):
    return [(market, name, "Over", over, line), (market, name, "Under", under, line)]


PLAYERS = [("p1", "Al One", "AAA", "WR"), ("p2", "Bo Two", "BBB", "WR"), ("p3", "Cy Three", "AAA", "WR"),
           ("p4", "Di Four", "BBB", "WR")]
PG = pd.DataFrame(pg_rows("p1", "receiving_yards", [90, 95, 99, 100])       # always over 50.5 -> v1 Over
                  + pg_rows("p2", "receiving_yards", [10, 12, 9, 11], team="BBB")  # always under -> Under
                  + pg_rows("p3", "receiving_yards", [60, 40, 55, 45])      # coin flip -> no v1 pick
                  + pg_rows("p4", "receiving_yards", [60, 40, 55, 45], team="BBB"))
RESP = response(two_sided("player_reception_yds", "Al One", 50.5) + two_sided("player_reception_yds", "Bo Two", 50.5)
                + two_sided("player_reception_yds", "Cy Three", 50.5, over=-105, under=-115)
                + two_sided("player_reception_yds", "Di Four", 50.5))


def picks():
    return build_picks(WINDOW, RESP, PG, roster(4, PLAYERS), SCHED, model={})


def test_four_strategies_same_n():
    p = picks()
    counts = p.groupby("strategy").size().to_dict()
    assert counts["v1"] == 2 and set(counts) == {"v1", "v0_candidate", "linesmate", "favorites"}
    assert all(c == 2 for c in counts.values())
    assert {"price", "our_chance", "implied", "edge"} <= set(p.columns)


def test_roster_falls_back_to_earlier_week():
    r = pd.concat([roster(3, PLAYERS), roster(4, PLAYERS[:1])])
    got = latest_rosters(r, WEEK)
    assert set(got["week"]) == {WEEK} and list(got["gsis_id"]) == ["p1"]  # latest week <= 5 is week 4 only


def test_one_leg_per_player_per_window():
    resp = response(two_sided("player_reception_yds", "Al One", 50.5) + two_sided("player_rush_yds", "Al One", 0.5))
    pg = PG.assign(rushing_yards=5.0)
    rb = [("p1", "Al One", "AAA", "RB")] + PLAYERS[1:]
    p = build_picks(WINDOW, resp, pg, roster(4, rb), SCHED, model={})
    assert len(p[p.strategy == "v1"]) == 1
    assert (p.groupby(["strategy", "player_id"]).size() == 1).all()


def test_favorites_tie_goes_under():
    c = pd.DataFrame([dict(player_id="a", name="a", game_id=GID, market="receiving_yards", line=50.5,
                           over_price=-113, under_price=-113, p_over_implied=.5, p_under_implied=.5, gameday="x")])
    assert favorites_live(c, 1).iloc[0].side == "Under"


def test_nothing_qualified_gives_empty():
    resp = response(two_sided("player_reception_yds", "Cy Three", 50.5))
    assert build_picks(WINDOW, resp, PG, roster(4, PLAYERS), SCHED, model={}).empty


def test_append_is_idempotent(tmp_path):
    path = tmp_path / "picks.csv"
    append_log(picks(), path)
    append_log(picks(), path)
    assert len(pd.read_csv(path)) == len(picks())


def leg(pid, game, team, side, value, market="receiving_yards"):
    return dict(player_id=pid, name=pid, game_id=game, team=team, side=side, value=value, market=market, line=50.5,
                price=-110, our_chance=.6, implied=.5, n_prior=5, hits_prior=4)


def test_parlay_different_games_no_opposing_legs():
    v1 = pd.DataFrame([leg("a", "g1", "T1", "Over", .20), leg("b", "g1", "T1", "Under", .15),
                       leg("c", "g2", "T3", "Over", .10), leg("d", "g3", "T5", "Over", .06)])
    legs, parlay = email_legs(v1)
    assert list(legs.player_id) == ["a", "b", "c", "d"]
    assert list(parlay.player_id) == ["a", "c", "d"]


def test_same_game_parlay_never_opposing():
    v1 = pd.DataFrame([leg("a", "g1", "T1", "Over", .20), leg("b", "g1", "T1", "Under", .15)])
    legs, parlay = email_legs(v1)
    assert len(legs) == 2 and parlay is None


def test_reason_line():
    v1 = pd.DataFrame([leg("a", "g1", "T1", "Over", .20)])
    legs, _ = email_legs(v1)
    assert legs.iloc[0].reason == "Went over 50.5 in 4 of 5 games this season; FanDuel implies 50%, we estimate 60%."
