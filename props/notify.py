"""Step 5: per-window paper picks and the weekly summary, delivered as GitHub issues that @-mention the owner.

Uses the Action's built-in GITHUB_TOKEN (sent only in the request header; never logged or written).
"""
from pathlib import Path

import requests

import pandas as pd

BANNER = "PAPER PICKS - DO NOT BET"
MENTION = "@gp4vp"
MARKET = {"passing_yards": "passing yards", "rushing_yards": "rushing yards", "receiving_yards": "receiving yards"}
NAMES = {"v1": "v1 (our model)", "v0_candidate": "v0-candidate", "linesmate": "LinesMate rule",
         "favorites": "Favorites rule", "v1_emailed_only": "v1, delivered legs only"}


def _leg(r) -> str:
    price = f"{int(r.price):+d}"
    return f"{r.name} - {r.side} {r.line:g} {MARKET.get(r.market, r.market)} ({price})"


def _track_line(name, t) -> str:
    p = t["pooled"]
    rng = (f", range {p['edge_range'][0]*100:+.1f} to {p['edge_range'][1]*100:+.1f}" if p.get("edge_range") else "")
    return (f"{NAMES.get(name, name)}: {p['legs']} legs, hit {p['hit_rate']:.0%} vs price {p['avg_implied']:.0%}, "
            f"edge {p['edge']*100:+.1f} pts{rng}, P/L ${p['pnl']:+.2f} at $1 a leg")


def window_note(window: pd.Series, legs: pd.DataFrame, parlay, track: dict) -> tuple[str, str]:
    lines = [MENTION + " " + BANNER, "", f"Week {int(window['week'])} - window {window['window_id']} (kickoff times ET).", ""]
    if len(legs) == 0:
        lines.append("Nothing qualified in this window (no leg had value of 5+ points).")
    else:
        if len(legs) < 3:
            lines.append(f"Only {len(legs)} legs qualified in this window.")
        for i, r in enumerate(legs.itertuples(), 1):
            lines += [f"{i}. {_leg(r)}", f"   {r.reason}"]
    if parlay is not None and len(parlay):
        lines += ["", f"Suggested {len(parlay)}-leg parlay (graded per leg, never as a parlay):"]
        lines += [f"  - {_leg(r)}" for r in parlay.itertuples()]
    lines += ["", "Track record so far (all logged legs):"]
    lines += [f"- {_track_line(n, t)}" for n, t in track.items()] or ["No graded legs yet."]
    lines += ["", BANNER, "This is a research experiment. Do not place bets based on this."]
    return (f"{BANNER} | Week {int(window['week'])} {window['window_id']} | {len(legs)} legs", "\n".join(lines))


def weekly_note(table: dict, stop: dict) -> tuple[str, str]:
    lines = [MENTION + " " + BANNER, "", "Weekly grade summary (all logged legs, $1 a leg, 95% bootstrap range by game).", ""]
    for name, t in table.items():
        lines.append(f"- {_track_line(name, t)}")
        for m, x in t.items():
            if m != "pooled":
                lines.append(f"  - {MARKET.get(m, m)}: {x['legs']} legs, hit {x['hit_rate']:.0%} vs price "
                             f"{x['avg_implied']:.0%}, P/L ${x['pnl']:+.2f}" + (" (too thin to read)" if x["thin"] else ""))
    lines += ["", f"Stop rule check (final only after Week 18): passing now = {stop['passing'] or 'none'}.", "",
              "GO needs pooled edge of 3+ points with the whole range above zero.", "", BANNER]
    return f"{BANNER} | Weekly grade summary", "\n".join(lines)


def post_issue(note: tuple[str, str], env, post=requests.post, outbox: Path = Path("logs/outbox")):
    """Create the issue; returns its URL. DRY_RUN=1 writes a local .md file instead."""
    title, body = note
    if env.get("DRY_RUN") == "1":
        outbox = Path(outbox)
        outbox.mkdir(parents=True, exist_ok=True)
        path = outbox / f"{pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%f')}.md"
        path.write_text(f"# {title}\n\n{body}\n")
        return path
    missing = [k for k in ("GITHUB_TOKEN", "GITHUB_REPOSITORY") if not env.get(k)]
    if missing:
        raise RuntimeError(f"issue settings missing: {', '.join(missing)}")
    resp = post(f"https://api.github.com/repos/{env['GITHUB_REPOSITORY']}/issues",
                headers={"Authorization": f"Bearer {env['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"},
                json={"title": title, "body": body}, timeout=30)
    if resp.status_code != 201:
        raise RuntimeError(f"issue create failed: HTTP {resp.status_code}")
    return resp.json().get("html_url")
