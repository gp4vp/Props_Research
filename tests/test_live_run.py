import json

import pandas as pd
import pytest

from props.live_run import run_windows
from props.live_state import Ledger
from tests.test_live_odds import EVENTS, SCHED, fake_get

ENV = {"ODDS_API_KEY": "K", "DRY_RUN": "1"}


def boom():
    raise ConnectionError("nflverse down")


def run(now, get, logs):
    return run_windows(now=now, env=ENV, get=get, logs=logs, schedule=SCHED, data_loader=boom, model={})


def paid(state):
    return len([c for c in state["calls"] if not c[0].endswith("/events")])


def test_failed_data_load_is_recorded_and_never_paid_twice(tmp_path):
    get, state = fake_get(events=EVENTS)
    now = pd.Timestamp("2026-12-06T16:30Z")
    with pytest.raises(RuntimeError):
        run(now, get, tmp_path)
    runs = Ledger(tmp_path).read("runs")
    assert runs[-1]["status"] == "error" and runs[-1]["error"] == "ConnectionError"
    assert json.loads((tmp_path / "captures.jsonl").read_text().splitlines()[0])["complete"] is True
    before = paid(state)
    with pytest.raises(RuntimeError):            # the retry re-tries the picks, not the paid capture
        run(now + pd.Timedelta(minutes=15), get, tmp_path)
    assert paid(state) == before


def test_wait_is_capped_so_a_runner_never_idles_for_hours(tmp_path):
    from props.live_run import capture_wait_minutes
    now = pd.Timestamp("2026-12-06T12:00Z")                                   # 1pm target is 16:30, 270 min away
    assert capture_wait_minutes(now, tmp_path, SCHED, wait_max=300) == 270
    assert capture_wait_minutes(now, tmp_path, SCHED, wait_max=60) is None    # too far: don't hold a runner
    assert capture_wait_minutes(pd.Timestamp("2026-12-06T16:40Z"), tmp_path, SCHED, wait_max=60) == 0
    assert capture_wait_minutes(pd.Timestamp("2026-12-09T00:00Z"), tmp_path, SCHED, wait_max=300) is None


class Clock:
    def __init__(self, t):
        self.t = pd.Timestamp(t)

    def now(self):
        return self.t

    def sleep(self, secs):
        self.t += pd.Timedelta(seconds=secs)


def test_early_run_waits_for_the_band_then_captures_and_hands_on(tmp_path):
    from props.live_run import wait_and_run
    clock, seen = Clock("2026-12-06T12:00Z"), []

    def fake_run(now):                                        # what a real capture leaves in the ledger
        seen.append(now)
        Ledger(tmp_path).add("captures", {"captured": ["2026_13_KC_DEN"], "complete": True})
        return []
    report, chain = wait_and_run(wait_max=330, logs=tmp_path, schedule=SCHED, now_fn=clock.now, sleep=clock.sleep,
                                 run=fake_run)
    assert seen == [pd.Timestamp("2026-12-06T16:30Z")]       # ran at the 1pm target, not at 12:00
    assert chain is True                                      # the 4pm target (19:35) is within reach


def test_run_far_from_any_window_does_not_wait_or_hand_on(tmp_path):
    from props.live_run import wait_and_run
    clock, seen = Clock("2026-12-08T03:00Z"), []
    _, chain = wait_and_run(wait_max=330, logs=tmp_path, schedule=SCHED, now_fn=clock.now, sleep=clock.sleep,
                            run=lambda now: seen.append(now) or [])
    assert seen == [pd.Timestamp("2026-12-08T03:00Z")] and chain is False
