"""Step 5: kickoff windows from the nflverse schedule and the once-per-window FanDuel capture.

Rules: docs/DECISIONS.md "Step 5 pre-registration" (1-3). Never writes the API key anywhere.
"""
import json
from pathlib import Path

import pandas as pd

from props.odds_check import BASE, BudgetStop, _ok, _used  # noqa: F401  (BudgetStop re-exported)

CREDIT_CAP = 400
PROP_MARKETS = "player_pass_yds,player_rush_yds,player_reception_yds"
GAME_MARKETS = "totals,spreads"
MERGE_MIN = 30          # games starting within 30 min of a window's first kickoff join it (Sun 4:05 + 4:25)
DUE_FROM, DUE_TO = 75, 120
TARGET = 90             # aim for 90 min before kickoff (gp4vp's choice), inside the 75-120 band
NICK = {"ARI": "Cardinals", "ATL": "Falcons", "BAL": "Ravens", "BUF": "Bills", "CAR": "Panthers",
        "CHI": "Bears", "CIN": "Bengals", "CLE": "Browns", "DAL": "Cowboys", "DEN": "Broncos", "DET": "Lions",
        "GB": "Packers", "HOU": "Texans", "IND": "Colts", "JAX": "Jaguars", "KC": "Chiefs", "LA": "Rams",
        "LAR": "Rams", "LAC": "Chargers", "LV": "Raiders", "MIA": "Dolphins", "MIN": "Vikings",
        "NE": "Patriots", "NO": "Saints", "NYG": "Giants", "NYJ": "Jets", "PHI": "Eagles", "PIT": "Steelers",
        "SEA": "Seahawks", "SF": "49ers", "TB": "Buccaneers", "TEN": "Titans", "WAS": "Commanders"}


def windows(schedule: pd.DataFrame) -> pd.DataFrame:
    g = schedule[schedule["game_type"] == "REG"].copy()
    g["kickoff_utc"] = (pd.to_datetime(g["gameday"] + " " + g["gametime"])
                        .dt.tz_localize("America/New_York").dt.tz_convert("UTC"))
    g = g.sort_values(["kickoff_utc", "game_id"])
    rows, cur = [], None
    for r in g.itertuples(index=False):
        if cur and r.gameday == cur["gameday"] and r.kickoff_utc - cur["kickoff_utc"] <= pd.Timedelta(minutes=MERGE_MIN):
            cur["game_ids"].append(r.game_id)
            continue
        cur = {"window_id": f"{r.gameday}_{r.gametime.replace(':', '')}", "gameday": r.gameday,
               "kickoff_utc": r.kickoff_utc, "week": int(r.week), "game_ids": [r.game_id]}
        rows.append(cur)
    return pd.DataFrame(rows, columns=["window_id", "gameday", "kickoff_utc", "week", "game_ids"])


def _minutes_to(w: pd.DataFrame, now: pd.Timestamp) -> pd.Series:
    return (w["kickoff_utc"] - now).dt.total_seconds() / 60


def due_window(w: pd.DataFrame, now: pd.Timestamp, settled: set):
    """The window to capture now: 75-120 min before kickoff with at least one game not yet settled."""
    mins = _minutes_to(w, now)
    open_ = w["game_ids"].map(lambda ids: not set(ids) <= settled)
    due = w[(mins >= DUE_FROM) & (mins <= DUE_TO) & open_]
    return None if due.empty else due.iloc[0]


def next_capture_at(w: pd.DataFrame, now: pd.Timestamp, settled: set):
    """When the next capture should run: 90 min before the next still-capturable window (now, if already past that)."""
    mins = _minutes_to(w, now)
    open_ = w["game_ids"].map(lambda ids: not set(ids) <= settled)
    nxt = w[(mins >= DUE_FROM) & open_]
    if nxt.empty:
        return None
    return max(now, nxt["kickoff_utc"].min() - pd.Timedelta(minutes=TARGET))


def missed_windows(w: pd.DataFrame, now: pd.Timestamp, captured: set) -> pd.DataFrame:
    """Windows whose capture time has passed with none of their games captured. Never back-filled."""
    gone = _minutes_to(w, now) < DUE_FROM
    return w[gone & w["game_ids"].map(lambda ids: not set(ids) & captured)]


def _match(event: dict, game: pd.Series) -> bool:
    return (event["home_team"].endswith(NICK[game.home_team]) and event["away_team"].endswith(NICK[game.away_team])
            and abs(pd.Timestamp(event["commence_time"]) - game.kickoff_utc) <= pd.Timedelta(hours=12))


def capture(window: pd.Series, schedule: pd.DataFrame, api_key: str, get, out_dir: Path, skip=frozenset()) -> dict:
    """Never raises after a paid call: returns what was captured, `complete`, and any `error` type."""
    out_dir = Path(out_dir)
    folder = out_dir / "odds" / window["window_id"]
    sch = schedule[schedule["game_id"].isin(window["game_ids"])].copy()
    sch["kickoff_utc"] = (pd.to_datetime(sch["gameday"] + " " + sch["gametime"])
                          .dt.tz_localize("America/New_York").dt.tz_convert("UTC"))

    def log(call, resp, cost):
        used = _used(resp)
        out_dir.mkdir(parents=True, exist_ok=True)
        with open(out_dir / "credits.jsonl", "a") as f:
            f.write(json.dumps({"time_utc": pd.Timestamp.now(tz="UTC").isoformat(), "window_id": window["window_id"],
                                "call": call, "cost": cost, "used": used,
                                "remaining": int(resp.headers.get("x-requests-remaining", -1))}) + "\n")
        return used

    attempted = [g for g in window["game_ids"] if g not in skip]
    result = {"window_id": window["window_id"], "attempted": attempted, "captured": [], "unmapped_games": [],
              "budget_stop": False, "complete": False, "error": None, "receipt_utc": {}}
    resp = get(f"{BASE}/events", params={"apiKey": api_key}, timeout=30)
    _ok(resp)
    try:
        used = log("events", resp, 0)
    except BudgetStop:            # no credit count: never make a paid call blind
        return dict(result, budget_stop=True, complete=True, error="BudgetStop")
    events = resp.json()
    mapped = {}
    for g in sch[sch["game_id"].isin(attempted)].itertuples(index=False):
        hits = [e for e in events if _match(e, g)]
        if len(hits) == 1:
            mapped[g.game_id] = hits[0]["id"]
        else:
            result["unmapped_games"].append(g.game_id)

    params = {"apiKey": api_key, "regions": "us", "bookmakers": "fanduel", "oddsFormat": "american"}
    calls = [(gid, f"{BASE}/events/{eid}/odds", PROP_MARKETS) for gid, eid in mapped.items()]
    if mapped:
        calls.append(("totals_spreads", f"{BASE}/odds", GAME_MARKETS))
    try:
        for name, url, markets in calls:
            cost = len(markets.split(","))
            if used + cost > CREDIT_CAP:
                result["budget_stop"] = True
                break
            p = dict(params, markets=markets)
            if name == "totals_spreads":
                p["eventIds"] = ",".join(mapped.values())
            resp = get(url, params=p, timeout=30)
            _ok(resp)
            folder.mkdir(parents=True, exist_ok=True)       # save before anything else can fail: it is paid for
            (folder / f"{name}.json").write_text(json.dumps(resp.json()))
            if name != "totals_spreads":
                result["captured"].append(name)
                result["receipt_utc"][name] = pd.Timestamp.now(tz="UTC").isoformat()
            used = log(name, resp, int(resp.headers.get("x-requests-last", cost)))
        result["complete"] = True
    except BudgetStop:
        result.update(budget_stop=True, complete=True, error="BudgetStop")
    except Exception as exc:  # noqa: BLE001 - record progress so a retry pays only for what is missing
        result["error"] = type(exc).__name__
    result["credits_used_month"] = used
    return result
