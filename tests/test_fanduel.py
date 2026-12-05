import numpy as np
import pandas as pd

from props.fanduel import devig, fanduel_lines, match_names, normalise, timely_games

PLAN = {"games": [
    {"game_id": "2026_06_AAA_BBB", "decision_cutoff_utc": "2026-10-18T16:00:00Z", "week": 6,
     "home_team": "BBB", "away_team": "AAA"},
    {"game_id": "2026_06_HOU_JAX", "decision_cutoff_utc": "2026-10-18T12:30:00Z", "week": 6,
     "home_team": "JAX", "away_team": "HOU"},
]}
MANIFEST = [
    {"game_id": "2026_06_AAA_BBB", "receipt_utc": "2026-10-18T15:54:16Z", "http_status": 200,
     "raw_path": "data/phase1d2/raw/odds/2026_06_AAA_BBB/x/response.json"},
    {"game_id": "2026_06_HOU_JAX", "receipt_utc": "2026-10-18T12:30:53.074Z", "http_status": 200,
     "raw_path": "data/phase1d2/raw/odds/2026_06_HOU_JAX/y/response.json"},
]


def outcome(side, name, price, point):
    return {"name": side, "description": name, "price": price, "point": point}


def response(fanduel_outcomes, other=None):
    books = [{"key": "fanduel", "markets": [{"key": "player_reception_yds", "outcomes": fanduel_outcomes}]}]
    if other:
        books.append({"key": "draftkings", "markets": [{"key": "player_reception_yds", "outcomes": other}]})
    return {"id": "e", "bookmakers": books}


def test_late_game_excluded():
    games = timely_games(PLAN, MANIFEST)
    assert list(games) == ["2026_06_AAA_BBB"]


def test_devig_both_sides():
    assert np.allclose(devig(-110, -110), (0.5, 0.5))
    po, pu = devig(-150, 120)
    raw_o, raw_u = 150 / 250, 100 / 220
    assert np.isclose(po, raw_o / (raw_o + raw_u)) and np.isclose(po + pu, 1)


def test_one_sided_uses_raw_and_flags():
    lines = fanduel_lines({"g": response([outcome("Over", "A B", -120, 40.5)])})
    row = lines.iloc[0]
    assert row.one_sided and np.isclose(row.p_over_implied, 120 / 220) and pd.isna(row.p_under_implied)


def test_fanduel_only():
    lines = fanduel_lines({"g": response([outcome("Over", "A B", -110, 40.5), outcome("Under", "A B", -110, 40.5)],
                                         other=[outcome("Over", "C D", -110, 30.5),
                                                outcome("Under", "C D", -110, 30.5)])})
    assert list(lines.name) == ["A B"] and lines.iloc[0].market == "receiving_yards"
    assert not lines.iloc[0].one_sided


def roster(rows):
    return pd.DataFrame([dict(season=2026, week=6, **r) for r in rows])


GAMES = {"g": {"week": 6, "home_team": "BBB", "away_team": "AAA"}}


def test_normalise_suffix_and_punctuation():
    assert normalise("Marvin Harrison Jr.") == normalise("marvin harrison") == "marvin harrison"
    assert normalise("Amon-Ra St. Brown") == "amon ra st brown"


def test_exact_name_match_with_suffix():
    lines = pd.DataFrame([{"game_id": "g", "name": "Marvin Harrison Jr."}])
    r = roster([dict(team="AAA", gsis_id="p1", full_name="Marvin Harrison", football_name="Marvin",
                     last_name="Harrison", position="WR")])
    out, rep = match_names(lines, r, GAMES)
    assert out.iloc[0].player_id == "p1" and rep["matched"] == 1


def test_football_name_match():
    lines = pd.DataFrame([{"game_id": "g", "name": "Hollywood Brown"}])
    r = roster([dict(team="BBB", gsis_id="p2", full_name="Marquise Brown", football_name="Hollywood",
                     last_name="Brown", position="WR")])
    out, _ = match_names(lines, r, GAMES)
    assert out.iloc[0].player_id == "p2"


def test_ambiguous_name_dropped_and_counted():
    lines = pd.DataFrame([{"game_id": "g", "name": "Mike Williams"}])
    r = roster([dict(team="AAA", gsis_id="p1", full_name="Mike Williams", football_name="Mike",
                     last_name="Williams", position="WR"),
                dict(team="BBB", gsis_id="p9", full_name="Mike Williams", football_name="Mike",
                     last_name="Williams", position="WR")])
    out, rep = match_names(lines, r, GAMES)
    assert out.empty and rep["ambiguous"] == ["Mike Williams"]


def test_unmatched_counted_and_other_teams_ignored():
    lines = pd.DataFrame([{"game_id": "g", "name": "Nobody Here"}, {"game_id": "g", "name": "Other Team"}])
    r = roster([dict(team="ZZZ", gsis_id="p5", full_name="Other Team", football_name="Other",
                     last_name="Team", position="WR")])
    out, rep = match_names(lines, r, GAMES)
    assert out.empty and sorted(rep["unmatched"]) == ["Nobody Here", "Other Team"]
