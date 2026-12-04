import pandas as pd

from props.stadiums import build_stadium_table


def test_roof_change_is_kept():
    s = pd.DataFrame([
        dict(season=2022, stadium_id="X1", stadium="Old Name", roof="outdoors", home_team="AAA", gameday="2022-09-11"),
        dict(season=2024, stadium_id="X1", stadium="New Name", roof="dome", home_team="AAA", gameday="2024-09-08"),
        dict(season=2024, stadium_id="Y1", stadium="Other", roof=None, home_team="BBB", gameday="2024-09-08"),
    ])
    t = build_stadium_table(s).set_index("stadium_id")
    assert t.loc["X1", "roof_latest"] == "dome"
    assert t.loc["X1", "roof_values"] == "dome|outdoors"
    assert t.loc["X1", "stadium"] == "New Name"
    assert (t.loc["X1", "first_season"], t.loc["X1", "last_season"]) == (2022, 2024)
    assert pd.isna(t.loc["Y1", "roof_latest"])
