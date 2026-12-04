# NFL Props Research Tool

Read docs/SPEC.md, docs/PLAN.md, docs/DECISIONS.md and docs/STATUS.md before any work. The spec is approved; do not reopen its decisions.

- One step of PLAN.md per session. Stop at the end of the step and report; do not start the next.
- Only use information available before kickoff. Missing data is missing, never zero. Freeze thresholds before seeing results. Never tune on the games used for scoring.
- Free data only. Odds API budget: stop at 450 of 500 credits a month. Never place bets. Never commit keys; the key lives in `.env` (git-ignored). Never print it.
- No review gates or hash bureaucracy.
- A step is done only when the "check it worked" items in PLAN.md have evidence. Show the evidence.
- Update docs/STATUS.md at the end of each step and append to docs/DECISIONS.md for any decision.
- The user is a beginner. Do setup steps for him, explain in plain words, and lead with the answer. Recommend, don't list options. Ask only about goals, money, time or risk.
- Use the superpowers skills: writing-plans at the start of each step, test-driven-development for code, systematic-debugging for failures, verification-before-completion before calling a step done.
- Old work lives in `reference/` and is read-only: do not edit it.

## Working principles (in the spirit of the Karpathy-style guidelines)
- Think before coding: state assumptions, and ask when something that depends on goals, money, time or risk is unclear.
- Simplicity first: write the least code that does the job. No extra features, options or abstractions that PLAN.md doesn't ask for.
- Surgical changes: touch only what the current step needs. Don't tidy or rewrite unrelated code.
- Goal-driven: turn each task into a check you can run, then loop until the check passes.
