"""Step 5: the per-window paper-picks email, the weekly grade summary, and sending via Gmail SMTP.

Credentials come only from env vars (GMAIL_USER, GMAIL_APP_PASSWORD, EMAIL_TO); never logged.
"""
import smtplib
from email.message import EmailMessage
from pathlib import Path

import pandas as pd

BANNER = "PAPER PICKS - DO NOT BET"
MARKET = {"passing_yards": "passing yards", "rushing_yards": "rushing yards", "receiving_yards": "receiving yards"}
NAMES = {"v1": "v1 (our model)", "v0_candidate": "v0-candidate", "linesmate": "LinesMate rule",
         "favorites": "Favorites rule", "v1_emailed_only": "v1, emailed legs only"}


def _leg(r) -> str:
    price = f"{int(r.price):+d}"
    return f"{r.name} - {r.side} {r.line:g} {MARKET.get(r.market, r.market)} ({price})"


def _track_line(name, t) -> str:
    p = t["pooled"]
    rng = (f", range {p['edge_range'][0]*100:+.1f} to {p['edge_range'][1]*100:+.1f}" if p.get("edge_range") else "")
    return (f"{NAMES.get(name, name)}: {p['legs']} legs, hit {p['hit_rate']:.0%} vs price {p['avg_implied']:.0%}, "
            f"edge {p['edge']*100:+.1f} pts{rng}, P/L ${p['pnl']:+.2f} at $1 a leg")


def window_email(window: pd.Series, legs: pd.DataFrame, parlay, track: dict) -> EmailMessage:
    lines = [BANNER, "", f"Week {int(window['week'])} - window {window['window_id']} (kickoff times ET).", ""]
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
    lines += [_track_line(n, t) for n, t in track.items()] or ["No graded legs yet."]
    lines += ["", BANNER, "This is a research experiment. Do not place bets based on this email."]
    msg = EmailMessage()
    msg["Subject"] = f"{BANNER} | Week {int(window['week'])} {window['window_id']} | {len(legs)} legs"
    msg.set_content("\n".join(lines))
    return msg


def weekly_email(table: dict, stop: dict) -> EmailMessage:
    lines = [BANNER, "", "Weekly grade summary (all logged legs, $1 a leg, 95% bootstrap range by game).", ""]
    for name, t in table.items():
        lines.append(_track_line(name, t))
        for m, x in t.items():
            if m != "pooled":
                lines.append(f"    {MARKET.get(m, m)}: {x['legs']} legs, hit {x['hit_rate']:.0%} vs price "
                             f"{x['avg_implied']:.0%}, P/L ${x['pnl']:+.2f}" + (" (too thin to read)" if x["thin"] else ""))
    lines += ["", f"Stop rule check (final only after Week 18): passing now = {stop['passing'] or 'none'}.",
              "GO needs pooled edge of 3+ points with the whole range above zero.", "", BANNER]
    msg = EmailMessage()
    msg["Subject"] = f"{BANNER} | Weekly grade summary"
    msg.set_content("\n".join(lines))
    return msg


def send(msg: EmailMessage, env, smtp_factory=smtplib.SMTP_SSL, outbox: Path = Path("logs/outbox")):
    if env.get("DRY_RUN") == "1":
        outbox = Path(outbox)
        outbox.mkdir(parents=True, exist_ok=True)
        path = outbox / f"{pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%f')}.eml"
        path.write_text(msg.as_string())
        return path
    missing = [k for k in ("GMAIL_USER", "GMAIL_APP_PASSWORD", "EMAIL_TO") if not env.get(k)]
    if missing:
        raise RuntimeError(f"email settings missing: {', '.join(missing)}")
    msg["From"], msg["To"] = env["GMAIL_USER"], env["EMAIL_TO"]
    try:
        with smtp_factory("smtp.gmail.com", 465) as s:
            s.login(env["GMAIL_USER"], env["GMAIL_APP_PASSWORD"])
            s.send_message(msg)
    except smtplib.SMTPException as e:  # never echo the server's reply (could quote credentials)
        raise RuntimeError(f"email send failed: {type(e).__name__}") from None
    return None
