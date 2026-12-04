# NFL Prop Analysis — Work Operating Charter & MVP Reset

**Drafted:** October 24, 2026  
**Status:** Working proposal for client review; supplements rather than silently replacing `NFL_PROP_PROJECT_CANONICAL_v2.1.md`.  
**Governing evidence:** Canonical v2.1; Phase 1A–1C audit reports, Phase 1D/1D.1 feasibility references. No new model or betting results were generated in drafting this charter.

## 1. Mission

Create an evidence-based, personal NFL betting intelligence capability. Discover and explain QB/RB/WR/TE opportunities from prior football performance, opportunity/role, matchup, scheme when credible, injuries, weather and team context; estimate calibrated probabilities; compare those with real timestamped sportsbook prices; and surface a defensible betting decision, including abstention. The interface should eventually navigate **slate → game → player → prop → sportsbook price → decision**.

The client is the product owner and reviewer—not the engineering manager, researcher, or task courier. ChatGPT serves as Lead Product Manager / Research Director and coordinates football analysis, sports data science, market analysis, data quality, methodological audit, and fit-for-purpose implementation.

## 2. Success and non-claims

- **Co-primary objective A:** high-quality, calibrated next-game prediction and threshold probabilities evaluated on chronological later games.
- **Co-primary objective B:** favorable long-run net results, demonstrable only with actual point-in-time offers/prices, selection rules, and settlement evidence.
- Secondary: improve football understanding and betting decision discipline. Tertiary: reduce manual research time.
- Historical streaks are descriptive until tested. A seemingly conservative parlay is not guaranteed safe or profitable. Correlated legs need joint probabilities, not multiplication under an untested independence assumption. No proven profitable edge or deployed validated recommendation engine currently exists.

## 3. Product releases (proposed)

### MVP 1 — Pregame intelligence brief and *conditional* parlay candidates
A game-day/slate-level briefing ranked by credibility and price, containing candidate player props, historical context, football explanation, probability/uncertainty, actual available bookmaker quote when present, hazards, and a decision such as **consider / watch / avoid / no edge / insufficient evidence**. An optional shortlist of three-to-five-leg parlays appears **only** after individual-leg and joint-price analysis is viable; zero is a legitimate output. Initially paper-track all recommendations and non-recommendations. Prefer a daily/slate selection process over fixed per-game quotas; begin with at most a few highly scrutinized candidates and revise volume only after evidence.

**Not an MVP 1 promise:** automatic high-confidence picks for every game, reliable same-game parlays, or positive ROI before validation.

### MVP 2 — Self-service player/game research workspace
Allow drilling into player histories, role/opportunity trends, opponent/context, relevant threshold probabilities, market prices and what could invalidate a thesis. Build the smallest interface after learning which factors have measurable predictive utility.

### MVP 3 — Moneyline and later broader game markets
Develop separate team/game labels, features, modeling, bookmaker-price validation and settlements. Do not transfer player-prop conclusions without testing.

## 4. Three research lanes that must run in parallel

**A: Historical intelligence & modeling — primary now.** Reuse audited 2022–2026 historical outcomes; do distributions/volatility, opportunity vs raw production, streak/threshold persistence and chronological out-of-sample baseline comparisons for QB/RB/WR/TE. Begin simple: previous game, season average/median, last 3/5, exponentially weighted, then volume and opponent context. Preserve distinctions between descriptive discovery, retrospective approximate prediction and genuine forward validation. Do not make as-of claims the historical source cannot support.

**B: Live pregame market data — in parallel.** Preserve pre-kickoff line, price, book, offered/unoffered flag, request/receipt time, changes and failures. Capture actual inactive/roster/weather vintages if available. This lane is needed for eventual profitability and market-value testing, **not** a blocker to Lane A.

**C: Product intelligence design — throughout.** Design only the briefing and investigation views that evidence supports; no early production UI build.

## 5. Operating responsibilities

**Client:** communicate priorities and examples; approve major directional changes, paid services, automated distribution, real-money actions and access to sensitive services; review clear findings and decisions.

**ChatGPT Lead Product Manager / Research Director:**
- Own product requirements, scope, research questions, experiment specifications, ranked backlog, method selection, quality gates and status reporting.
- Coordinate relevant expert perspectives; question optimistic performance claims and overlooked edge cases.
- When Work has authorized access, inspect and update permitted source materials, generate analyses and documents, and verify results rather than asking the client to shuttle routine instructions.
- For deeper repository coding, define bounded tasks, use the available development workflow (such as Codex) when appropriate, and independently review artifacts and test reports. Do not claim Work and Codex are automatically interchangeable or have access that has not been granted.
- Stop at material decisions rather than automatically advancing to paid spend, releases or real-money betting.

**Cadence:** Client states a goal; assistant translates it into a bounded deliverable with checks; execution happens against authorized sources; assistant returns (i) what changed, (ii) evidence/findings, (iii) caveats, (iv) recommendation, and (v) next approval only if material. Record confirmed decisions and experiments durably.

## 6. Working artifacts — minimal, not paperwork for its own sake

1. `NFL_PROP_PROJECT_CANONICAL_v2.1.md` — governing strategic context until superseded explicitly.
2. This Work Operating Charter — captures client MVP emphasis and ownership proposal.
3. `NFL_PROP_WORK_DECISION_ACTIVITY_LOG_2026-10-24.md` — decision status, work performed and next gate.
4. Versioned **Hypothesis, Experiment, Data Gap and Finding** registers — append-only, populated by actual research.
5. Data/source manifest, tests, reproducible analyses and outputs — kept with the actual repository/project data rather than copied wholesale into chat.
6. MVP requirements and acceptance criteria — refined as empirical evidence supports product components.

## 7. Scientific and operating gates

- Chronological train/validation/test or forward walk; no random-row backtest claims.
- Features lagged to before target game; no same-game target/carry/attempt/snap/injury resolution or postgame line in forecasts.
- Preserve raw files, source times/versions, IDs, corrections and uncertain statuses. Missing, zero, active DNP, inactive, no quote and void are not interchangeable.
- Evaluate distribution error, threshold calibration, stability, abstention, then price-relative value when quotes exist.
- Avoid false discovery from many thresholds, player cohorts or schematic narratives; verify effects on untouched later data.
- Treat scheme, coverage, weather and injury features as candidate improvements—not established predictive signal.
- Do not present parlay win probabilities without a defended dependence model and bookmaker-specific joint price.
- No paid data, real-money wagering, automated staking, or production release without explicit client approval.

## 8. Immediate Work kickoff

1. Open a new **Work** conversation inside the existing **NFL Prop Analysis** ChatGPT Project so its Project context is available.
2. Grant only the relevant repository/folder access (desktop Work for permitted local files), or connect an appropriate supported cloud source. Cloud Work on web/mobile does not directly access an unshared local folder.
3. First inspect `NFL_PROP_PROJECT_CANONICAL_v2.1.md`, repository tree, Phase 1A–1D evidence, source manifests and actual available data. Do not infer that reported collectors/tests are deployed or currently working without verification.
4. Create/update the governing decision log and baseline registers in the authorized folder. Propose any canonical revision explicitly; preserve history.
5. Execute **Historical Learning Sprint #1** as the primary bounded task: QB/RB/WR/TE historical distributions, baseline forecast scorecards, streak/threshold validity, opportunity-vs-yardage evidence, date-order and data-vintage limitations, and Sprint #2 recommendation. Keep authorized live odds capture separate and concurrent when its dependencies are available.
6. Stop at the research review gate before releasing wagering advice, paid integrations, or a product UI.

## 9. Known evidence at reset

Previous documented audits report 76,974 regular-season weekly stat rows and 1,152 completed games at the October 9 extraction, but observed statistical rows are not the whole pregame player universe. A 12-game Phase 1C sample found 328 active QB/RB/WR/TE players, of whom 55 lacked a corresponding derived market stat row (41 nevertheless had positive snaps). These figures are *sample-specific* and do not establish league-wide missingness. Historical final roster/box-score vintages do not prove information available exactly 60 minutes before kickoff. Phase 1D/1D.1 live-data feasibility work is referenced in the governing brief; the current operational state of any collector must be reverified from the repository. No robust sportsbook ROI or parlay optimizer has been demonstrated.

## 10. Open material product choices

- Preferred delivery format (email, scheduled Work report, or interface) follows from capability and evidence; no assumption that email is already configured.
- Game-day vs per-game candidate volume: recommend game-day ranked shortlist rather than guaranteed minimum.
- Bookmakers, legal geographic eligibility, spending budget and actual stakes require explicit input only when these materially affect a future approved launch.
