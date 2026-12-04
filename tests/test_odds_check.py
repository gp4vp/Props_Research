import json

import pytest

from props.odds_check import BudgetStop, check_fanduel_props

KEY = "secret-test-key-123"


class FakeResp:
    def __init__(self, payload, used):
        self._payload = payload
        self.headers = {"x-requests-used": str(used), "x-requests-remaining": str(500 - used)}
        self.status_code = 200

    def json(self):
        return self._payload

    def raise_for_status(self):
        pass


EVENTS = [{"id": "ev1", "home_team": "A", "away_team": "B", "commence_time": "2026-12-06T18:00:00Z"}]
ODDS = {
    "id": "ev1",
    "bookmakers": [
        {
            "key": "fanduel",
            "markets": [
                {
                    "key": "player_reception_yds",
                    "outcomes": [
                        {"name": "Over", "description": "Player X", "price": -115, "point": 55.5},
                        {"name": "Under", "description": "Player X", "price": -105, "point": 55.5},
                    ],
                }
            ],
        }
    ],
}


def make_get(used_before=10):
    calls = []

    def get(url, params=None, timeout=None):
        calls.append(url)
        if url.endswith("/events"):
            return FakeResp(EVENTS, used_before)
        return FakeResp(ODDS, used_before + 1)

    return get, calls


def test_result_never_contains_key():
    get, _ = make_get()
    result = check_fanduel_props(KEY, get=get)
    assert KEY not in json.dumps(result)


def test_refuses_when_credits_used_at_450():
    get, calls = make_get(used_before=450)
    with pytest.raises(BudgetStop):
        check_fanduel_props(KEY, get=get)
    assert all(u.endswith("/events") for u in calls)


def test_reports_fanduel_present():
    get, _ = make_get()
    result = check_fanduel_props(KEY, get=get)
    assert result["fanduel_present"] is True
    assert result["outcomes"] == 2
    assert result["markets_returned"] == ["player_reception_yds"]
    assert result["credits_used"] == 11


def test_http_error_message_hides_key():
    import requests

    class Bad(FakeResp):
        status_code = 401

        def raise_for_status(self):
            raise requests.HTTPError(f"401 for url: https://x/events?apiKey={KEY}")

    def get(url, params=None, timeout=None):
        return Bad([], 0)

    with pytest.raises(RuntimeError) as err:
        check_fanduel_props(KEY, get=get)
    assert KEY not in str(err.value)
    assert err.value.__cause__ is None and err.value.__suppress_context__


def test_skips_games_already_started():
    past = {"id": "old", "home_team": "C", "away_team": "D", "commence_time": "2020-01-01T00:00:00Z"}
    calls = []

    def get(url, params=None, timeout=None):
        calls.append(url)
        if url.endswith("/events"):
            return FakeResp([past] + EVENTS, 10)
        return FakeResp(ODDS, 11)

    check_fanduel_props(KEY, get=get)
    assert "/events/ev1/odds" in calls[-1]


def test_missing_credit_header_stops():
    class NoHeader(FakeResp):
        def __init__(self, payload):
            super().__init__(payload, 0)
            self.headers = {}

    calls = []

    def get(url, params=None, timeout=None):
        calls.append(url)
        return NoHeader(EVENTS)

    with pytest.raises(BudgetStop):
        check_fanduel_props(KEY, get=get)
    assert len(calls) == 1
