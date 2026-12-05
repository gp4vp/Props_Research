import pandas as pd
import pytest

from props.mailer import BANNER, send, weekly_email, window_email

WINDOW = pd.Series({"window_id": "2026-12-06_1300", "week": 13})


def legs(n):
    return pd.DataFrame([dict(name=f"Player {i}", side="Over", line=50.5, market="receiving_yards", price=-110,
                              our_chance=.6, implied=.5, game_id=f"g{i}", reason=f"reason {i}") for i in range(n)])


TRACK = {"v1": {"pooled": {"legs": 10, "hit_rate": .6, "avg_implied": .5, "edge": .1, "pnl": 1.5,
                           "edge_range": [-.05, .2]}}}


def test_subject_and_body_say_paper_picks():
    m = window_email(WINDOW, legs(4), legs(2), TRACK)
    assert BANNER == "PAPER PICKS - DO NOT BET"
    assert BANNER in m["Subject"] and BANNER in m.get_content()
    w = weekly_email(TRACK, {"passing": [], "verdict": "CLOSE"})
    assert BANNER in w["Subject"] and BANNER in w.get_content()


def test_reason_line_per_leg():
    body = window_email(WINDOW, legs(3), None, TRACK).get_content()
    assert all(f"reason {i}" in body for i in range(3))
    assert "Player 0 - Over 50.5 receiving yards (-110)" in body


def test_fewer_than_3_legs_says_so():
    assert "Only 2 legs qualified" in window_email(WINDOW, legs(2), None, TRACK).get_content()
    assert "Nothing qualified" in window_email(WINDOW, legs(0), None, TRACK).get_content()


class FakeSMTP:
    sent = []

    def __init__(self, host, port):
        self.host, self.port = host, port

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def login(self, user, pw):
        self.creds = (user, pw)

    def send_message(self, msg):
        FakeSMTP.sent.append((self.creds, msg))


ENV = {"GMAIL_USER": "me@gmail.com", "GMAIL_APP_PASSWORD": "abcd efgh", "EMAIL_TO": "you@x.com"}


def test_send_uses_env_creds_and_no_password_in_message():
    m = window_email(WINDOW, legs(3), None, TRACK)
    send(m, ENV, smtp_factory=FakeSMTP)
    creds, msg = FakeSMTP.sent[-1]
    assert creds == ("me@gmail.com", "abcd efgh") and msg["To"] == "you@x.com"
    assert "abcd" not in msg.as_string()


def test_dry_run_writes_file(tmp_path):
    out = send(window_email(WINDOW, legs(3), None, TRACK), dict(ENV, DRY_RUN="1"), outbox=tmp_path)
    assert out.exists() and BANNER in out.read_text()


def test_missing_env_fails_without_echoing_secrets():
    with pytest.raises(RuntimeError) as e:
        send(window_email(WINDOW, legs(3), None, TRACK), {"GMAIL_APP_PASSWORD": "abcd efgh"}, smtp_factory=FakeSMTP)
    assert "abcd" not in str(e.value)
