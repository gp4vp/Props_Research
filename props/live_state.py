"""Step 5: the append-only run ledger in logs/ (captures.jsonl, runs.jsonl) that makes every run safe to repeat."""
import json
from pathlib import Path

import pandas as pd

DONE = {"emailed", "nothing_qualified", "no_lines"}


def is_weekly_day(now: pd.Timestamp) -> bool:
    return now.tz_convert("America/New_York").day_name() == "Tuesday"


class Ledger:
    def __init__(self, root: Path):
        self.root = Path(root)

    def read(self, name: str) -> list[dict]:
        p = self.root / f"{name}.jsonl"
        return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []

    def add(self, name: str, row: dict) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        row = {"logged_utc": pd.Timestamp.now(tz="UTC").isoformat(), **row}
        with open(self.root / f"{name}.jsonl", "a") as f:
            f.write(json.dumps(row, default=str) + "\n")

    def captured_games(self) -> set:
        return {g for r in self.read("captures") for g in r.get("captured", [])}

    def settled_games(self) -> set:
        """Captured games, plus every game of an attempt that finished (unmapped or budget-stopped: no retry)."""
        out = set()
        for r in self.read("captures"):
            out |= set(r.get("captured", []))
            if r.get("complete"):
                out |= set(r.get("attempted", []))
        return out

    def pending_windows(self) -> list[str]:
        done = {r["window_id"] for r in self.read("runs") if r.get("status") in DONE}
        seen = []
        for r in self.read("captures"):
            if r.get("captured") and r["window_id"] not in done and r["window_id"] not in seen:
                seen.append(r["window_id"])
        return seen

    def mark_missed(self, window_id: str) -> bool:
        if any(r.get("window_id") == window_id and r.get("status") == "missed" for r in self.read("runs")):
            return False
        self.add("runs", {"window_id": window_id, "status": "missed"})
        return True

    @staticmethod
    def week_key(now: pd.Timestamp) -> str:
        y, w, _ = now.tz_convert("America/New_York").isocalendar()
        return f"{y}-W{w:02d}"

    def weekly_due(self, now: pd.Timestamp) -> bool:
        key = self.week_key(now)
        return is_weekly_day(now) and not any(r.get("status") == "weekly_sent" and r.get("week_key") == key
                                              for r in self.read("runs"))
