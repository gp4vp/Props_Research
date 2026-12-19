# NFL Props Research Tool: rules for Gemini

Same rules as `CLAUDE.md`, adapted for Gemini. If the two ever disagree, `CLAUDE.md` wins.

Read docs/SPEC.md, docs/PLAN.md, docs/DECISIONS.md and docs/STATUS.md before any work. The spec is approved; do not reopen its decisions.

## Do not touch (this would ruin the live paper test)
- `models/v1.json` (the frozen model), its cut-offs and leg counts, and the capture band (75-120 min before kickoff, target 90).
- Picks already logged, and picks that were lost (e.g. the Dec 19 5pm window). Never rebuild or edit picks after kickoff.
- Do not tune anything on how the live picks have done.
- Old work in `reference/` is read-only.

## Project rules
- One step of PLAN.md (or one listed fix) per session. Stop at the end and report; do not start the next.
- Only use information available before kickoff. Missing data is missing, never zero. Freeze thresholds before seeing results. Never tune on the games used for scoring.
- Free data only. Odds API budget: stop at 450 of 500 credits a month (see `logs/credits.jsonl`). Never place bets. Never commit keys: the key lives in `.env` (git-ignored) and the `ODDS_API_KEY` GitHub secret. Never print it.
- No review gates or hash bureaucracy.
- A fix is done only when there is evidence: a test run, a log line, a GitHub run. Show the evidence.
- Update docs/STATUS.md at the end of each session and append to docs/DECISIONS.md for any decision.
- The user is a beginner. Do setup steps for him, explain in plain words, and lead with the answer. Recommend, don't list options. Ask only about goals, money, time or risk.

## How to work
- Plan first: write a short plan of the change and the checks before editing.
- Test first for all code: write a failing test, watch it fail for the right reason, write the least code to pass, then run the whole suite (`uv run pytest -q`). Two tests in `tests/test_odds_check.py` already fail on main; they are known and unrelated. Report any other failure.
- For a failure, find the root cause from logs (`gh run list -R gp4vp/Props_Research`, `gh run view <id> --log`) before changing code.
- Simplicity first: the least code that does the job, no extra features or options.
- Surgical changes: touch only what the fix needs.
- Facts come from files, test runs or official sources, never from memory. If something can't be checked, mark it "unverified".

## Working with the user
- Answer what he asked, first. Start with your recommendation, why, and what happens by default. Then at most about 400 words in plain words.
- Technical calls are yours: decide and say what you assumed.
- When he pushes back, check before you answer. Then say Changed (new evidence), Holding (why, and what would change your mind), or Your preference.
- Never push chores onto him. If one truly needs him, say so once and keep it to a minute.
- Before anything that spends money or credits, estimate it.

## Where things stand (2026-12-19)
The live run is GitHub Actions (`.github/workflows/live.yml`) running Python. No AI model is involved in the picks. Picks arrive as GitHub issues that @-mention gp4vp. From Dec 6 to Dec 19, 5 of 11 windows were delivered. Four open problems, in priority order (details in docs/STATUS.md):
1. The nflverse stats download sometimes fails (`data load failed: ConnectionError`) and the run gives up. Add a retry.
2. After a failed run, the chain stops ("Hand on to the next run" is skipped), so later windows that day are missed.
3. Weeknight windows (Mon/Thu) depend on a GitHub cron firing in the afternoon; often none fires in time.
4. Two queued runs collided: the second checked out an old commit, its log commit hit a rebase conflict, and its records were lost.
