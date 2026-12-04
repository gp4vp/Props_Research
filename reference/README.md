# Reference: old work (read-only)

## Here now
- `NFL_Research_Feasibility_Audit_v0.1.zip`: early audit. Has the nflreadpy loaders, lagged-feature code and 4 leakage/duplicate tests. Reuse these.
- `handoff-docs/`: Oct 10 and Oct 19 handoff notes. Background only. They describe F3D (the smoothed "Jeffreys" hit rate) but contain no code or data.

## Still missing (needed for Step 3)
- The Codex repository or folder with the MVP1_F3D code.
- The Phase 1D.2 outputs: saved FanDuel lines for 27 games, 2026 Weeks 6–7, captured 60 minutes before kickoff.
- Once found, put them in `reference/old-codex/`. They cannot be recreated cheaply.

## Useful facts from the old notes
- F3D kept the Jeffreys (smoothed) historical rate as the transparent baseline. A Normal-distribution challenger was not promoted: worse calibration in 8 of 12 cells.
- The old work already looked at 2024 and 2025 data, so those years are not clean validation.
- The old audit counted 76,974 weekly stat rows and 1,152 completed games as of Oct 9, 2026. Step 1 re-checks against this.
- Free-tier FanDuel prop coverage on the Odds API was never confirmed.
