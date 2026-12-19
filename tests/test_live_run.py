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


def test_data_load_retries_three_times_before_succeeding(tmp_path):
    get, _ = fake_get(events=EVENTS)
    now = pd.Timestamp("2026-12-06T16:30Z")
    calls, sleeps = [], []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise ConnectionError("transient cdn reset")
        return pd.DataFrame(columns=["season", "week", "game_id", "gameday", "player_id", "position", "team",
                                     "passing_yards", "rushing_yards", "receiving_yards", "carries", "target_share",
                                     "offense_pct", "offense_snaps"]), pd.DataFrame(
            columns=["season", "week", "team", "gsis_id", "full_name", "football_name", "last_name", "position"])

    report = run_windows(now=now, env=ENV, get=get, logs=tmp_path, schedule=SCHED, data_loader=flaky, model={},
                         sleep=sleeps.append)
    assert len(calls) == 3 and len(sleeps) == 2 and all(s > 0 for s in sleeps)
    assert report == [{"window_id": "2026-12-06_1300", "status": "nothing_qualified", "v1_legs": 0}]
    assert not any(r.get("status") == "error" for r in Ledger(tmp_path).read("runs"))


def test_data_load_gives_up_after_three_tries(tmp_path):
    get, _ = fake_get(events=EVENTS)
    calls, sleeps = [], []

    def always_down():
        calls.append(1)
        raise ConnectionError("still down")

    with pytest.raises(RuntimeError, match="data load failed: ConnectionError"):
        run_windows(now=pd.Timestamp("2026-12-06T16:30Z"), env=ENV, get=get, logs=tmp_path, schedule=SCHED,
                    data_loader=always_down, model={}, sleep=sleeps.append)
    assert len(calls) == 3 and len(sleeps) == 2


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


def test_failed_run_still_writes_chain_true_for_later_window(tmp_path):
    from pathlib import Path
    from props.live_run import wait_and_run
    clock = Clock("2026-12-06T16:30Z")
    gh_out = tmp_path / "github_output"

    def crash_after_capture(now):
        Ledger(tmp_path).add("captures", {"captured": ["2026_13_KC_DEN"], "complete": True})
        raise RuntimeError("data load failed: ConnectionError")

    with pytest.raises(RuntimeError, match="data load failed"):
        wait_and_run(wait_max=330, logs=tmp_path, schedule=SCHED, now_fn=clock.now, sleep=clock.sleep,
                     run=crash_after_capture, github_output=gh_out)
    assert gh_out.read_text() == "chain=true\n"

    wf = (Path(__file__).resolve().parents[1] / ".github/workflows/live.yml").read_text()
    hand_on = wf.split("- name: Hand on to the next run", 1)[1]
    if_line = [line.strip() for line in hand_on.splitlines() if line.strip().startswith("if:")][0]
    assert "always()" in if_line and "!cancelled()" in if_line and "success() &&" not in if_line


def test_early_run_relays_in_wait_max_hops_into_weeknight_and_saturday_windows(tmp_path):
    from props.live_run import CHAIN_HORIZON, wait_and_run
    from tests.test_live_odds import sched
    assert CHAIN_HORIZON >= 1440
    sc = sched([
        dict(game_id="2026_14_MIN_NE", gameday="2026-12-10", gametime="20:15", away_team="MIN", home_team="NE"),
        dict(game_id="2026_15_SEA_PHI", gameday="2026-12-12", gametime="13:00", away_team="SEA", home_team="PHI"),
        dict(game_id="2026_14_BUF_GB", gameday="2026-12-13", gametime="20:20", away_team="BUF", home_team="GB"),
        dict(game_id="2026_14_PIT_JAX", gameday="2026-12-14", gametime="20:15", away_team="PIT", home_team="JAX"),
    ])

    # Thursday morning 05:45Z (18h = 1080m before TNF target 23:45Z): relays in 330m hops with no afternoon cron.
    clock, hops = Clock("2026-12-10T05:45Z"), []

    def step_run(now):
        hops.append(now)
        if now == pd.Timestamp("2026-12-10T23:45Z"):
            Ledger(tmp_path).add("captures", {"captured": ["2026_14_MIN_NE"], "complete": True})
        if now == pd.Timestamp("2026-12-12T16:30Z"):
            Ledger(tmp_path).add("captures", {"captured": ["2026_15_SEA_PHI"], "complete": True})
        if now == pd.Timestamp("2026-12-13T23:50Z"):
            Ledger(tmp_path).add("captures", {"captured": ["2026_14_BUF_GB"], "complete": True})
        if now == pd.Timestamp("2026-12-14T23:45Z"):
            Ledger(tmp_path).add("captures", {"captured": ["2026_14_PIT_JAX"], "complete": True})
        return []

    chain = True
    while chain:
        _, chain = wait_and_run(wait_max=330, horizon=CHAIN_HORIZON, logs=tmp_path, schedule=sc,
                                now_fn=clock.now, sleep=clock.sleep, run=step_run)
    assert hops[-1] == pd.Timestamp("2026-12-10T23:45Z") and len(hops) == 4

    # Saturday overnight 01:00Z (15.5h = 930m before Sat 1pm target 16:30Z): relays straight to 16:30Z.
    clock, hops = Clock("2026-12-12T01:00Z"), []
    chain = True
    while chain:
        _, chain = wait_and_run(wait_max=330, horizon=CHAIN_HORIZON, logs=tmp_path, schedule=sc,
                                now_fn=clock.now, sleep=clock.sleep, run=step_run)
    assert hops[-1] == pd.Timestamp("2026-12-12T16:30Z") and len(hops) == 3

    # Sunday night 23:50Z chains directly across the 23.9h gap into Monday Night Football 23:45Z (0 Monday crons).
    clock, hops = Clock("2026-12-13T23:50Z"), []
    chain = True
    while chain:
        _, chain = wait_and_run(wait_max=330, horizon=CHAIN_HORIZON, logs=tmp_path, schedule=sc,
                                now_fn=clock.now, sleep=clock.sleep, run=step_run)
    assert hops[0] == pd.Timestamp("2026-12-13T23:50Z") and hops[-1] == pd.Timestamp("2026-12-14T23:45Z")


def test_workflow_starts_overnight_relays_without_afternoon_crons():
    from pathlib import Path
    wf = (Path(__file__).resolve().parents[1] / ".github/workflows/live.yml").read_text()
    assert 'cron: "7,37 * * * 0,1,4,5,6"' in wf
    assert 'cron: "7,37 22-23 * * 3"' in wf
    assert "steps.grade.outputs.chain == 'true'" in wf


def test_queued_run_checkout_uses_latest_main_and_aborts_failed_rebase():
    from pathlib import Path
    wf = (Path(__file__).resolve().parents[1] / ".github/workflows/live.yml").read_text()
    checkout = wf.split("uses: actions/checkout@v4", 1)[1].split("- uses:", 1)[0]
    assert "ref: main" in checkout and "fetch-depth: 0" in checkout
    commit_step = wf.split("- name: Commit logs", 1)[1].split("- name:", 1)[0]
    assert "git pull --rebase origin main" in commit_step and "git rebase --abort" in commit_step


def test_jsonl_logs_rebase_cleanly_without_losing_records(tmp_path):
    import shutil
    import subprocess
    from pathlib import Path

    def git(cwd, *args):
        return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)

    root = Path(__file__).resolve().parents[1]
    attrs = root / ".gitattributes"
    assert attrs.exists(), ".gitattributes missing"

    remote = tmp_path / "remote.git"
    git(tmp_path, "init", "--bare", str(remote))
    git(remote, "symbolic-ref", "HEAD", "refs/heads/main")

    r1 = tmp_path / "r1"
    git(tmp_path, "clone", str(remote), str(r1))
    git(r1, "checkout", "-B", "main")
    for repo in [r1]:
        git(repo, "config", "user.name", "bot")
        git(repo, "config", "user.email", "bot@example.com")
    shutil.copyfile(attrs, r1 / ".gitattributes")
    (r1 / "logs").mkdir()
    (r1 / "logs/runs.jsonl").write_text('{"window_id":"w0","status":"emailed"}\n')
    (r1 / "logs/captures.jsonl").write_text('{"window_id":"w0","complete":true}\n')
    git(r1, "add", ".")
    git(r1, "commit", "-m", "init")
    git(r1, "push", "-u", "origin", "main")

    # r2 checks out the old commit before r1 pushes its new log commit.
    r2 = tmp_path / "r2"
    git(tmp_path, "clone", str(remote), str(r2))
    git(r2, "config", "user.name", "bot")
    git(r2, "config", "user.email", "bot@example.com")

    with open(r1 / "logs/runs.jsonl", "a") as f:
        f.write('{"window_id":"w1","status":"error"}\n')
    git(r1, "add", "logs")
    git(r1, "commit", "-m", "logs: r1")
    git(r1, "push", "origin", "main")

    with open(r2 / "logs/runs.jsonl", "a") as f:
        f.write('{"window_id":"w1","status":"emailed"}\n')
    git(r2, "add", "logs")
    git(r2, "commit", "-m", "logs: r2")
    git(r2, "pull", "--rebase", "origin", "main")
    git(r2, "push", "origin", "HEAD:main")

    lines = (r2 / "logs/runs.jsonl").read_text().splitlines()
    assert len(lines) == 3 and any('"error"' in x for x in lines) and any('"w1","status":"emailed"' in x for x in lines)
