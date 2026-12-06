import json

import pandas as pd
import pytest

from props.live_odds import BudgetStop, capture, due_window, missed_windows, next_capture_at, windows

KEY = "SECRETKEY123"


def sched(rows):
    base = dict(season=2026, game_type="REG", week=13)
    return pd.DataFrame([dict(base, **r) for r in rows])


SCHED = sched([
    dict(game_id="2026_13_KC_DEN", gameday="2026-12-06", gametime="13:00", away_team="KC", home_team="DEN"),
    dict(game_id="2026_13_LA_SF", gameday="2026-12-06", gametime="16:05", away_team="LA", home_team="SF"),
    dict(game_id="2026_13_NYG_DAL", gameday="2026-12-06", gametime="16:25", away_team="NYG", home_team="DAL"),
    dict(game_id="2026_13_BUF_NE", gameday="2026-12-07", gametime="20:15", away_team="BUF", home_team="NE"),
])


def test_sunday_4pm_merged():
    w = windows(SCHED).set_index("window_id")
    assert list(w.index) == ["2026-12-06_1300", "2026-12-06_1605", "2026-12-07_2015"]
    assert w.loc["2026-12-06_1605", "game_ids"] == ["2026_13_LA_SF", "2026_13_NYG_DAL"]
    assert w.loc["2026-12-06_1300", "kickoff_utc"] == pd.Timestamp("2026-12-06T18:00Z")


def at(s):
    return pd.Timestamp(s, tz="UTC")


def test_due_only_75_to_120_min():
    w = windows(SCHED)
    assert due_window(w, at("2026-12-06T15:59"), set()) is None      # 121 min before
    assert due_window(w, at("2026-12-06T16:30"), set()).window_id == "2026-12-06_1300"
    assert due_window(w, at("2026-12-06T16:46"), set()) is None      # 74 min before


def test_already_captured_not_due():
    w = windows(SCHED)
    assert due_window(w, at("2026-12-06T16:30"), {"2026_13_KC_DEN"}) is None


def test_missed_window_reported_not_backfilled():
    w = windows(SCHED)
    missed = missed_windows(w, at("2026-12-06T19:00"), set())
    assert list(missed.window_id) == ["2026-12-06_1300"]


class Resp:
    def __init__(self, body, used, last=0, status=200):
        self._body, self.status_code = body, status
        self.headers = {} if used is None else {"x-requests-used": str(used), "x-requests-last": str(last),
                                                  "x-requests-remaining": str(500 - used)}

    def json(self):
        return self._body

    def raise_for_status(self):
        if self.status_code != 200:
            raise RuntimeError(self.status_code)


EVENTS = [{"id": "e1", "home_team": "Denver Broncos", "away_team": "Kansas City Chiefs",
           "commence_time": "2026-12-06T18:00:00Z"},
          {"id": "e9", "home_team": "Seattle Seahawks", "away_team": "Arizona Cardinals",
           "commence_time": "2026-12-06T18:00:00Z"}]
ODDS = {"id": "e1", "bookmakers": [{"key": "fanduel", "markets": []}]}


def fake_get(used_start=10, events=EVENTS, header=True):
    state = {"used": used_start, "calls": []}

    def get(url, params=None, timeout=None):
        state["calls"].append((url, dict(params or {})))
        if url.endswith("/events"):
            return Resp(events, state["used"] if header else None)
        cost = len(params["markets"].split(","))
        state["used"] += cost
        body = ODDS if "/events/" in url else [{"id": "e1", "bookmakers": []}]
        return Resp(body, state["used"] if header else None, cost)
    return get, state


def window0():
    return windows(SCHED).iloc[0]


def test_event_maps_to_game_by_teams_and_date(tmp_path):
    get, state = fake_get()
    out = capture(window0(), SCHED, KEY, get, tmp_path)
    assert out["captured"] == ["2026_13_KC_DEN"]
    saved = json.loads((tmp_path / "odds/2026-12-06_1300/2026_13_KC_DEN.json").read_text())
    assert saved["id"] == "e1"
    assert (tmp_path / "odds/2026-12-06_1300/totals_spreads.json").exists()


def test_unmapped_event_logged(tmp_path):
    get, _ = fake_get(events=[EVENTS[1]])
    out = capture(window0(), SCHED, KEY, get, tmp_path)
    assert out["captured"] == [] and out["unmapped_games"] == ["2026_13_KC_DEN"]


def test_budget_stop_before_passing_400(tmp_path):
    get, state = fake_get(used_start=398)
    out = capture(window0(), SCHED, KEY, get, tmp_path)
    assert out["budget_stop"] is True and out["captured"] == []
    assert all(u.endswith("/events") for u, _ in state["calls"])  # no paid call made


def test_missing_credit_header_stops(tmp_path):
    get, state = fake_get(header=False)
    out = capture(window0(), SCHED, KEY, get, tmp_path)
    assert out["budget_stop"] is True and out["complete"] is True
    assert all(u.endswith("/events") for u, _ in state["calls"])  # no paid call without a credit count


def test_missing_header_on_paid_call_stops_and_records(tmp_path):
    get, state = fake_get()
    def flaky(url, params=None, timeout=None):
        r = get(url, params, timeout)
        if "/events/" in url:
            r.headers = {}
        return r
    out = capture(window0(), SCHED, KEY, flaky, tmp_path)
    assert out["budget_stop"] is True and out["complete"] is True and out["captured"] == ["2026_13_KC_DEN"]


EV4 = EVENTS + [{"id": "e2", "home_team": "San Francisco 49ers", "away_team": "Los Angeles Rams",
                 "commence_time": "2026-12-06T21:05:00Z"},
                {"id": "e3", "home_team": "Dallas Cowboys", "away_team": "New York Giants",
                 "commence_time": "2026-12-06T21:25:00Z"}]


def test_crash_midway_records_progress_and_retry_pays_only_missing(tmp_path):
    get, state = fake_get(events=EV4)
    def crash_second(url, params=None, timeout=None):
        if "/events/e3/" in url:
            raise ConnectionError("network down")
        return get(url, params, timeout)
    w4 = windows(SCHED).iloc[1]
    out = capture(w4, SCHED, KEY, crash_second, tmp_path)
    assert out["captured"] == ["2026_13_LA_SF"] and out["complete"] is False and out["error"] == "ConnectionError"
    state["calls"].clear()
    again = capture(w4, SCHED, KEY, get, tmp_path, skip=set(out["captured"]))
    paid = [u for u, _ in state["calls"] if not u.endswith("/events")]
    assert again["captured"] == ["2026_13_NYG_DAL"] and again["complete"] is True
    assert not any("/events/e2/" in u for u in paid)


def test_credits_logged_and_no_key_saved(tmp_path):
    get, _ = fake_get()
    capture(window0(), SCHED, KEY, get, tmp_path)
    log = [json.loads(x) for x in (tmp_path / "credits.jsonl").read_text().splitlines()]
    assert [r["cost"] for r in log] == [0, 3, 2] and log[-1]["used"] == 15
    for f in tmp_path.rglob("*"):
        if f.is_file():
            assert KEY not in f.read_text()


def test_partly_captured_window_still_due():
    w = windows(SCHED)
    assert due_window(w, at("2026-12-06T19:30"), {"2026_13_LA_SF"}).window_id == "2026-12-06_1605"
    assert due_window(w, at("2026-12-06T19:30"), {"2026_13_LA_SF", "2026_13_NYG_DAL"}) is None


# 2026-12-06 bug: GitHub's scheduler dropped every capture run in the 1pm band. A run that starts
# early must be able to wait for the band itself, so we need the next capture time (target: 90 min before).
def test_next_capture_is_90_min_before_next_open_window():
    w = windows(SCHED)
    assert next_capture_at(w, at("2026-12-06T12:00"), set()) == at("2026-12-06T16:30")
    assert next_capture_at(w, at("2026-12-06T12:00"), {"2026_13_KC_DEN"}) == at("2026-12-06T19:35")


def test_next_capture_is_now_when_inside_the_band_past_target():
    w = windows(SCHED)
    assert next_capture_at(w, at("2026-12-06T16:40"), set()) == at("2026-12-06T16:40")


def test_next_capture_skips_a_window_whose_band_has_closed():
    w = windows(SCHED)
    assert next_capture_at(w, at("2026-12-06T16:50"), set()) == at("2026-12-06T19:35")    # 1pm band shut


def test_no_next_capture_after_last_window():
    w = windows(SCHED)
    assert next_capture_at(w, at("2026-12-08T03:00"), set()) is None
