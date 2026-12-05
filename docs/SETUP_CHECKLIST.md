# Setup checklist (gp4vp, about 15 minutes, once)

Do these in order. Finish by **Sunday Dec 6, 11:00am ET** to catch the 1pm games.

## 1. Let GitHub accept the schedule file (2 minutes)
GitHub blocked the schedule file because this Mac's GitHub login can't add workflow files yet.
1. Open the **Terminal** app (press Cmd + Space, type "Terminal", press Enter).
2. Paste this and press Enter:
   `gh auth refresh -h github.com -s workflow`
3. It shows an 8-character code and opens your browser (if it doesn't, press Enter).
4. In the browser, enter the code and click **Authorize**.
5. Tell Claude "done": Claude pushes the schedule file.

## 2. Make a Gmail app password (5 minutes)
This is a special 16-letter password just for this tool. Your normal Gmail password is never used.
1. Open https://myaccount.google.com/security and sign in.
2. Under "How you sign in to Google", turn on **2-Step Verification** if it's off (follow Google's steps; you need your phone).
3. Open https://myaccount.google.com/apppasswords
4. Type a name, e.g. `props tool`, and click **Create**.
5. Google shows a 16-letter password in a yellow box. **Copy it** (keep the tab open for step 3). You won't see it again, but you can always make a new one.

## 3. Add 4 secrets in GitHub (5 minutes)
1. Open https://github.com/gp4vp/Props_Research/settings/secrets/actions
2. Click **New repository secret** four times, once for each row below. **Name** must match exactly, then paste the **Secret** and click **Add secret**.

| Name | Secret |
|---|---|
| `ODDS_API_KEY` | Your Odds API key: the text after `ODDS_API_KEY=` in the `.env` file in the project folder (open it with TextEdit). |
| `GMAIL_USER` | Your Gmail address, e.g. `you@gmail.com` |
| `GMAIL_APP_PASSWORD` | The 16-letter app password from step 2 (spaces are fine) |
| `EMAIL_TO` | Where the picks should go (can be the same Gmail address) |

## 4. Send yourself a test email (2 minutes)
1. Open https://github.com/gp4vp/Props_Research/actions/workflows/live.yml
2. Click **Run workflow** (right side) → leave "test-email" selected → click the green **Run workflow**.
3. Wait about 1 minute. A green tick means it worked: you should get an email titled **"PAPER PICKS - DO NOT BET | test email from the props tool"** (check spam the first time; if it's there, mark it "Not spam").
4. A red cross means something is wrong: tell Claude and it will read the log.

## Every week (about 5 minutes)
- Picks emails arrive about 90 minutes before each kickoff window. Some windows may say "Nothing qualified"; that's normal.
- On Tuesday afternoon, read the summary email.
- **These are paper picks. Do not bet on them.**
