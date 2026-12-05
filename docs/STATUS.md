# STATUS — NFL Props Research Tool

**Updated:** 2026-12-04 (night)

**Where we are:** Step 3 was NO-GO (unclear). gp4vp chose a free, paper-only live test through Week 18 (Step 5, built small; Step 4's delivery and pick log are folded in). **The Step 5 code is built and tested. It goes live once gp4vp finishes the setup checklist (`docs/SETUP_CHECKLIST.md`).** Target: the first capture before the Sunday Dec 6, 1pm ET window (Week 13). If setup isn't done in time, the next window is picked up automatically.

**How it runs (GitHub Actions, free, laptop can be off):**
- Every 15 minutes in game hours it checks the nflverse schedule. When a kickoff window is 75–120 minutes away and not yet captured, it:
  - saves the FanDuel lines (3 credits per game, plus 2 per window for total and spread);
  - logs picks for v1, v0-candidate, the LinesMate rule and the Favorites rule (same number of legs each);
  - posts 3–5 v1 legs and a parlay as a **GitHub issue** that @-mentions gp4vp, marked "PAPER PICKS - DO NOT BET".
- It grades every day at 6:17am ET from nflverse, and posts the weekly summary issue on Tuesday at 4:17pm ET.
- Everything is committed to `logs/` in the repo:
  - `picks.csv`: every pick and its grade;
  - `summary.json`: the running table and the stop-rule check;
  - `credits.jsonl`: every API call and its cost;
  - `captures.jsonl` and `runs.jsonl`: what ran and when;
  - `odds/`: the saved lines.
- Credit cap: a paid call is skipped if it would take the month past 400. December estimate is ~230; 1 used so far.

**Stop rule (pre-registered):** after Week 18, GO only if a strategy's pooled edge is ≥ 3 points with its whole 95% range above 0. Otherwise close the project.

**What exists:**
- Live code: `props/live_odds.py`, `live_picks.py`, `live_grade.py`, `live_state.py`, `notify.py`, `live_run.py`.
- Scripts: `scripts/live_run.py`, `scripts/live_grade.py`.
- Workflow: `.github/workflows/live.yml`.
- Earlier steps: data refresh, the Step 2 backtests, frozen v1 (`models/v1.json`), and the Step 3 real-price test.
- 129 automated tests.

**Live status (2026-12-05 01:28 UTC):** the schedule is pushed and active. The test run passed (green) and created issue #2, which @-mentions gp4vp. The first test run created issue #1 but failed at the log-save step (no `logs/` folder yet); that is fixed in `8f87fb8`.

**Still needed from gp4vp:** the `ODDS_API_KEY` secret is **not set yet** (`gh secret list` is empty). Paste the one command in `docs/SETUP_CHECKLIST.md` step 2 (gh is at `~/.local/bin/gh`). Without it, Sunday's capture fails safely: no credits are spent, and the failure is recorded in the logs.

**Weekly (about 5 minutes):** check that the picks issues appeared and skim the Tuesday summary issue.

**Next:** go live; the final read after Week 18 is graded (around Jan 12).
