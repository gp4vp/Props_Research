"""One-off check: does The Odds API free plan return FanDuel player props?

Costs at most 1 credit (the events list is free). Never prints or returns the key.
"""
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import dotenv_values

BASE = "https://api.the-odds-api.com/v4/sports/americanfootball_nfl"
CREDIT_STOP = 450
MARKET = "player_reception_yds"


class BudgetStop(RuntimeError):
    pass


def load_api_key(env_path: Path = Path(".env")) -> str:
    key = (dotenv_values(env_path).get("ODDS_API_KEY") or "").strip()
    if not key or key == "paste_your_key_here":
        raise RuntimeError("ODDS_API_KEY missing in .env")
    return key


def _ok(resp) -> None:
    """Raise without the URL (it contains the key)."""
    try:
        resp.raise_for_status()
    except requests.HTTPError:
        raise RuntimeError(f"Odds API returned HTTP {resp.status_code}") from None


def _used(resp) -> int:
    used = resp.headers.get("x-requests-used")
    if used is None:  # unknown usage is not zero usage
        raise BudgetStop("Odds API sent no credit count; stopping to protect the budget")
    return int(used)


def check_fanduel_props(api_key: str, get=requests.get) -> dict:
    events_resp = get(f"{BASE}/events", params={"apiKey": api_key}, timeout=30)
    _ok(events_resp)
    if _used(events_resp) >= CREDIT_STOP:
        raise BudgetStop(f"{_used(events_resp)} credits used; stop is {CREDIT_STOP}")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    events = sorted(
        (e for e in events_resp.json() if e["commence_time"] > now), key=lambda e: e["commence_time"]
    )
    if not events:
        return {"events_found": 0, "fanduel_present": False}
    event = events[0]
    odds_resp = get(
        f"{BASE}/events/{event['id']}/odds",
        params={
            "apiKey": api_key,
            "regions": "us",
            "bookmakers": "fanduel",
            "markets": MARKET,
            "oddsFormat": "american",
        },
        timeout=30,
    )
    _ok(odds_resp)
    books = odds_resp.json().get("bookmakers", [])
    fanduel = [b for b in books if b["key"] == "fanduel"]
    markets = [m for b in fanduel for m in b.get("markets", [])]
    return {
        "events_found": len(events),
        "event_checked": f"{event['away_team']} at {event['home_team']} {event['commence_time']}",
        "fanduel_present": bool(markets),
        "markets_returned": [m["key"] for m in markets],
        "outcomes": sum(len(m.get("outcomes", [])) for m in markets),
        "sample_outcome": markets[0]["outcomes"][0] if markets and markets[0].get("outcomes") else None,
        "credits_used": _used(odds_resp),
        "credits_remaining": int(odds_resp.headers.get("x-requests-remaining", 0)),
    }
