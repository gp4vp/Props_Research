# Live nflverse receiving-yard data feasibility audit

**Audit time:** 2026-10-09 21:55:16.616020 UTC  
**Decision:** **CONDITIONAL GO** for a subsequent, bounded predictive *research design* after the conditions below are resolved. The present box-score sample is **not yet a defensible pregame prop-eligible prediction cohort**. No model, profit backtest, or recommendation was produced.

## Evidence and scope

This is a new verification, separate from the unchanged `RESEARCH_FEASIBILITY_ASSESSMENT.md` (which correctly described the earlier live audit as blocked). Six public [nflverse-data release assets](https://github.com/nflverse/nflverse-data/releases) were downloaded as raw Parquet: five `stats_player_week_{season}` files from the [`stats_player` release](https://github.com/nflverse/nflverse-data/releases/tag/stats_player) and `games.parquet` from the [`schedules` release](https://github.com/nflverse/nflverse-data/releases/tag/schedules). The official [nflreadpy loader documentation](https://nflreadpy.nflverse.com/api/load_functions/) identifies these as weekly player statistics and schedules. The files, exact source URLs, release IDs, upstream update times, local acquisition times, sizes, SHA256 checksums, Python and package versions, and audit-script checksum are recorded in `outputs/live_audit/manifest.json`. Release tags can change; the checksums identify this audit's actual bytes.

The analysis includes regular-season weeks only. A scheduled game counts as completed if both final scores exist **and** its game date precedes the audit UTC date. This conservative rule omits any same-day game. No missing values were invented. Rows with invalid joins, duplicate WR game keys, or null WR IDs are counted before exclusion from the preliminary table.

## Observed coverage

The five player files contain **80,396 rows** across regular and postseason, with **76,974 regular-season rows**. The common player schema has **150 columns** in all five files; the schedule has **46 columns**. Required fields, including source `game_id`, targets, receiving yards, schedule teams, dates and final scores, are present. The regular-season schedule contains **1,359 games**, of which **1,152** met the completed-game rule. The player file contains exactly those 1,152 completed game IDs. All **76,974/76,974** regular-season player rows match exactly one season/week/team/opponent schedule entry; **0** have a source `game_id` conflict. There are **0** nonnull-ID source player/game duplicates, **0** duplicate WR player/game rows, and **0** null-ID WR rows.

| Season | Player rows | Completed / scheduled games | Observed WR games | WR IDs | Zero-target WR rows | Missing WR yards / targets | Prior-yard feature available |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 17,981 | 271 / 271 | 2,387 | 239 | 291 (12.2%) | 0 / 0 | 2,148 (90.0%) |
| 2023 | 17,806 | 272 / 272 | 2,476 | 225 | 302 (12.2%) | 0 / 0 | 2,418 (97.7%) |
| 2024 | 18,130 | 272 / 272 | 2,441 | 236 | 345 (14.1%) | 0 / 0 | 2,386 (97.7%) |
| 2025 | 18,540 | 272 / 272 | 2,511 | 241 | 420 (16.7%) | 0 / 0 | 2,461 (98.0%) |
| 2026 | 4,517 | 65 / 272 | 617 | 197 | 104 (16.9%) | 0 / 0 | 583 (94.5%) |
| **Total** | **76,974** | **1,152 / 1,359** | **10,432** | — | **1,462 (14.0%)** | **0 / 0** | **9,996 (95.8%)** |

The **207 uncompleted 2026 fixtures** are future games at this extraction; the completed subset reaches week 5. The 2022 schedule and player file both have 271 regular-season games, so their coverage agrees on the games represented. Across all positions, **77 regular-season rows** have null `player_id` and `position` (18 in each full season, 5 in 2026); these do not enter the WR subset. The WR records cover every completed source game, with 5–13 WR rows per game. This does not prove all active WRs are present.

## Joins, identity, and outcome anomalies

The source `game_id` agrees with the team/opponent schedule join for every regular-season player row. Among WRs, one ID has two display names: `00-0038740` appears as **Jalen Moreno-Cropper** and **Jalen Cropper**. No WR display name maps to multiple IDs, no WR ID is assigned another position in these files, and no WR ID is assigned two teams in the same season/week. These are consistency checks, not proof that the source IDs identify every eligible player.

Two WR rows have **zero targets and nonzero receiving yards**: Isaiah Bond, 2025 week 16, 21 yards; Deebo Samuel Sr., 2026 week 3, 80 yards. These may have legitimate scoring explanations or source errors; they need play-level or official box-score reconciliation before any target-conditioned analysis. Negative receiving-yard values occur in **64 WR rows** and are retained as possible valid outcomes. Zero-target rows are retained rather than silently removed.

## Temporal check and remaining leakage risk

`prior_5_avg_yards` and `prior_5_avg_targets` use `shift(1)` within player ID after sorting by game date; the opponent proxy shifts defense game totals by one game. Seven synthetic tests now cover the lag values, current-outcome perturbation, schedule mismatch, source game-ID conflict, duplicates, and uncompleted games. On live data there are **0** same-date repeat rows for a WR ID and **0** same-date repeat games for a defense; the runner blanks lag values if either condition arises. The two same-game outcomes (`receiving_yards`, `targets`) remain in the preliminary export as labeled outcomes and must never be used as current-game predictors.

This establishes **row-order leakage protection only**. Prior game values in these files are retrospectively finalized and can include later corrections. Their historical publication state at each kickoff was not recovered. The opponent proxy aggregates observed WR records, so an omitted WR row would understate yards allowed; it is not a coverage/scheme measurement. `previous_games` and the lag windows carry across season boundaries by player ID; whether an offseason reset is appropriate is an experiment design choice. The current data cannot certify injury, roster/depth-chart, venue/weather forecast, or other point-in-time features.

## Issues and conditions before predictive research

1. **Player-universe selection (blocking):** The data contain 1,462 observed zero-target WR games, but a postgame player-stat file cannot define the complete pregame slate of active/prop-eligible receivers, DNPs, or players with no box-score row. Build and audit a timestamped eligibility universe or explicitly restrict the research question to *observed-stat-row* prediction, which has selection bias.
2. **Historical information availability (blocking for prospective claims):** The raw stats are final retrospectively corrected files. Set a precommitted decision time and identify which lagged inputs were actually published by then; do not describe a retrospective reconstruction as true forward validation.
3. **Outcome exceptions (investigate):** Reconcile the two zero-target/nonzero-yard WR rows and define handling of laterals, DNPs, cancellations, and stat corrections without changing values silently.
4. **Opponent feature quality:** The current WR-yards-allowed proxy is incomplete if the underlying WR universe is incomplete. Audit team-game totals against a trustworthy aggregate before using it as a feature.
5. **2026 partial coverage:** Only 65 of 272 scheduled regular-season games were completed in this snapshot. Do not compare raw 2026 counts with full seasons or treat completed early-2026 games as prospective validation.
6. **Historical experiment protocol:** Fix chronological train/validation/test boundaries and candidate-universe rules before evaluating performance. Injury, FTN/participation, weather and odds were outside this data audit and remain unverified.

The original runner had no persisted live source bytes/checksums, did not separate future schedule fixtures, did not check the player file's `game_id`, and had no null-ID or name-consistency diagnostics. It also produced a defense proxy from retained WR rows without quantifying possible universe gaps. The revised runner records these checks and exposes the proxy's limitation; it does not resolve the underlying candidate-universe or point-in-time problems.

## Decision and next actions

**CONDITIONAL GO:** The free nflverse files are a reliable foundation for historical **completed-game outcome and join reconstruction**: schema is stable, target fields are complete in observed WR rows, and schedule links are exact in this snapshot. **Do not start the predictive experiment yet.** First define and audit an eligible player-game universe and pregame data-availability policy, reconcile the two outcome exceptions, and decide whether the opponent proxy is usable. If those gates pass, register the chronological protocol before any model work. No paid data purchase is required for these checks.

### Reproduction

Use Python 3.9.7 and `requirements-lock.txt` in an isolated virtual environment. Retain the six raw files and verify their hashes against `manifest.json`; then run:

```sh
python -m unittest discover -s tests -v
python scripts/audit_player_games.py --raw-dir data/raw --output outputs/live_audit
```

The live audit command and **7/7** synthetic tests passed on this snapshot. Audit outputs are `audit.json`, `manifest.json`, and `wr_player_games_preliminary.csv`. The preliminary CSV is an audit artifact, not an approved modeling dataset.
