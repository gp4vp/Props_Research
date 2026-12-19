# STATUS — NFL Props Research Tool

**Updated:** 2026-12-19 (evening)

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

**Setup complete (2026-12-05 01:32 UTC):** the `ODDS_API_KEY` secret is set (confirmed with `gh secret list`). Nothing further is needed from gp4vp. The key is first used by the Sunday Dec 6 capture, around 16:00–16:45 UTC (11:00–11:45am ET).

**Weekly (about 5 minutes):** check that the picks issues appeared and skim the Tuesday summary issue.

**Incident 2026-12-06 (1pm window missed):** GitHub's scheduler dropped every capture run in the 1pm band (no run fired 11:00am-2:17pm ET; the 6:17am grading job arrived 8 hours late). No issue, no email, 0 credits spent. The code was fine. A manual run at 2:21pm ET captured the 4pm window (issue #3, 14 credits; month: 15 used, 485 left). Fix `2d4ec56`: a run that starts waits on the runner (up to 330 min) for the next capture, then starts the next run itself; the GitHub timers are now only starters. A waiting run was started at 2:28pm ET for the Sunday night window.

**Needed from gp4vp (money):** waiting uses runner time. December is estimated at ~6,000 minutes, against ~2,000 included free on a private repo (GitHub: $12/month at $0.006/min). With no payment method, runs are blocked once that is used up (estimated around Dec 13-17). Choose: make the repo public (free), pay about $24 once for December, or cap waits (free, but windows will be missed again).

**Known, pre-existing:** 2 tests in `tests/test_odds_check.py` (old Step 3 checker, not used by the live run) fail on main before and after this fix.

**Check 2026-12-19:** 5 of 11 windows delivered since Dec 6 (issues #3-#7). Missed: Dec 6 1pm, Dec 7 MNF, Dec 10 TNF, Dec 13 night, Dec 14 MNF. Dec 13 4pm: lines bought, data load failed, no email. Dec 19 5pm: the first try failed on the data load; the queued retry posted #7, but its log commit hit a rebase conflict, so those picks are not in `picks.csv` (do not rebuild them). Credits: 70 used, 430 left. Runs not blocked by GitHub so far. Open fixes: (1) retry the nflverse data load; (2) keep the chain going after a failed run; (3) start weeknight chains earlier; (4) stop queued runs from losing their log commit. `GEMINI.md` added so Gemini can take over with the same rules.

**Next:** go live; the final read after Week 18 is graded (around Jan 12).
