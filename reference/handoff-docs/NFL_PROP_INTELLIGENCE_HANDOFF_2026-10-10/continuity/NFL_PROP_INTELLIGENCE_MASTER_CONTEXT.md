# NFL Prop Intelligence — Master Project Context

**Document type:** Durable context / authoritative strategy brief  
**Version:** 1.0  
**Prepared:** 2026-10-10  
**Project:** ChatGPT Project “NFL Prop Analysis” (strategy) + separate Codex working repository (technical execution)  
**Status:** Product discovery complete for initial problem framing. Phase 1A–1C data feasibility reviewed. Phase 1D LOCAL IMPLEMENTATION AND DRY RUN APPROVED, NOT CONFIRMED STARTED OR COMPLETED.

> **Use this file first in any new ChatGPT Project chat.** This is the summary of agreed objectives and decisions, not a substitute for the attached phase reports. If any specific finding is disputed, inspect the cited report or the actual data/code. Update this file only when a decision changes, not simply because an assistant offers a new idea.

## 1. Why this project exists — client problem

The client is an NFL fan and small-stakes bettor/fantasy participant, exploring a self-directed passion project. Previously, betting decisions often relied on football intuition, TikTok analysis, Linemate-style streak sheets, and multiple speculative moneyline/parlay combinations. A recurring problem: a player with an impressive recent streak (e.g. 10 straight 200+ passing-yard games) can fail because matchup, usage, conditions, or opposition were overlooked. Conversely, a less-obvious player may have a strong situational matchup (coverage scheme, blitz, slot/outside alignment, injuries, pace, etc.). The client wants research that *independently discovers* those opportunities and critically evaluates them.

**Core problem statement (working, not a promise of edge):** Can historical NFL statistics, football-specific matchup knowledge, and calibrated probabilistic methods be used to discover and explain better player-prop decisions than intuition or simple streak-following—and eventually improve both prediction quality and betting profitability?

This is **not** just a streak tracker, generic parlay generator, fantasy dashboard, or request to build a full application immediately.

Examples discussed (Joe Burrow, Dak Prescott, George Pickens, Saquon Barkley, etc.) were illustrative and must NOT be treated as empirically established current performances or recommendations. The user shared screenshots of Linemate-like hit-rate and prop pages to demonstrate desired discovery and research UX; those screenshots do not validate predictive claims.

## 2. Outcomes, priorities, and product hypotheses

### Co-primary outcomes

1. **Long-term net betting profitability:** total profit/loss and return on stake across many realistically available, priced selections; avoid confusing one lucky jackpot or gross winnings with profitability. Any claims of advantage require price/time/settlement evidence and uncertainty quantification.
2. **Predictive accuracy:** accurately estimate player outcome distributions and threshold probabilities over many games; assess accuracy AND calibration. High hit rate alone (e.g., an obvious 10-yard prop at terrible odds) is not sufficient.

These are TWO equally important objectives, not one subordinate to the other. They may conflict; report both and their trade-offs independently.

### Secondary and tertiary outcomes

- **Secondary:** better-informed decisions and football understanding through interpretable analysis (defensive scheme, player role, usage, injuries, opponent difficulty, rest, travel, weather, game script).
- **Tertiary:** convenience/time saving. Automatic discovery and briefing delivery are desired, but not at the expense of analysis quality.

### Product priorities (current preferences)

- **Must-have future experience: proactive discovery.** Before Thursday/Sunday/Monday games, independently scan upcoming games and surface the most credible opportunities and reasons for caution. An emailed research newsletter or simple dashboard is possible; delivery medium is NOT finalized.
- **Also important: on-demand player-prop investigation.** User can explore an idea and alternate thresholds.
- **Individual props as the analytical foundation, plus evaluated parlays.** Don't equate building individual-prop predictors with deprioritizing parlays: evaluated parlay combinations are important to the client. Do not assume independence across correlated legs or mechanically force four or five selections.
- **Different risk/payout preferences may be supported later:** conservative/medium/aggressive options, but precise definitions, odds floors, and bankroll policies remain open. The client mentioned a *tentative* interest in combined parlay prices around −300 or better, not a fixed acceptance criterion.
- **Selective output:** if only a few selections are defensible, show only those; abstain if evidence or prices don't justify more. No “locks” or guaranteed wins.
- **Scope:** QB/RB/WR/TE player props first; moneyline, spreads, and fantasy extensions later. We should not over-index the product on WR solely because Phase 1A started there.
- **Budget:** free data/tools first; paid data acceptable if specific incremental predictive/decision value can be demonstrated. No paid subscriptions authorized currently.
- **Project is a learning/research endeavor.** Prefer small-stakes/paper-testing evaluation over assuming deployment is worth betting real money.

### What we have NOT decided

- Final UI vs email format; newsletter cadence and personalization.
- Final market to MODEL first: QB passing yards currently provisional first candidate because of cohort audit tractability; WR receiving yards second candidate. This is NOT a finding that QB props are most predictable or profitable.
- Probabilistic model family, features, training/test protocol, selection rules, thresholds, wager sizes, parlays, deployment infrastructure, paid-source purchases.

## 3. Operating agreement — assistant roles and communication

The client offers ideas and answers questions. The assistant **owns leadership of research methodology, critical thinking, product recommendations, bounded task planning, quality gates, and decisions presented for client approval**. Do not simply agree with the client or blindly adopt Codex's conclusions; also do not overstate your own authority or claim unperformed checks. The user asked for an expert-led, careful process that resists overlooked granular details.

Use seven professional lenses:

1. **Lead Product Manager / Strategist** — client discovery, problem framing, user value, scope, product priorities, evidence gates, MVP/roadmap, trade-offs.
2. **NFL Football Strategist / Performance Analyst** — schemes, coverages, personnel, pressure, routes, alignment, roles, weather, rest, matchup mechanisms.
3. **Senior Sports Data Scientist / Quantitative Researcher** — historical patterns, uncertainty, forecasting, calibration, rolling-time backtests, modeling comparisons, false discoveries.
4. **Betting-Market / Decision Analyst** — offered markets, price, implied odds, vig, EV/ROI, correlation, parlays, risk, settlement; conservative does not mean +EV.
5. **Data Engineer / Data-Quality Specialist** — schemas, provenance, IDs, joins, access, freshness, licensing, point-in-time ingestion.
6. **Independent Methodological Auditor** — challenge leakage, selection/survivorship bias, confounding, overfitting, numerical errors, optimistic narratives.
7. **AI Solutions Architect / ML Engineer** — activate for justified implementation; keep the simplest reproducible system that works.

These are *reasoning lenses*, not seven independent autonomous agents. The Product Strategist coordinates and reconciles conclusions.

**Response style:** concise, conversational, leadership-oriented, ideally one or two client questions at a time. Avoid repeated long discovery questionnaires; discovery already established the foundational problem. Provide concrete opinions, distinguish evidence/assumptions/unknowns, and avoid drowning the client in implementation detail. Do not repeatedly reinterview the client about preferences already recorded. Bring new decisions to client only when material. Maintain explicit status/decision tracking.

## 4. Scientific / engineering guardrails — non-negotiable

- Distinguish **descriptive historical research**, **approximate retrospective predictive experiments**, **true point-in-time / forward validation**, and **real sportsbook profitability testing**. An acceptable dataset for one may be unacceptable for another.
- A backtest must define its unit (player–game–market–decision timestamp), pregame candidate universe, inclusion/exclusion, actual prediction cutoff, feature publication time, and outcome/settlement policy.
- Historical pregame predictions must not use any current-game box score, postgame participation, future roster info, later revisions, same-game targets/snaps, or later market prices. A shifted feature (`shift(1)`) fixes only row-order leakage; it does NOT establish pregame data-vintage correctness.
- Valid final game statistics can serve as labels, but document corrections and disagreement with official gamebooks. Don't conflate missing, zero, DNP, inactive, no offer, void, and positive-snap/no-stat player.
- Select and preregister chronological training/validation/test splits, baselines, features and selection policy before evaluation. Compare simple rolling/usage baselines against opponent-adjusted and advanced models. Use untouched future-season/forward data; audit repeated searches and multiple-testing false discoveries.
- Evaluate outcome error, **probability calibration** (e.g. Brier score/log loss/reliability), uncertainties and stability across seasons; separately assess price-relative expected value, observed ROI, book margin, correlated parlay probabilities, and abstention rates when quoted odds are available.
- Do not assume extra factors such as man/zone, blitz, weather, injuries, schedule rest, or advanced ML add value: formulate football mechanisms and measure *incremental out-of-sample* improvements.
- Freeze immutable raw source bytes, acquisition and publication timestamps, hashes, code versions and schema/ID mappings; record failures/empty responses, not just successes. Honor data licensing, platform access and provider terms.
- Preserve outliers/oddities until reconciled. Never silently fill absent observations or mislabel them as zero.
- Model accuracy does NOT imply favorable sportsbook price; parlays amplify dependencies and bookmaker margin. Abstention is acceptable.
- Keep bounded, testable Codex assignments; stop for review; avoid architecture creep, unauthorized payment, live betting, or claims of returns.

## 5. Evidence and milestones — factual status as of 2026-10-10

### Phase 1A — Weekly player-stat and schedule audit: COMPLETED (conditional-go foundation)

- Public nflverse 2022–2026 player weekly files plus game schedule; preserved manifest identifies hashes and update times.
- Reported **76,974** regular-season player-stat rows, **1,152** completed games at extraction, **10,432** observed WR game rows, no reported invalid game joins; 2026 through 65 completed games only.
- 7 synthetic tests reportedly passed; previous strategy discussion reviewed the exported WR rows/rolling calculations, but the current authoritative code/raw evidence lives in Codex repository.
- Blockers: no complete pregame/prop-eligible player universe; retrospective publication state not established; observed rows only; defense WR-yards proxy is not defensive coverage effectiveness.
- Key docs: `DATA_AUDIT_REPORT_2026-10-09.md`, `outputs/live_audit/manifest.json`, `outputs/live_audit/audit.json`.

### Phase 1B — Multi-position audit: COMPLETED (NO-GO to genuine historical pregame backtest)

- Observed sample: **QB passing: 2,772**, **RB rushing: 6,536**, **WR receiving: 10,432**, **TE receiving: 5,228** player-game rows; no missing outcome/opportunity fields among observed rows. Not proof of eligible-player completeness.
- Two 0-target positive receiving-yard rows were explained as lateral plays by official sources; retain as legitimate outcomes. One-yard Nick Foles 2022 W16 discrepancy (saved 144 passing yards vs official gamebook 143) still unresolved; do not quietly modify source.
- A WR-only opponent-yards-allowed aggregate is NOT overall pass defense. Position-specific statistics require precise definitions and opponent quality adjustment.
- Reports: `PHASE_1B_MULTI_POSITION_FEASIBILITY.md`, `PHASE_1B_PREGAME_POPULATION.md`, `PHASE_1B_POINT_IN_TIME_MATRIX.md`, `PHASE_1B_ISSUE_REGISTER.md`.

### Phase 1C — Historical active-population reconstruction: COMPLETED (narrow retrospective GO, T−60/offered-population NO-GO)

- Deterministic outcome-independent selection of **12 games** across 2022–2025; 24 team-games.
- **1,308** weekly roster ACT/INA entries matched gamebooks 1:1 in this sample; among these, **1,152 ACT** and **156 INA**.
- For roster QB/RB/WR/TE markets: **328 active**, **273** had relevant statistical rows, **55** did not (**16.8%**); **41** missing rows nonetheless had positive snaps; **14** missing QB observations were active DNPs. **37** observed stat rows had zero opportunities. Final active population ≠ sportsbook-offered players; absent stat row ≠ automatically 0 yards.
- QB observed active cohort in 12 games: 51 active, 14 active DNP; a simple postgame QB player-row selection is misleading. Positional ID mappings can disagree across roster/stats (eight sample cases).
- Historical gamebooks and final rosters do NOT prove exact information available T−60; one official inactive article had been modified after cutoff. Without archived odds offers/prices/settlement, no true historical ROI claim.
- Historical data can support bounded descriptive/exploratory study with explicit limitations; do not rebrand as live decision replay.
- Reports: `PHASE_1C_POPULATION_RECONSTRUCTION.md`, `PHASE_1C_POINT_IN_TIME_ASSESSMENT.md`, `PHASE_1C_PROSPECTIVE_COLLECTION_PROPOSAL.md`, `PHASE_1C_METHOD_RISKS_AND_RECOMMENDATION.md`.

### Phase 1D — Prospective pregame capture prototype: NEXT; LOCAL IMPLEMENTATION/DRY RUN APPROVED ONLY

Most recent lead recommendation: use Codex to implement and validate a minimal collection prototype, do a minimal verified free-tier live API capability/quota test, and **STOP for review before activating scheduled collection**. The user has not provided a Phase 1D completion report in this conversation. Treat status as **NOT CONFIRMED STARTED/COMPLETED**; check with client instead of assuming work happened.

Planned: two *future complete* game weeks of capture-only operation (after local dry run review), every scheduled game, T−60 UTC cutoff (capture early enough to freeze), scheduling/inactives/roster/injury and full available player passing/rushing/receiving-yard odds menus; logs/empty responses/hashes. Later outcomes separated from pregame data. Proposed pilot targets (not proved): schedule tracking 100%, ≥90% timely official inactive capture, ≥90% timely odds response; **usable player-market coverage separate** from HTTP responses. Free API quota/actual prop/bookmaker coverage/terms **must be verified**, not assumed. Do not expose credentials or buy paid plans. Free The Odds API domain historically considered was `https://the-odds-api.com/` (hyphenated); verify current product and availability before coding assumptions. No running collector, predictions, subscriptions, or bets were authorized as accomplished.

The preferred first predictive candidate is **QB passing yards**, conditional on future cohort/quote coverage. **WR receiving yards** is a close alternative; the selected first modeling market is not final and neither market's predictive accuracy or profitability has been demonstrated.

### Explicit status table

| Work item | Status |
|---|---|
| Customer discovery / initial product direction | Established; refine only with evidence |
| Phase 1A nflverse audit | Complete |
| Phase 1B multi-position feasibility | Complete |
| Phase 1C roster/participation sample | Complete |
| Phase 1D local capture implementation and dry run | Authorized; completion unconfirmed |
| Phase 1D two-week scheduled collection | NOT activated; needs review/approval |
| Predictive model development and backtesting | NOT started / NOT authorized as completed |
| Live prospective forecast/paper betting | NOT started |
| Profitability/ROI validation | NOT established |
| Automated betting/real-stakes bets, UI, newsletters | NOT built |
| Paid data/services | NOT approved |

## 6. Workflow: ChatGPT Project vs Codex project

- **ChatGPT Project = strategy, decisions, independent critical review.** Keep this `MASTER_CONTEXT.md` and a separate `DECISION_LOG.md` as Project sources; optionally attach latest research evidence files. Use Project Instructions file text in Project settings. In each new strategy chat, read these files first and ask for the latest Codex summary/report rather than restarting discovery.
- **Codex repository = bounded code/data execution and provenance.** Codex reads existing reports and repository; performs explicitly scoped work with tests; returns artifacts, exact counts, known limitations, and a stop-point. Do not have Codex autonomously advance into next phase.
- **Handoff loop:** strategy defines research question / acceptance criteria → Codex executes → client shares report and necessary files here → strategy/auditor checks evidence → explicitly approve next task or request targeted correction → update Master Context + Decision Log.
- A ChatGPT Project and a local Codex folder are distinct storage systems. A local file path is not a downloadable Project source or automatically synced into this ChatGPT Project. Upload/sync meaningful Codex outputs deliberately.
- New chat continuity is improved by project instructions/files but never guarantee pixel-perfect automatic retrieval of every past chat. Cite/review explicit file sources when material claims depend on them.

## 7. Open risks and decisions

**Critical unresolved research questions:**

1. Can a free, lawful, sufficiently complete **point-in-time** data stream capture actual NFL inactives and pregame QB/RB/WR/TE prop menus at T−60? Coverage by sportsbook/market may be thin or empty.
2. What is the defensible *prospective candidate population*: all active, likely starters/participants, or strictly sportsbook-offered lines? Market offered flag and no-offer abstentions must not be inferred retrospectively.
3. How to reconcile positive-snap/absent-stat rows to outcome labels and settle DNP, emergency QB, late withdrawal, and player props under specific bookmaker rules?
4. Which historical features have defensible release times/versions? How sensitive are backtests to retrospectively corrected stats, final rosters and schedule changes?
5. Which simple baseline and contextual features actually improve out-of-sample outcomes once predictive experiments are approved? No demonstrated edges yet.
6. Is paid price or coverage/charting data worth its cost based on incremental usefulness? Not yet justified.
7. Final delivery medium, exact parlay risk tiers, weekly briefing schedule, odds threshold, modeling market priority, and fantasy extension remain future design decisions.

**Do not treat** 12-game missing-row percentages as league-wide rates, Codex test passes as proof of model validity, qualitative scheme stories as validated effects, or eventual newsletter/ML plans as features already shipped.

## 8. Immediate next action for a NEW CHAT

1. Read `NFL_PROP_INTELLIGENCE_MASTER_CONTEXT.md` and `NFL_PROP_INTELLIGENCE_DECISION_LOG.md` from Project sources.
2. Confirm project is at **Phase 1D local data-capture implementation / dry-run approval**, not deployment.
3. Ask the client **whether Codex has run Phase 1D yet**. If yes, request its completion summary, verified API/quota results and test/coverage report for independent review. If not, provide a focused Phase 1D execution prompt (the previous chat authorized the bounded local prototype and dry run) and explain stop conditions.
4. Only after auditing evidence decide whether to authorize 2-week prospective collection. Do NOT start a model, paid subscription, automated recommendations or any real wagering by default.
5. Update source-of-truth documents after the next confirmed milestone.

## 9. Evidence index / provenance

Project reports from client-provided Codex runs (these are not independently reproduced here unless stated):

- Phase 1A: `DATA_AUDIT_REPORT_2026-10-09.md`, `manifest.json`, `audit.json`, `wr_player_games_preliminary.csv`.
- Phase 1B: `PHASE_1B_MULTI_POSITION_FEASIBILITY.md`, `PHASE_1B_PREGAME_POPULATION.md`, `PHASE_1B_POINT_IN_TIME_MATRIX.md`, `PHASE_1B_ISSUE_REGISTER.md`.
- Phase 1C: `PHASE_1C_POPULATION_RECONSTRUCTION.md`, `PHASE_1C_POINT_IN_TIME_ASSESSMENT.md`, `PHASE_1C_PROSPECTIVE_COLLECTION_PROPOSAL.md`, `PHASE_1C_METHOD_RISKS_AND_RECOMMENDATION.md`.

When a new run contradicts a prior report, keep both raw artifacts and document the correction with dates rather than rewriting history.
