"""Step 5 runner: capture the due window, pick, log, post a GitHub issue; and the daily grader + Tuesday summary.

Safe to run as often as the schedule likes: every step checks the ledger in logs/ first.
"""
import json
import os
import time
from pathlib import Path

import pandas as pd

from props.live_grade import grade_open, running_table, stop_rule
from props.live_odds import capture, due_window, missed_windows, next_capture_at, windows
from props.live_picks import COLS, append_log, build_picks, email_legs
from props.live_state import Ledger
from props.notify import post_issue, weekly_note, window_note

ROOT = Path(__file__).resolve().parents[1]
START = pd.Timestamp("2026-12-06", tz="UTC")       # first live window (Week 13 Sunday)
CHAIN_HORIZON = 25 * 60                            # relay across 330m hops up to 25h before target capture


def _retry(fn, tries: int = 3, wait: float = 5, sleep=None):
    sleep = time.sleep if sleep is None else sleep
    for i in range(tries):
        try:
            return fn()
        except Exception:  # noqa: BLE001
            if i + 1 == tries:
                raise
            sleep(wait)


def load_schedule(sleep=None) -> pd.DataFrame:
    import nflreadpy as nfl
    s = _retry(lambda: nfl.load_schedules([2026]).to_pandas(), sleep=sleep)
    return s[s["game_type"] == "REG"]


def load_data(root: Path = ROOT):
    """Fresh nflverse pull -> (player_games, weekly rosters). Only completed games carry stats."""
    import runpy
    runpy.run_path(str(root / "scripts/refresh_data.py"), run_name="__main__")
    return (pd.read_parquet(root / "data/processed/player_games.parquet"),
            pd.read_parquet(root / "data/raw/rosters_weekly.parquet"))


def capture_wait_minutes(now, logs: Path = ROOT / "logs", schedule=None, wait_max: float = 0,
                         horizon: float | None = None):
    """Minutes to wait before the next capture (capped at wait_max), or None if there is none within horizon
    (defaults to wait_max). A larger horizon relays 330m runs from overnight/morning into evening windows."""
    schedule = load_schedule() if schedule is None else schedule
    horizon = wait_max if horizon is None else horizon
    w = windows(schedule)
    at = next_capture_at(w[w["kickoff_utc"] >= START], now, Ledger(logs).settled_games())
    if at is None:
        return None
    mins = (at - now).total_seconds() / 60
    return min(mins, wait_max) if mins <= horizon else None


def wait_and_run(wait_max: float, logs: Path = ROOT / "logs", schedule=None, now_fn=None, sleep=None, run=None,
                 github_output=None, horizon: float | None = None):
    """Wait (up to wait_max min) toward the next capture within horizon, run, then say whether to hand on
    (chain=True when another capture is within horizon and > 0 min away)."""
    now_fn = now_fn or (lambda: pd.Timestamp.now(tz="UTC"))
    sleep = sleep or time.sleep
    github_output = os.environ.get("GITHUB_OUTPUT") if github_output is None else github_output
    schedule = load_schedule() if schedule is None else schedule
    run = run or (lambda now: run_windows(now=now, logs=logs, schedule=schedule))
    wait = capture_wait_minutes(now_fn(), logs, schedule, wait_max, horizon=horizon)
    if wait:
        sleep(wait * 60)
    try:
        report = run(now_fn())
    finally:
        nxt = capture_wait_minutes(now_fn(), logs, schedule, wait_max, horizon=horizon)
        chain = bool(nxt)       # 0 = still due right now after a run: let the next timer retry, don't loop
        if github_output:
            with open(github_output, "a") as f:
                f.write(f"chain={'true' if chain else 'false'}\n")
    return report, chain


def _api_key(env) -> str:
    key = (env.get("ODDS_API_KEY") or "").strip()
    if not key:
        from props.odds_check import load_api_key
        key = load_api_key(ROOT / ".env")
    return key


def _read_log(logs: Path) -> pd.DataFrame:
    p = logs / "picks.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame(columns=COLS)


def _write_summary(logs: Path, log: pd.DataFrame, table: dict) -> None:
    log.to_csv(logs / "picks.csv", index=False)
    (logs / "summary.json").write_text(json.dumps({"updated_utc": pd.Timestamp.now(tz="UTC").isoformat(),
                                                   "table": table, "stop_rule_now": stop_rule(table)},
                                                  indent=2, default=float))


def run_windows(now=None, env=None, get=None, logs: Path = ROOT / "logs", schedule=None, data_loader=load_data,
                model=None, sleep=None) -> list[dict]:
    import requests
    now = now or pd.Timestamp.now(tz="UTC")
    env = os.environ if env is None else env
    get = get or requests.get
    schedule = load_schedule() if schedule is None else schedule
    model = model if model is not None else json.loads((ROOT / "models/v1.json").read_text())["model"]
    led, w = Ledger(logs), windows(schedule)
    w = w[w["kickoff_utc"] >= START]
    report = []

    for m in missed_windows(w, now, led.captured_games()).itertuples():
        if led.mark_missed(m.window_id):
            report.append({"window_id": m.window_id, "status": "missed"})

    errors = []
    due = due_window(w, now, led.settled_games())
    if due is not None:
        cap = capture(due, schedule, _api_key(env), get, logs, skip=led.settled_games())
        led.add("captures", cap)
        if cap["error"] and not cap["budget_stop"]:
            led.add("runs", {"window_id": due["window_id"], "status": "capture_error", "error": cap["error"]})
            errors.append(cap["error"])
        elif not cap["captured"] and not set(due["game_ids"]) & led.captured_games():
            status = "budget_stop" if cap["budget_stop"] else "no_lines"
            led.add("runs", {"window_id": due["window_id"], "status": status, "unmapped": cap["unmapped_games"]})
            report.append({"window_id": due["window_id"], "status": status})

    wi, settled = w.set_index("window_id"), led.settled_games()
    pending = [p for p in led.pending_windows() if p in wi.index and wi.at[p, "kickoff_utc"] > now  # never after kickoff
               and set(wi.at[p, "game_ids"]) <= settled]                                          # capture finished
    if pending:
        try:
            pg_all, rosters = _retry(data_loader, sleep=sleep)
        except Exception as exc:  # noqa: BLE001 - record it; the next run retries (no credits) until kickoff
            for wid in pending:
                led.add("runs", {"window_id": wid, "status": "error", "error": type(exc).__name__})
            raise RuntimeError(f"data load failed: {type(exc).__name__}") from None
    for wid in pending:
        try:
            report.append(_finish_window(wid, wi, logs, led, env, schedule, model, pg_all, rosters))
        except Exception as exc:  # noqa: BLE001
            led.add("runs", {"window_id": wid, "status": "error", "error": type(exc).__name__})
            errors.append(type(exc).__name__)
    if errors:
        raise RuntimeError(f"run finished with errors: {errors}")
    return report


def _finish_window(wid, wi, logs, led, env, schedule, model, pg_all, rosters) -> dict:
    win = wi.loc[wid].copy()
    win["window_id"] = wid
    folder = logs / "odds" / wid
    responses = {f.stem: json.loads(f.read_text()) for f in sorted(folder.glob("*.json"))
                 if f.stem != "totals_spreads"}
    picks = build_picks(win, responses, pg_all, rosters, schedule, model)
    append_log(picks, logs / "picks.csv")
    log = grade_open(_read_log(logs), pg_all)
    table = running_table(log)
    _write_summary(logs, log, table)
    v1 = picks[picks["strategy"] == "v1"]
    legs, parlay = email_legs(v1) if len(v1) else (v1.assign(reason=[]), None)
    url = post_issue(window_note(win, legs, parlay, {k: v for k, v in table.items() if k == "v1"}), env,
                     outbox=logs / "outbox")
    status = "emailed" if len(v1) else "nothing_qualified"   # "emailed" = delivered (as a GitHub issue)
    mr = picks.attrs.get("match_report", {})
    led.add("runs", {"window_id": wid, "status": status, "v1_legs": len(v1), "emailed_legs": len(legs), "issue": str(url),
                     "unmatched": mr.get("unmatched"), "ambiguous": mr.get("ambiguous")})
    return {"window_id": wid, "status": status, "v1_legs": len(v1)}


def grade_and_summarise(now=None, env=None, logs: Path = ROOT / "logs", data_loader=load_data,
                        weekly=False, sleep=None) -> dict:
    """weekly=True (the Tuesday-afternoon run) sends the summary, at most once per week."""
    now = now or pd.Timestamp.now(tz="UTC")
    env = os.environ if env is None else env
    led = Ledger(logs)
    log = _read_log(logs)
    if log.empty:
        return {"graded": 0}
    pg_all, _ = _retry(data_loader, sleep=sleep)
    before = log["result"].notna().sum() if "result" in log else 0
    log = grade_open(log, pg_all)
    table = running_table(log)
    _write_summary(logs, log, table)
    out = {"graded_now": int(log["result"].notna().sum() - before), "open": int(log["result"].isna().sum())}
    if weekly and led.weekly_due(now):
        post_issue(weekly_note(table, stop_rule(table)), env, outbox=logs / "outbox")
        led.add("runs", {"status": "weekly_sent", "week_key": led.week_key(now)})
        out["weekly_sent"] = True
    return out
