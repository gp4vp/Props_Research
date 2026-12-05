import pandas as pd

from props.live_state import Ledger, is_weekly_day


def test_captured_games_and_pending_windows(tmp_path):
    led = Ledger(tmp_path)
    led.add("captures", {"window_id": "w1", "captured": ["g1", "g2"]})
    led.add("captures", {"window_id": "w2", "captured": ["g3"]})
    led.add("runs", {"window_id": "w2", "status": "emailed"})
    assert led.captured_games() == {"g1", "g2", "g3"}
    assert led.pending_windows() == ["w1"]          # captured, never emailed (e.g. a crash) -> finish it


def test_missed_logged_once(tmp_path):
    led = Ledger(tmp_path)
    assert led.mark_missed("w9") is True
    assert led.mark_missed("w9") is False
    assert [r["status"] for r in led.read("runs")] == ["missed"]


def test_weekly_sent_once_per_week(tmp_path):
    led = Ledger(tmp_path)
    tue = pd.Timestamp("2026-12-08T16:00Z")
    assert is_weekly_day(tue) and not is_weekly_day(pd.Timestamp("2026-12-07T16:00Z"))
    assert led.weekly_due(tue)
    led.add("runs", {"status": "weekly_sent", "week_key": led.week_key(tue)})
    assert not led.weekly_due(tue + pd.Timedelta(hours=2))


def test_settled_games_count_only_finished_attempts(tmp_path):
    led = Ledger(tmp_path)
    led.add("captures", {"window_id": "w1", "attempted": ["g1", "g2"], "captured": ["g1"], "complete": False})
    assert led.settled_games() == {"g1"}                      # crashed: g2 still to capture
    led.add("captures", {"window_id": "w1", "attempted": ["g2"], "captured": [], "complete": True})
    assert led.settled_games() == {"g1", "g2"}                # finished (g2 unmapped): settled, no retries


def test_error_status_does_not_count_as_done(tmp_path):
    led = Ledger(tmp_path)
    led.add("captures", {"window_id": "w1", "attempted": ["g1"], "captured": ["g1"], "complete": True})
    led.add("runs", {"window_id": "w1", "status": "error", "error": "HTTPError"})
    assert led.pending_windows() == ["w1"]
