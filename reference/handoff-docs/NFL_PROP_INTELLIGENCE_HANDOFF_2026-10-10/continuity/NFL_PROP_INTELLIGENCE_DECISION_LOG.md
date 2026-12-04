# NFL Prop Intelligence — Decision Log and Status Register

**As of:** 2026-10-10  
**Maintainer:** Lead strategy/research conversation; update after a verified Codex milestone or material client decision.  
**Evidence standard:** 'Approved' is not 'started'; 'implemented' is not 'validated'; a reported test is not independently rerun unless artifacts were actually checked.

## Confirmed direction decisions

| ID | Decision | Status | Reason / caveat |
|---|---|---|---|
| D01 | Treat this as an evidence-based NFL player-prop research project, not a streak-sheet clone | Confirmed | Improve decisions by discovering context beyond recent hit rates. |
| D02 | User is client; assistant leads product/research strategy, technical quality gates, and recommendations | Confirmed | Challenge weak assumptions and prevent build drift. |
| D03 | Apply seven roles (product strategist, NFL strategist, quantitative researcher, betting analyst, data engineer, independent auditor, implementation architect) | Confirmed | Integrated expertise; not seven separately deployed agents. |
| D04 | Co-primary success objectives: long-run net profitability AND predictive accuracy | Confirmed | Measure both separately, with probability calibration and pricing where relevant. |
| D05 | Proactive opportunity discovery is primary user experience; on-demand research important | Confirmed | Emailed briefing/dashboard delivery remains undecided. |
| D06 | Both individual props and parlays are central; model/evaluate individual legs first, then dependence and joint prices | Confirmed | Abstain rather than manufacture 4–5 leg parlays. |
| D07 | NFL player props now; QB/RB/WR/TE all eventual markets; moneylines/spreads/fantasy later | Confirmed | First *experiment* may be narrower. |
| D08 | Free data first; pay only after measured incremental value and client authorization | Confirmed | No subscription approved. |
| D09 | ChatGPT Project = strategy/review; local Codex project = execution; explicit report-review loop | Confirmed | No automatic sync of repository with ChatGPT Project. |
| D10 | Keep project context and decision log as durable ChatGPT Project sources | Approved for setup | Files must be added to Project sources; do not rely solely on cross-chat memory. |

## Research decisions and gates

| ID | Date | Milestone / result | Accepted interpretation | Follow-up |
|---|---|---|---|---|
| R01 | 2026-10-09 | Phase 1A: 76,974 regular-season player rows, 1,152 completed games, 10,432 observed WR rows | Historical outcomes/joins promising; postgame row selection and point-in-time issues unresolved. | Multi-position/data-vintage audit. |
| R02 | 2026-10-10 | Phase 1B: QB passing 2,772; RB rushing 6,536; WR receiving 10,432; TE receiving 5,228 observed rows | Descriptive feasible, genuine pregame replay not. QB passing first audit candidate for tractability, not predictive superiority. | Bounded player-universe reconstruction. |
| R03 | 2026-10-10 | Phase 1C: 12 games, 1,308 ACT/INA gamebook/roster entries matched; 328 active market-position players; 55 absent stat row (41 positive-snap) | Narrow retrospective population reconstruction works in sampled final data; does not provide true T−60 eligibility or sportsbook quote cohort. | Pilot prospective capture. |
| R04 | 2026-10-10 | Phase 1D: local collector + dry-run | **AUTHORIZED ONLY FOR LOCAL IMPLEMENTATION & DRY-RUN**; no Phase 1D completion report yet. | Ask user for current Codex status, review results before live schedule activation. |

## Current stop rules

- Do **not** infer 55/328 missing as league-wide error rate or automatically set missing stat rows to zero.
- Do **not** use archived postgame lineup/gamebook/current-roster snapshots as exact historical pregame T−60 observations.
- Do **not** call historical streaks or retrospective analysis a profitable market edge without actual offered quotes, price, settlement rules and evaluation.
- Do **not** deploy Phase 1D recurring collector until dry run and coverage/cost/terms review; no fees, automated picks or bets.
- Do **not** train models or perform betting ROI backtests under current authorization.
- Do **not** silently resolve exceptional laterals or the Nick Foles one-yard source discrepancy.

## Live issue register (summary)

| Key | Issue | Evidence / impact | Next trigger |
|---|---|---|---|
| PREGAME_UNIVERSE | Active vs participated vs stats-row vs sportsbook-offered are different cohorts | Phase 1C market-position sample 328 active / 55 missing corresponding stat row | Reconcile with prospective T−60 statuses + menu captures, eventually market rules. |
| VINTAGE | Final past stats/rosters don't prove publication as-of historical kickoff | Phase 1B/1C time matrices | Capture immutable UTC pregame snapshots. |
| FREE_ODDS | Free-tier prop availability/book coverage unverified | Phase 1C proposal; API doc not a guarantee | Minimal live capability/quota test in Phase 1D local dry run. |
| LABELS | Lateral receiving yards without targets; Nick Foles 143 vs 144 yard discrepancy | Phase 1B & 1C issue registers | Official outcome/settlement reconciliations before modeling. |
| POSITION_IDS | Roster/stats position disagreement and cross-team player IDs | Phase 1C: 8 sample position disagreements | Version player identity mappings; define market-specific eligibility. |
| SCHEMES | Reliable historical/pregame coverage/scheme data unproven | Phase 1B point-in-time matrix | Incremental test only after basic model and data feasibility. |
| RESEARCH_BIAS | Market selection, calibration, multiple testing, correlation | Methodology agreement | Preregister baselines/splits when model phase authorized. |

## Client approvals explicitly still needed

- Activating two full NFL game weeks of recurring capture after Phase 1D dry run.
- Spending money on historical odds/charting/coverage or production services.
- Starting a formal registered retrospective predictive-model experiment.
- Launching any newsletter/dashboard, live recommendation engine, stake automation, or parlay optimization.

## Template — append after each new milestone

```
### YYYY-MM-DD — [Milestone]
- Scope authorized:
- Artifacts inspected (exact names/versions):
- Confirmed observations (with sources):
- Limitations and disagreements:
- Decision and rationale:
- Next bounded task + acceptance criteria:
- What is not authorized:
```
