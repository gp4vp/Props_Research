# Setup checklist (gp4vp, about 3 minutes, once)

Picks and the Tuesday summary arrive as **GitHub issues** in the Props_Research repo that @-mention you (@gp4vp). GitHub notifies you by email and in the GitHub app. No Gmail, no passwords.

Claude does everything else: pushes the schedule file, runs the test, and checks it worked.

## 1. Let GitHub accept the schedule file (1 minute) — DONE 2026-12-05
Claude starts this and gives you a one-time code.
1. Open https://github.com/login/device
2. Enter the code Claude gave you, then click **Continue** and **Authorize**.
3. Tell Claude "done".

## 2. Store the Odds API key in GitHub (1 minute) — DONE 2026-12-05
Claude is not allowed to handle API keys itself, even from the `.env` file, so this one is yours. It copies the key from `.env` into GitHub without showing it on screen.
1. Open the **Terminal** app (Cmd + Space, type "Terminal", press Enter).
2. Paste this whole line and press Enter:
   `cd ~/Documents/nfl-props-tool && ~/.local/bin/gh secret set ODDS_API_KEY --repo gp4vp/Props_Research --body "$(grep '^ODDS_API_KEY=' .env | cut -d= -f2-)"`
   (gh lives at `~/.local/bin/gh`, which isn't on Terminal's PATH, so the full path is used.)
3. You should see "✓ Set Actions secret ODDS_API_KEY". Tell Claude.

## Every week (about 5 minutes)
- A picks issue appears about 90 minutes before each kickoff window. Some say "Nothing qualified"; that's normal. Close the issues whenever you like; the record is kept in `logs/`.
- On Tuesday afternoon, read the summary issue.
- **These are paper picks. Do not bet on them.**
