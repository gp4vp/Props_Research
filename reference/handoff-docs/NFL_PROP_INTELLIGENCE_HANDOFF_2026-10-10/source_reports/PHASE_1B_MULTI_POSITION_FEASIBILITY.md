# Phase 1B — multi-position feasibility and readiness

**Evidence cut-off:** the six immutable local parquet byte sequences acquired 2026-10-09 21:55 UTC in `outputs/live_audit/manifest.json`; regular-season games dated before 2026-10-09 with final scores. The 2026 season is partial (65 completed games). Phase 1B calculations ran 2026-10-10 UTC. This report preserves the Phase 1A reports and outputs.

## Executive finding

**NO-GO for starting a historical pregame predictive experiment today.** The outcome records are suitable for descriptive historical research, but a pregame eligible and sportsbook offered player-game population has not been reconstructed. Retrospectively finalized stats also lack historical publication vintages. The next *data gate* is feasible using free sources; no model or betting analysis was run.

**First market to investigate after the gate: QB passing yards.** The saved data have a complete passing-yard and attempts field in 2,772 observed QB rows, a smaller candidate pool (131 IDs) and fewer zero-attempt rows (118/2,772, 4.3%) than the zero-opportunity rates in RB rushing (1,078/6,536, 16.5%), WR receiving (1,462/10,432, 14.0%), and TE receiving (608/5,228, 11.6%). This supports *audit tractability*, not predictive accuracy or profitability. QB starters, backup participation, emergency third QBs, DNPs, and offered props still require a true pregame cohort. The official [emergency third-QB rule](https://www.nfl.com/_amp/nfl-emergency-third-quarterback-rule-questions-and-answers) makes simple active/inactive flags especially inadequate for QB analysis.

## Phase 1A verification

`scripts/audit_phase1b.py` checks the six SHA256 hashes against the untouched Phase 1A manifest, reads the parquet files independently of the Phase 1A runner, filters regular seasons and completed games, and validates each player row's game, season, week, team, and opponent. It reproduces **76,974** regular-season rows, **1,152** completed games, **10,432** observed WR rows, and **zero invalid joins**. Phase 1A's seven synthetic tests pass again. These facts certify internal consistency of these saved bytes only; neither actual active-player completeness nor historical publication state follows from them. The 77 null-ID rows across all positions have null position and are excluded from the four position cohorts.

| Market | Observed rows | 2022 / 2023 / 2024 / 2025 / 2026 rows | IDs | Missing outcome / opportunity | Zero outcome | Zero opportunity | Negative outcome | Same-week dual-team IDs |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| QB passing yards | 2,772 | 633 / 663 / 664 / 664 / 148 | 131 | 0 / 0 | 171 | 118 | 8 | 0 |
| RB rushing yards | 6,536 | 1,581 / 1,474 / 1,536 / 1,575 / 370 | 281 | 0 / 0 | 1,160 | 1,078 | 112 | 0 |
| WR receiving yards | 10,432 | 2,387 / 2,476 / 2,441 / 2,511 / 617 | 436 | 0 / 0 | 2,448 | 1,462 | 64 | 0 |
| TE receiving yards | 5,228 | 1,207 / 1,188 / 1,223 / 1,287 / 323 | 220 | 0 / 0 | 1,144 | 608 | 28 | 0 |

Each position has a row in all 1,152 completed games, but this **does not** mean each eligible player has a row. There are no duplicate nonnull player/game IDs and no duplicate rows within the four markets. Across the full sample, 52 QB IDs, 109 RB IDs, 158 WR IDs, and 72 TE IDs occur on multiple teams; these mostly span seasons and are not automatically errors. The machine-readable audit separately counts same-season team changes and name variations. Position does not change for these IDs in the saved weekly files; this does not certify external roster positions or sportsbook classification. One WR ID has two display names, as Phase 1A reported.

## Market-specific interpretation

* **QB passing:** `passing_yards` and `attempts` are complete on observed rows. The 118 zero-attempt QB rows include backups and special situations; a QB with a passing prop must not be inferred from an observed QB row. Negative passing yards are retained. Passing yards are gross player passing yards; sack yardage is a separate field, so sportsbook definitions need explicit comparison.
* **RB rushing:** `rushing_yards` and `carries` are complete on observed RB rows. Zero-carry rows are common, and some RBs participate only as receivers. QB and WR carries also exist, so a team rushing total is not an RB-only total. Negative rushing outcomes remain valid.
* **WR receiving:** 2,448 observed rows have zero receiving yards; 1,462 have zero targets. Two legitimate lateral outcomes have receiving yards without targets or receptions. Restricting to targeted players would induce postgame selection bias and exclude valid yards.
* **TE receiving:** The sample is about half the WR count, with 608 zero-target rows. Blocking and special-teams participation may create active TE games absent from a stats file. Position labels may differ from lineups and books; this needs cross-source comparison.
* **Shared receiving:** RB, WR, and TE rows contribute 74,071, 341,498, and 117,182 receiving yards respectively; other positions contribute another 2,820. Position-specific receiver production is therefore not total team receiving production.

## Exceptional receiving outcomes

The [official Bills–Browns gamebook](https://static.www.nfl.com/image/upload/v1766392526/gamecenter/f8d90050-311e-11f0-b670-ae1250fadad1.pdf) records a Shedeur Sanders pass to Mecole Corley, a lateral to Isaiah Bond, and Bond's **0 targets, 0 receptions, 21 receiving yards** in 2025 Week 16. The [official Cardinals–49ers gamebook](https://static.www.nfl.com/image/upload/v1790594138/gamecenter/aa29c59c-4feb-11f1-abca-2c54536568a9.pdf) records a Brock Purdy completion to Mike Evans followed by a lateral to Deebo Samuel Sr.; Samuel has **0 targets, 0 receptions, 80 receiving yards and a receiving TD** in 2026 Week 3. The [NFL Guide for Statisticians](https://www.nflgsis.com/gsis/documentation/stadiumguides/guide_for_statisticians.pdf) assigns receiving yards after a pass-play lateral to the second player without assigning a reception. Preserve both outcomes. Target and reception features are distinct from the receiving-yard label, and a zero-target filter would wrongly erase these two positive outcomes. Book settlement for such plays still needs the relevant house rule and timestamped market record.

## Defensive aggregate check

Phase 1A's opponent `WR-yards-allowed` is the sum of **observed WR rows** by opposing team-game. Against the same saved player source aggregated across **all positions**, WR yards are lower in 2,300 of 2,304 team-games, equal in four, and never higher. WR yards total **341,498** versus **535,571** receiving yards by all positions, a **194,073-yard** gap. This gap is expected in large part because RBs, TEs, and other positions catch passes; it is **not** a direct estimate of missing WR records. As a within-source reconciliation, all-position receiving yards equal all-player gross passing yards in **2,303/2,304** team-games. The sole exception is **2022 Week 16 IND vs LAC, one yard**: the saved Nick Foles row has 144 passing yards, while all saved IND receivers sum to 143. The [official gamebook](https://static.www.nfl.com/image/upload/v1677628180/gamecenter/ba110bac-d24c-11ec-b23d-d15a91047884.pdf) gives Foles and the IND receiving total **143**. Thus the saved QB passing label disagrees with this official record; the cause of the difference is not yet known. This is near-complete internal reconciliation, with one independently confirmed source discrepancy. `WR-yards-allowed` can measure observed production against WR-labeled players; it does not measure overall pass defense, coverage scheme, or completeness of the pregame WR population. No defensive feature was built in Phase 1B.

## Decision gates before the first experiment

1. Acquire and checksum free weekly rosters, official gamebook inactives/DNPs, and postgame snap or participation records for a bounded multi-week sample; quantify overlap and missing zero-production rows by position. An official gamebook already demonstrates active DNP quarterbacks with no saved weekly stat row; see the population assessment.
2. Define the prediction timestamp and prove each candidate roster, injury, starter, schedule, and lagged-stat value was available by then. Archive prospective snapshots if historical vintages cannot be recovered.
3. Define the actual research population. A sportsbook-offered cohort cannot be claimed without timestamped prop menus. Free historical menus and settlement rules were not verified; this blocks sportsbook-relevant and profitability claims.
4. Investigate the one-yard Nick Foles source discrepancy and cross-check more sampled team/game totals against official gamebooks. Treat any statistical correction according to a declared label vintage; do not overwrite the saved row.

## Reproduction and scope

From this directory: `python3 -m unittest discover -s tests -v` and `python3 scripts/audit_phase1b.py --raw-dir data/raw --manifest outputs/live_audit/manifest.json --output outputs/phase1b/audit.json`. The output JSON includes per-season counts, transfers, nulls, zeros, negative values, team totals, and input SHA256 values. Source release URLs, versions, upstream update metadata, and local acquisition timestamps remain in the Phase 1A manifest. Source claims about update cadence are documented separately in the point-in-time matrix. This audit makes no forecast or wager recommendation.
