import pandas as pd
import pytest

from props.notify import BANNER, post_issue, weekly_note, window_note

WINDOW = pd.Series({"window_id": "2026-12-06_1300", "week": 13})
ENV = {"GITHUB_TOKEN": "ghs_SECRET123", "GITHUB_REPOSITORY": "gp4vp/Props_Research"}


def legs(n):
    return pd.DataFrame([dict(name=f"Player {i}", side="Over", line=50.5, market="receiving_yards", price=-110,
                              our_chance=.6, implied=.5, game_id=f"g{i}", reason=f"reason {i}") for i in range(n)])


TRACK = {"v1": {"pooled": {"legs": 10, "hit_rate": .6, "avg_implied": .5, "edge": .1, "pnl": 1.5,
                           "edge_range": [-.05, .2]}}}


def test_title_and_body_say_paper_picks_and_mention_owner():
    for title, body in [window_note(WINDOW, legs(4), legs(2), TRACK),
                        weekly_note(TRACK, {"passing": [], "verdict": "CLOSE"})]:
        assert BANNER == "PAPER PICKS - DO NOT BET"
        assert BANNER in title and BANNER in body and body.startswith("@gp4vp")


def test_reason_line_per_leg():
    _, body = window_note(WINDOW, legs(3), None, TRACK)
    assert all(f"reason {i}" in body for i in range(3))
    assert "Player 0 - Over 50.5 receiving yards (-110)" in body


def test_fewer_than_3_legs_says_so():
    assert "Only 2 legs qualified" in window_note(WINDOW, legs(2), None, TRACK)[1]
    assert "Nothing qualified" in window_note(WINDOW, legs(0), None, TRACK)[1]


class Resp:
    def __init__(self, status, body=None):
        self.status_code, self._b = status, body or {}

    def json(self):
        return self._b


def test_post_issue_uses_token_header_not_body():
    calls = []

    def post(url, headers=None, json=None, timeout=None):
        calls.append((url, headers, json))
        return Resp(201, {"html_url": "https://github.com/gp4vp/Props_Research/issues/1"})
    url = post_issue(("t " + BANNER, "@gp4vp body"), ENV, post=post)
    assert url.endswith("/issues/1")
    u, h, j = calls[0]
    assert u == "https://api.github.com/repos/gp4vp/Props_Research/issues"
    assert h["Authorization"] == "Bearer ghs_SECRET123" and "SECRET" not in str(j)


def test_failed_post_raises_without_token():
    with pytest.raises(RuntimeError) as e:
        post_issue(("t", "b"), ENV, post=lambda *a, **k: Resp(403))
    assert "403" in str(e.value) and "SECRET" not in str(e.value)


def test_missing_env_fails_clearly():
    with pytest.raises(RuntimeError, match="GITHUB_TOKEN"):
        post_issue(("t", "b"), {"GITHUB_REPOSITORY": "x/y"})


def test_dry_run_writes_file(tmp_path):
    out = post_issue(window_note(WINDOW, legs(3), None, TRACK), {"DRY_RUN": "1"}, outbox=tmp_path)
    assert out.exists() and BANNER in out.read_text()
