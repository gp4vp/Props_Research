# Phase 1D.2 — Two-week T−60 capture completion report

**Completed:** 2026-10-27 UTC. **Scope:** 2026 NFL regular-season Weeks 6–7, all 28 games in the frozen plan. **Decision:** CONDITIONAL GO for independent consideration of a bounded Stage 4 research dataset and experiment design. This report stops at the Phase 1D.2 review gate; it does not authorize Stage 4.

## Question and scope

The pilot tested whether one free-account The Odds API request per game could preserve sportsbook-offered QB passing, rushing, and receiving-yard menus in region `us` by the saved kickoff-minus-60-minute cutoff. The authorized supporting sources were the nflverse schedule and weekly roster. The weekly roster supports identity linkage only; it is not proof of official game-day activation. No NFL.com request, paid endpoint, model, backtest, ROI calculation, pick, wager, or UI was part of this pilot.

The preselected denominator was **28 games (14 per week)**. The frozen [plan](outputs/phase1d2/pilot_plan.json) has SHA256 `77dca4fbe3cabc6a0ba0a4e4b8ce83195b6509f5b324760c057fb8c2a986c31f`. The first kickoff was 2026-10-16 00:15 UTC and the last was 2026-10-27 00:15 UTC. Classification uses local receipt time against each saved T−60 cutoff; provider update times cannot make a late response timely.

## Operational result and integrity gates

| Measure | Observed | Interpretation |
| --- | ---: | --- |
| Scheduled games accounted for | 28/28 | The frozen two-week denominator was retained. |
| Event-odds attempts | 28 | Exactly one metered request per game; no retry. |
| Timely HTTP successes | 27/28 (96.4%) | Exceeds the predeclared ≥90% reliability target. |
| Late HTTP successes | 1/28 | Houston–Jacksonville arrived 53.074 seconds after cutoff; excluded from timely T−60 coverage. |
| Failed / not attempted odds requests | 0 / 0 | All 28 requests returned HTTP 200. |
| HTTP successes with no usable requested market | 0 | All three requested market keys carried selections in each saved response. |
| Raw manifest integrity | 98/98 | All saved raw files have unique paths and verified byte count plus SHA256. |
| Credential scan | 0 hits / 827 files | Private key value absent from scanned project code, Phase 1D.2 evidence and top-level reports. |
| Quota halt | None | Observed charge stayed at 3 credits per event-odds request. |

The late Houston–Jacksonville request began at 2026-10-18 12:30:52.978784 UTC and was received at 12:30:53.074352 UTC, after the 12:30:00 UTC cutoff. Its 344 selections remain descriptive post-cutoff evidence and are never treated as a valid T−60 snapshot. The Washington–San Francisco response cleared its cutoff by only 11.419 seconds; this illustrates local scheduler timing risk despite the aggregate gate passing.

Week 6 had 13 timely and one late response; Week 7 had 14 timely responses. The 28 successful odds responses yielded 8,648 normalized selections (4,324 Over and 4,324 Under). For every game/book/market/player/point grouping, both sides were present: 4,324 complete pairs and zero one-sided groups. All selections had a recorded point and price. These are observed offered menus, not proof of executable betting access or settlement.

## Market coverage

Counts below include the single late game as **descriptive coverage**. Timely T−60 usable coverage is 27/28 games for each market.

| Market | Returned / usable games | Quoted player-game counts | Selections | Complete O/U pairs | Missing point / price | Unmatched / ambiguous selections |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `player_pass_yds` | 28/28 / 28/28 | 56 | 1288 | 644 | 0 / 0 | 0 / 0 |
| `player_rush_yds` | 28/28 / 28/28 | 177 | 2378 | 1189 | 0 / 0 | 54 / 0 |
| `player_reception_yds` | 28/28 / 28/28 | 368 | 4982 | 2491 | 0 / 0 | 66 / 20 |

The same player in two games counts twice in the quoted player-game column. The number of distinct points is retained for every game and market in the machine-readable coverage artifact; alternate points across bookmakers are preserved rather than collapsed to one line. Bovada contributed many alternate lines, so selection volume is not a player-population count.

### By week

| Week | Games | Timely / late | Selections |
| ---: | ---: | ---: | ---: |
| 6 | 14 | 13 / 1 | 4214 |
| 7 | 14 | 14 / 0 | 4434 |

### By bookmaker

| Bookmaker key | Games with each requested market | Passing selections | Rushing selections | Receiving selections |
| --- | ---: | ---: | ---: | ---: |
| `betmgm` | 28/28 | 112 | 270 | 648 |
| `betonlineag` | 28/28 | 112 | 306 | 688 |
| `betrivers` | 28/28 | 112 | 282 | 602 |
| `bovada` | 27/28 | 728 | 832 | 1608 |
| `draftkings` | 28/28 | 112 | 344 | 714 |
| `fanduel` | 28/28 | 112 | 344 | 722 |

The five books besides Bovada appeared for all 28 games and all three markets; Bovada appeared for 27/28. Every returned bookmaker-market menu was nonempty (501/501), and every requested market appeared in all 28 successful responses. This does not establish availability at other times, in other regions, or at every bookmaker.

### Game-level accounting

Player counts are unique quoted names within each game and market. P/R/Rec denote passing/rushing/receiving yards. All timestamps are UTC. The full machine-readable artifact includes per-game receipt, cutoff, returned books, empty menus, points, prices, identity flags and source references.

| Week | Game | Timing | Books | P/R/Rec players | Selections |
| ---: | --- | --- | ---: | --- | ---: |
| 6 | `2026_06_SEA_DEN` | timely | 5 | 2/9/16 | 238 |
| 6 | `2026_06_HOU_JAX` | late | 6 | 2/6/16 | 344 |
| 6 | `2026_06_BAL_CLE` | timely | 6 | 2/6/13 | 242 |
| 6 | `2026_06_CAR_PHI` | timely | 6 | 2/5/11 | 274 |
| 6 | `2026_06_CHI_ATL` | timely | 6 | 2/7/12 | 300 |
| 6 | `2026_06_NO_NYG` | timely | 6 | 2/8/12 | 324 |
| 6 | `2026_06_NYJ_NE` | timely | 6 | 2/6/14 | 322 |
| 6 | `2026_06_PIT_TB` | timely | 6 | 2/5/11 | 284 |
| 6 | `2026_06_TEN_IND` | timely | 6 | 2/6/13 | 258 |
| 6 | `2026_06_ARI_LA` | timely | 6 | 2/6/13 | 332 |
| 6 | `2026_06_BUF_LV` | timely | 6 | 2/6/13 | 320 |
| 6 | `2026_06_LAC_KC` | timely | 6 | 2/7/14 | 338 |
| 6 | `2026_06_DAL_GB` | timely | 6 | 2/6/15 | 336 |
| 6 | `2026_06_WAS_SF` | timely | 6 | 2/6/12 | 302 |
| 7 | `2026_07_NE_CHI` | timely | 6 | 2/7/15 | 390 |
| 7 | `2026_07_PIT_NO` | timely | 6 | 2/7/13 | 352 |
| 7 | `2026_07_CIN_BAL` | timely | 6 | 2/6/13 | 304 |
| 7 | `2026_07_CLE_TEN` | timely | 6 | 2/5/13 | 250 |
| 7 | `2026_07_IND_MIN` | timely | 6 | 2/6/10 | 306 |
| 7 | `2026_07_MIA_NYJ` | timely | 6 | 2/5/11 | 266 |
| 7 | `2026_07_NYG_HOU` | timely | 6 | 2/5/15 | 320 |
| 7 | `2026_07_SF_ATL` | timely | 6 | 2/6/13 | 300 |
| 7 | `2026_07_TB_CAR` | timely | 6 | 2/7/12 | 322 |
| 7 | `2026_07_DEN_ARI` | timely | 6 | 2/8/14 | 354 |
| 7 | `2026_07_GB_DET` | timely | 6 | 2/7/12 | 324 |
| 7 | `2026_07_LA_LV` | timely | 6 | 2/6/14 | 298 |
| 7 | `2026_07_KC_SEA` | timely | 6 | 2/7/14 | 318 |
| 7 | `2026_07_DAL_PHI` | timely | 6 | 2/6/14 | 330 |

## Identity and position coverage

The exact-name roster linkage matched 8,508/8,648 selections (98.38%); 120 selections were unmatched and 20 ambiguous. The unresolved 140 selections correspond to 14 game-market-player instances. No player ID or official active status was invented. Position counts below are distinct quoted game-market-player instances, not selections or an official active-player census.

| Market | Roster-linked position counts | Unresolved game-market-player instances |
| --- | --- | ---: |
| `player_pass_yds` | QB 56 | 0 |
| `player_rush_yds` | QB 57, RB 110, WR 5, unresolved 5 | 5 |
| `player_reception_yds` | RB 86, TE 93, WR 180, unresolved 9 | 9 |

Unmatched names were Audric Estime, Brian Robinson Jr., Pierre Strong Jr., Zonovan Knight (rushing), and Audric Estime, Chris Godwin, Drew Ogletree, Joshua Palmer, Pierre Strong Jr., Hollywood Brown (receiving). DeVonta Smith was ambiguous in one receiving game. These are source-linkage outcomes, not assertions that any player was inactive, unrostered, or incorrectly offered.

## Timing, freshness and schedule provenance

Market `last_update` was present on all 501 returned bookmaker-market menus. Bookmaker-level `last_update` was absent on all 501 corresponding menus; its normalized field remains null. Relative to receipt, market update age had median 31.028 seconds, 90th percentile 85.413 seconds, and maximum 311.357 seconds; 90 menus were older than 60 seconds. Three update timestamps were a few milliseconds later than local receipt (minimum age −0.007 seconds), likely clock/precision differences; they are preserved rather than altered. An update time does not prove a quote was executable or still available at another instant.

The append-only schedule log contains 40 checks: one pre-pilot sandbox-blocked fetch, one initial 28-game discovery, and 38 later successful checks with **zero post-freeze kickoff revisions**. All 28 provider commence times matched the saved nflverse kickoff; no game required manual schedule review. The initial `new_game` records represent plan creation, not later reschedules. The late game was caused by local task delivery/processing timing, not a recorded kickoff change.

## Quota and request provenance

Each of the 28 metered event-odds calls reported `x-requests-last: 3`; observed pilot odds cost was **84 credits**. The final response reported `x-requests-used: 87` and `x-requests-remaining: 413`. The account had already used 3 credits before this pilot; successful events-discovery calls reported zero incremental cost. The manifest retains the safe full header set, request/receipt times, status, body bytes and hashes. The pre-pilot invalid-key events request returned HTTP 401 and no quota headers; it is separate from the 28 pilot odds attempts.

## Evidence and reproducibility

- [Append-only acquisition manifest](outputs/phase1d2/acquisition_manifest.jsonl): 98 records (40 schedule, 16 events, 14 weekly roster, 28 event odds); SHA256 `5692f43519a46ec11b6e33dee48ba274b345b35e1d6fed54e70fd86dcae7346d`. All 98 raw paths are unique and every saved byte count/hash verified.
- [Versioned game coverage](outputs/phase1d2/pregame/game_coverage/20261027T091114776253Z_137d272c.json): 225,087 bytes; SHA256 `f172f59743824f8c77d2a418fb8118b3b83e46f29e36f1d594f071099c7fb5fe`.
- [Versioned quota summary](outputs/phase1d2/pregame/quota_summary/20261027T091114788353Z_44205688.json): 10,071 bytes; SHA256 `a9d3279c14266220cbfe8087ebc267f86e30ae28a1146ef9143dc6e95b73d09d`.
- [Versioned identity summary](outputs/phase1d2/pregame/identity_summary/20261027T091114789577Z_744676e1.json): 25,077 bytes; SHA256 `fe13dd598f8086b6416c286dcca9ab15cd952c26bd4b2aac513252905bda2ca3`.
- [Versioned normalized pregame odds](outputs/phase1d2/pregame/normalized_odds/) and [immutable raw captures](data/phase1d2/raw/): every normalized selection carries a source snapshot ID and raw SHA256. The late game remains labeled late in its capture record.
- [Final file and code inventory](outputs/phase1d2/final_evidence_inventory_20261027T0911Z.json) lists path, size and SHA256 for the report, relevant code/tests, and Phase 1D.2 raw/derived artifacts. The inventory excludes itself to avoid a circular hash.
- [Focused Phase 1D/1D.2 test result](outputs/phase1d2/test_results_phase1d2_fix_20261011.txt): 18/18 passed after the final pilot-runner logging fix. The final pilot code hash is `be9939b9b1961dd0df24aaf0354bf29718bdd4af08bc47f642329829f67827be`; no pilot code changed after that test. A broader repository run noted an unavailable `pytest` dependency and an unrelated Sprint 2D checksum assertion, recorded in [preparation test log](outputs/phase1d2/test_results_prep_20261011.txt).

Reproduction: verify `pilot_plan.json` and each manifest raw path by SHA256/byte count, then run the offline `--summarize` mode of `scripts/phase1d2_pilot.py`. It regenerates new versioned coverage/quota/identity summaries without an odds or NFL.com request. The existing pregame tables contain no postgame outcome fields.

## Methodological limits and recommendation

**CONDITIONAL GO for independent consideration of Stage 4 dataset and experiment design.** The operational gate passed (27/28 timely, 96.4%) and the three requested markets were usable in every successful response, with complete raw provenance and a measurable 84-credit cost. A narrower research design can now define an **offered-quote population at T−60**, excluding Houston–Jacksonville from timely analysis and retaining unresolved identities as missing. Another broad source hunt is not necessary before drafting that limited design.

Conditions for any later authorization: independently review the 53-second late case and near-cutoff scheduler margins; specify how official active/inactive status, roster-link failures, missing quotes and book/line multiplicity will be represented; and keep bookmaker update age, provider availability, settlement and executable-access uncertainty explicit. Two weeks do not establish season-wide reliability. This pilot provides no predictive validity or profitability evidence, and no outcome or wager was analyzed here.

**Stop:** Phase 1D.2 capture and its scheduled checks are complete; all seven pilot automations were removed after the final capture. No Stage 4 work or ongoing collection was activated. Await independent review and a separately authorized next assignment.
