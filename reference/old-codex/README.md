# Old Codex work (read-only copies)

Copied 2026-12-04 from the full old folder on gp4vp's Mac:
`~/iCloud Drive (Archive)/Documents/NFL-Prop_research/NFL_Research_Feasibility_Audit_v0.1/` (1.6 GB, ~15,000 files; not copied).

- `scripts/mvp1_f3d.py`, `tests/test_mvp1_f3d.py`: the F3D Jeffreys smoothed hit-rate method used by Step 2a.
- `docs/MVP1_F3D_*.md`: its reports and accepted conclusion.

The full folder also holds `PHASE_1D2_TWO_WEEK_CAPTURE_REPORT.md`, likely the 27 saved FanDuel games for Step 3 (not yet verified).

## outputs/phase1d2/ (added 2026-12-04, for Step 3)
- `data/odds/<game>/<snapshot>/response.json`: the 28 saved Odds API responses (Weeks 6–7, 2026), one per game, requested ~60 min before kickoff. All bookmakers; Step 3 uses FanDuel only.
- `acquisition_manifest.jsonl`: request/receipt times and SHA256 per file. `pilot_plan.json`: the frozen 28-game plan with each game's T−60 cutoff. `timing_gate_audit_20261031.json`: the old timing audit.
- `../docs/PHASE_1D2_TWO_WEEK_CAPTURE_REPORT.md`: the old capture report (27 timely, Houston–Jacksonville 53 s late).
- Scanned before committing: no API key in any file.
