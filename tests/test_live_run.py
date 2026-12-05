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
