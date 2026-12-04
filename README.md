# NFL Props Research Tool

Before each NFL kickoff window, emails 3–5 FanDuel player-prop legs where our estimated chance beats the chance FanDuel's price implies. Never places bets. See docs/SPEC.md.

## Folder map
- `docs/`: SPEC, PLAN, DECISIONS, STATUS. The source of truth.
- `reference/`: old ChatGPT/Codex work. Read-only. See reference/README.md.
- `CLAUDE.md`: rules Claude Code follows in this folder.
- `FIRST_PROMPT.md`: what to paste into Claude Code to start.
- `.env`: your Odds API key. Private. Never committed.

## Your setup checklist
1. Create an empty private GitHub repo (no README) and copy its URL.
2. Get the free key at the-odds-api.com. Open `.env` in TextEdit, paste it after `ODDS_API_KEY=`, save. Don't send the key in chat.
3. Open Claude Code in this folder and install superpowers. Type these two lines, one at a time:
   - `/plugin marketplace add obra/superpowers-marketplace`
   - `/plugin install superpowers@superpowers-marketplace`
   Restart Claude Code. If a line errors, paste the error to Claude Code and ask it to fix the install.
4. Paste the prompt from `FIRST_PROMPT.md`.
