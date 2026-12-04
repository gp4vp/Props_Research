# Phase 1C — historical population reconstruction

**Scope:** 12 completed regular-season games, three from each of 2022, 2023, 2024 and 2025. Phase 1A/1B files and reports were preserved. No model, predictive backtest, profit analysis, subscription, or UI was made.

## Selection, sources, and reproducibility

The selection was fixed before reading player outcomes: within each completed 2022–25 season, split regular-season games into weeks **1–6, 7–12, 13–18**; choose the game with the lexicographically smallest SHA256 of `phase1c-v1|` plus `game_id` in each band, breaking a hash tie by `game_id`. The candidate set and ranking use only season, week, game type and ID. Final-score presence is checked **after selection** to verify completion, never to screen candidates. The saved Phase 1A schedule SHA256 is verified. The 2026 partial season was excluded so that a single early-season window did not displace a full-season stratum. This is a small deterministic sample, not an estimate of league-wide missingness. The test changes every final score value and removes unselected scores; the same 12 games remain selected.

| Season | Weeks | Official gamebook | Market-position active | Active without stat row |
|---|---|---|---:|---:|
| 2022 | 1–6 | [TB at PIT, W6](https://static.www.nfl.com/image/upload/v1677628131/gamecenter/7ae97d89-d24c-11ec-b23d-d15a91047884.pdf) | 28 | 3 |
| 2022 | 7–12 | [HOU at LV, W7](https://static.www.nfl.com/image/upload/v1677628136/gamecenter/95732d34-d24c-11ec-b23d-d15a91047884.pdf) | 26 | 4 |
| 2022 | 13–18 | [TB at SF, W14](https://static.www.nfl.com/image/upload/v1677628158/gamecenter/ba102f4c-d24c-11ec-b23d-d15a91047884.pdf) | 29 | 4 |
| 2023 | 1–6 | [PHI at NE, W1](https://static.www.nfl.com/image/upload/v1695749755/gamecenter/b07c848a-f053-11ed-b4a7-bab79e4492fa.pdf) | 26 | 6 |
| 2023 | 7–12 | [JAX at PIT, W8](https://static.www.nfl.com/image/upload/v1704923021/gamecenter/b07e79c9-f053-11ed-b4a7-bab79e4492fa.pdf) | 27 | 6 |
| 2023 | 13–18 | [DET at NO, W13](https://static.www.nfl.com/image/upload/v1701687688/gamecenter/cbae1b9e-f053-11ed-b4a7-bab79e4492fa.pdf) | 27 | 4 |
| 2024 | 1–6 | [GB at TEN, W3](https://static.www.nfl.com/image/upload/v1727092843/gamecenter/7d407e88-1312-11ef-afd1-646009f18b2e.pdf) | 28 | 6 |
| 2024 | 7–12 | [HOU at DAL, W11](https://static.www.nfl.com/image/upload/v1732015858/gamecenter/ae9d82c3-1312-11ef-afd1-646009f18b2e.pdf) | 27 | 5 |
| 2024 | 13–18 | [DAL at PHI, W17](https://static.www.nfl.com/image/upload/v1735560101/gamecenter/45c22ed9-1313-11ef-afd1-646009f18b2e.pdf) | 27 | 6 |
| 2025 | 1–6 | [NO at SEA, W3](https://static.www.nfl.com/image/upload/v1758541359/gamecenter/f688c437-311e-11f0-b670-ae1250fadad1.pdf) | 29 | 4 |
| 2025 | 7–12 | [NE at CIN, W12](https://static.www.nfl.com/image/upload/v1763985648/gamecenter/f81518bd-311e-11f0-b670-ae1250fadad1.pdf) | 26 | 2 |
| 2025 | 13–18 | [NO at TB, W14](https://static.www.nfl.com/image/upload/v1765193310/gamecenter/f8982a63-311e-11f0-b670-ae1250fadad1.pdf) | 28 | 5 |

Free source bytes are retained separately under `data/phase1c/raw/`: 12 official NFL gamebooks, four nflverse weekly-roster assets, four PFR-derived snap-count assets, four season-level roster assets (acquired first, not used for game-week status), five injury assets, and two official inactive-page HTML captures. `outputs/phase1c/acquisition_manifest.json` stores source URL, UTC retrieval, GitHub release/asset IDs and update time where applicable, size, and SHA256 for each. The gamebook parser reads only the page-one lineup, substitution, did-not-play, and not-active sections; it matches team, jersey and surname against that week's roster `gsis_id`. Five wrapped surnames require a unique jersey-plus-surname-prefix match; these are marked in the row-level output. Snap counts join by PFR ID, then exact team/name, then a unique team/surname/first-two-letter match. The source PDFs and row-level reconciliation are retained for review. A visual check of a 2022 and 2025 roster panel confirmed the parser's page layout.

## Reconstructed population and coverage gaps

Across 24 team-games the final weekly rosters have **1,152 `ACT`** and **156 `INA`** player-weeks. All **1,308** match the official gamebooks one-for-one; zero official entries or `ACT`/`INA` weekly roster IDs are unmatched, and there are zero status disagreements in this sample. The gamebooks classify the 1,152 active entries as **1,127 in lineup/substitutions** and **25 did not play**. The weekly roster also contains 636 other status rows (practice squad `DEV` 364, reserve `RES` 197, cut `CUT` 46, retired `RET` 27, two other codes). Those other statuses are **not** included in the game-day active/inactive denominator; they are not assumed to have been rostered at a particular pregame timestamp. Gamebook and roster statuses are final retrospective labels, not certified 60-minute snapshots.

For the four markets, use **weekly roster primary position** as the population classification, then retain statistical and gamebook position disagreements explicitly:

| Roster position / market | Gamebook active | Inactive | Active DNP | Positive-snap participants | Active with stat row | Active without stat row | Of missing: positive snaps | Observed stat rows with zero opportunity | Roster/stat position disagreements |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| QB passing | 51 | 13 | 14 | 37 | 36 | **15 (29.4%)** | 1 | 2 | 2 |
| RB rushing | 81 | 12 | 0 | 81 | 72 | **9 (11.1%)** | 9 | 14 | 4 |
| WR receiving | 125 | 14 | 0 | 125 | 109 | **16 (12.8%)** | 16 | 16 | 0 |
| TE receiving | 71 | 13 | 0 | 71 | 56 | **15 (21.1%)** | 15 | 5 | 2 |
| **Total** | **328** | **52** | **14** | **314** | **273** | **55 (16.8%)** | **41** | **37** | **8** |

All **41** market-position players listed as playing but without a stat row have positive independent PFR-derived snap counts. Fourteen of the 15 missing QB rows are official active DNPs; the remaining QB had one positive snap. There are **zero** inactive players with stat rows, **zero** DNP/inactive players with positive matched snaps, and **zero** QB/RB/WR/TE stat rows outside the official gamebook entries in these games. `outputs/phase1c/population_audit.json` gives game-level and position-level counts; `outputs/phase1c/gamebook_reconciliation.csv` gives every designation and match method.

**Do not convert the 55 missing stat rows to zero yards.** A snap proves participation, not the market's recorded outcome, and absence from a derived weekly file is not proof that an official gamebook or sportsbook settles the market as zero. The 37 observed zero-opportunity rows are a different group: they have actual stat records. A later outcome reconciliation could check the 41 against official passing, rushing and receiving box-score tables and settlement rules. This sample's 16.8% gap is descriptive of these 12 games only. Market offerings were not observed; the active cohort is not a sportsbook-offered cohort.

## Position and identity qualifications

Eight of the 273 roster-position market players with stats have different stat-position labels: examples include fullbacks grouped as roster RB but stat FB, Taysom Hill as roster QB but stat TE, and Velus Jones Jr. as roster RB but stat WR. Position is therefore a **source- and date-dependent label**, not an immutable betting-market definition. All market stat rows in these games map to official gamebook entries, but a simple stats-position filter would change the roster-based denominator. Name-only matching was avoided for gamebooks; five PDF-wrapped names and snap-count ID gaps were resolved by constrained match rules and retained as provenance. No remaining QB/RB/WR/TE played entry lacks a positive snap match; two non-market lineup/substitution entries lack one and are not silently classified as participated.

## What this establishes

The free weekly-roster plus official-gamebook combination can reconstruct a **retrospective final game-day active population** for these 12 games with excellent internal agreement. It does **not** establish the exact roster/inactive data visible 60 minutes before kickoff, historical prop availability, or sportsbook settlement. Further broad historical collection is unnecessary for a deliberately narrow descriptive active-cohort study. A true pregame accuracy or profitability claim still needs timestamped inputs and, for profitability, offered quotes and rules. See the point-in-time assessment and recommendation.
