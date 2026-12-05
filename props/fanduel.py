"""Step 3: load the saved FanDuel lines (timely games only), remove the vig, match names exactly.

Rules: docs/DECISIONS.md "Step 3 pre-registration".
"""
import re

import numpy as np
import pandas as pd

MARKETS = {"player_pass_yds": "passing_yards", "player_rush_yds": "rushing_yards",
           "player_reception_yds": "receiving_yards"}
SUFFIXES = {"jr", "sr", "ii", "iii", "iv"}


def timely_games(plan: dict, manifest: list[dict]) -> dict[str, str]:
    """game_id -> raw_path for games whose saved response arrived before the game's T-60 cutoff."""
    cutoff = {g["game_id"]: pd.Timestamp(g["decision_cutoff_utc"]) for g in plan["games"]}
    out = {}
    for r in manifest:
        gid = r["game_id"]
        if gid in cutoff and r.get("http_status") == 200 and pd.Timestamp(r["receipt_utc"]) < cutoff[gid]:
            out[gid] = r["raw_path"]
    return out


def raw_implied(price: float) -> float:
    return -price / (-price + 100) if price < 0 else 100 / (price + 100)


def devig(over_price: float, under_price: float) -> tuple[float, float]:
    """Proportional scaling: each side's raw implied chance divided by the sum of both."""
    o, u = raw_implied(over_price), raw_implied(under_price)
    return o / (o + u), u / (o + u)


def fanduel_lines(responses: dict[str, dict]) -> pd.DataFrame:
    rows = []
    for gid, resp in responses.items():
        for book in resp.get("bookmakers", []):
            if book["key"] != "fanduel":
                continue
            for m in book["markets"]:
                if m["key"] not in MARKETS:
                    continue
                for o in m["outcomes"]:
                    rows.append({"game_id": gid, "market": MARKETS[m["key"]], "name": o["description"],
                                 "line": float(o["point"]), "side": o["name"], "price": float(o["price"])})
    df = pd.DataFrame(rows, columns=["game_id", "market", "name", "line", "side", "price"])
    wide = df.pivot_table(index=["game_id", "market", "name", "line"], columns="side", values="price",
                          aggfunc="first").reset_index()
    for side in ("Over", "Under"):
        if side not in wide:
            wide[side] = np.nan
    wide = wide.rename(columns={"Over": "over_price", "Under": "under_price"})
    wide.columns.name = None
    wide["one_sided"] = wide["over_price"].isna() | wide["under_price"].isna()
    p_o, p_u = [], []
    for o, u in zip(wide["over_price"], wide["under_price"]):
        if pd.notna(o) and pd.notna(u):
            a, b = devig(o, u)
        else:
            a = raw_implied(o) if pd.notna(o) else np.nan
            b = raw_implied(u) if pd.notna(u) else np.nan
        p_o.append(a)
        p_u.append(b)
    wide["p_over_implied"], wide["p_under_implied"] = p_o, p_u
    return wide


def normalise(name: str) -> str:
    s = re.sub(r"[.'’,]", "", str(name).lower()).replace("-", " ")
    return " ".join(t for t in s.split() if t not in SUFFIXES)


def match_names(lines: pd.DataFrame, rosters: pd.DataFrame, games: dict) -> tuple[pd.DataFrame, dict]:
    """Exact normalised match to either team's weekly roster. Unmatched/ambiguous are dropped and listed."""
    out, unmatched, ambiguous = [], [], []
    for r in lines.itertuples(index=False):
        g = games[r.game_id]
        pool = rosters[(rosters["week"] == g["week"]) & rosters["team"].isin([g["home_team"], g["away_team"]])]
        key = normalise(r.name)
        hit = pool[(pool["full_name"].map(normalise) == key)
                   | ((pool["football_name"].fillna("") + " " + pool["last_name"].fillna("")).map(normalise) == key)]
        ids = hit["gsis_id"].dropna().unique()
        if len(ids) == 0:
            unmatched.append(r.name)
        elif len(ids) > 1:
            ambiguous.append(r.name)
        else:
            p = hit[hit["gsis_id"] == ids[0]].iloc[0]
            out.append({**r._asdict(), "player_id": ids[0], "team": p["team"], "roster_position": p["position"]})
    cols = list(lines.columns) + ["player_id", "team", "roster_position"]
    report = {"lines": len(lines), "matched": len(out), "unmatched": sorted(set(unmatched)),
              "ambiguous": sorted(set(ambiguous))}
    return pd.DataFrame(out, columns=cols), report
