# DECISIONS — NFL Props Research Tool

Append-only. Newest at the bottom.

## 2026-12-04 — Spec v1 approved
- **Goal:** before each NFL kickoff window, email gp4vp 3–5 FanDuel player-prop legs plus one suggested 2–3 leg parlay. The tool never places bets.
- **"Good" means beating the price.** A leg is good when its estimated chance of hitting is higher than the chance FanDuel's odds imply. It is graded per leg, never per parlay. The track record is always shown.
- **Streaks are shown, not trusted.** The ChatGPT research found streaks predict poorly, so picks are ranked by value, not by streak.
- **Markets (v1):**
  - QB: passing yards, rushing yards
  - RB: rushing yards, receiving yards, receptions
  - WR/TE: receiving yards, receptions
  - Standard over/under lines only.
- **Deferred:** milestone lines ("20+ yards") need the paid odds plan. TDs come after that. Moneylines and spreads come later.
- **Timing:** one run per window, about 80 min before kickoff (after inactives are posted), by email. No night-before preview in v1.
- **Money:** free data only (The Odds API free plan, about 360 of 500 credits/month). The $30/month plan is reconsidered only after the 27-game real-price test and the live paper test show an edge. Stakes stay $1–2 for the first season.
- **Process:** drop the ChatGPT-era review gates and hash bureaucracy. Keep the honest-testing rules: only use information available before kickoff, set thresholds before seeing results, and treat missing data as missing, not zero.

## 2026-12-04 — Build plan approved (PLAN.md)
- **Order:** 1 data refresh → 2 calibration backtest → 3 real-price test on the 27 saved games → 4 email and pick logging → 5 live paper run. Fast path: run step 3 on the baseline model (2a) first, then the adjusted model.
- **Building happens only in Claude Code**, never in Claude chat/Work. Chat is for planning, docs and decisions.
- **Still open:** location of the old Codex repo and the 27 saved FanDuel games; Odds API key; where the live run lives (recommended: private GitHub repo plus GitHub Actions); email method (recommended: Gmail SMTP app password); the step 3 "go" rule (recommended: beats average implied chance and both baselines).

## 2026-12-04 — Setup done in chat, not building
- gp4vp creates the GitHub repo and gets the Odds API key. Claude (chat) does the rest of the setup: project folder `~/Documents/nfl-props-tool`, docs, `CLAUDE.md`, `.gitignore`, `.env` placeholder, and organizing old work into `reference/`. Setup is not building; no analysis code was written.
- The API key never goes through chat. gp4vp pastes it into the local `.env` file himself.

## 2026-12-04 — Skills choice
- **Superpowers is the main skill set** (planning, test-first, debugging, verify-before-done). The Karpathy-style guidelines are not installed as a separate plugin; their four principles are copied into CLAUDE.md in our own words, to avoid two overlapping rule sets.
- GitHub repo: https://github.com/gp4vp/Props_Research (local folder already has this as its `origin`; the first push happens from Claude Code).

## 2026-12-04 — Step 1 (data refresh) findings and decisions
- **Odds API: the free plan returns FanDuel player props.** One check on Dec 4 (Lions at Falcons, Dec 6): `player_reception_yds` from FanDuel, 16 outcomes (8 players, two days before kickoff). Cost 1 credit; 499 left. Blocker 2 is resolved: Steps 4–5 stand as planned.
- **Old audit counts reproduced exactly** (76,974 rows, 1,152 games, and every season's count). The old cut was "games played by the Oct 9, 2026 pull date" (only Thursday's Week 5 game), not "Weeks 1–5". The plan text was corrected in code.
- **Table scope:** QB, RB, FB, WR, TE regular-season player-games, 2022 through the last played 2026 game. Lags (last 5 games, by date, crossing seasons) for passing/rushing/receiving yards, receptions, targets, carries, target share and snap %.
- **Eligibility gap, for Step 2 to settle:** 3,979 offensive player-games (2022–26) show the player on the field (median ~14% of snaps) but with no stat row, so their true 0-yard games are absent. Left out of the table for now (counted, not dropped silently). Recommendation for Step 2: add them back as played-with-zero games, since leaving them out makes hit rates on overs look better than they are.
- **Inactives source (Blocker 6):** nflverse weekly rosters mark inactives (`INA`) but carry **no timestamp**, and nflverse injury reports have a `date_modified` timestamp only for 2022–2024 (none for 2025–26). Neither proves the data is out 80 minutes before kickoff. Recommendation: use the ESPN feed for live inactives in Step 4; check its timing then.
- **Weather in the schedule is patchy:** wind is filled for 96/187 outdoor games in 2022, ~97% in 2024–25, and 44/123 in 2026. Step 2b must treat missing wind as missing. Stadium coordinates are not added yet (no sourced list); needed only if a weather API is used.
- **FTN charting** exists for every season 2022–2026.

## 2026-12-04 — Step 2a pre-registration (written and pushed before any backtest run)
These rules are fixed now and are not changed after seeing results. 2023–2025 are scored once.
- **Old method found:** the F3D code is in `reference/old-codex/scripts/mvp1_f3d.py` (byte-identical copy; full old folder at `~/iCloud Drive (Archive)/Documents/NFL-Prop_research/NFL_Research_Feasibility_Audit_v0.1/`).
- **Zero-stat games:** a player-game with no stat row is added as a zero-stat game **only** when snap data shows the player had offensive snaps. No snaps = did not play = no leg (void). 3,979 rows added; 75 snap rows had no ID link and were skipped (counted).
- **Markets (spec v1):** passing yards (QB); rushing yards (QB, RB); receiving yards (RB, WR, TE); receptions (RB, WR, TE). FB excluded.
- **Proxy lines:** take the median of the player's last 5 played games for that stat (any season, strictly before the game), needing at least 3. Test **three lines** per player-game and market: 80%, 100% and 120% of that median, each set to `floor(x) + 0.5` (always a .5 line, no pushes). If two of the three land on the same line, the duplicate is dropped.
- **Realistic-line floor (assumption, not checked against FanDuel):** a line is skipped below passing 100.5, rushing 5.5, receiving yards 5.5, receptions 1.5.
- **Estimate (old F3D, unchanged):** from the player's earlier games **in the same season**: Jeffreys = (games over the line + 0.5) / (games + 1); plain hit rate = games over / games. "Over" means strictly above the line. Needs at least 3 earlier same-season games, otherwise no leg.
- **Scored:** 2023, 2024, 2025 regular season. 2022 only feeds lines.
- **Bands:** 10-point bands of the Jeffreys estimate. A band with fewer than 100 legs is merged with its neighbour toward 50% until it has 100.
- **Pass bar (per market, pooled 2023–25):** every band's actual hit rate within ±5 points of its average estimate, **and** Jeffreys Brier score lower than plain hit rate's on the same legs. Step 2a passes only if all four markets pass. Season and position splits are information only.
- **If it fails:** nothing is tuned on 2023–25; report and stop.

## 2026-12-04 — Step 2a result: baseline FAILS the pass bar; v0 NOT frozen
Run once on code commit `c8d7b8a`, after the rules were pushed in `da993f9`. 54,548 legs (2023–25; 18,208 at 80%, 22,023 at 100%, 14,317 at 120% lines; 1,783 on zero-stat games).
- **Beats the plain hit rate: yes, in all four markets** (Brier: passing 0.217 vs 0.223, rushing 0.242 vs 0.248, receiving 0.242 vs 0.246, receptions 0.229 vs 0.235).
- **Bands within ±5 points: no, in all four markets.** Middle bands (30–60%) are mostly within 5 points. The edges are overconfident: estimates of 70%+ come true 10–22 points less often, and estimates under 20% come true 6–15 points more often. Worst gap: passing 16.0, rushing 18.7, receiving 22.1, receptions 21.0 points.
- **Not a bug:** 3 legs re-computed by hand match exactly; average estimate ≈ actual rate in every market (e.g. receiving 44.7% vs 44.8%). Overconfidence is largest with 3–5 games of history (76% estimated vs 58% actual, receiving) but remains with 10+ games (76% vs 66%). The 100% line alone also fails (worst gaps 8.6–22.1), so the 3-line rule did not cause it.
- **Per the pre-registration, nothing was tuned on 2023–25 and v0 is not frozen.** The next move is gp4vp's decision.
- **Independent review (one reviewer):** failure confirmed genuine. 400 legs rebuilt independently all match; no bug inflates the gaps. One rule breach found: 1,050 existing stat rows with 0 offensive snaps (mostly kick/punt returners) were still scored (123 legs, all misses) and fed lines/history; the "no snaps = no leg" rule was only applied to the added zero-stat rows. Measured effect of removing them: worst gaps move ≤0.5 points (passing 16.0, rushing 18.9, receiving 21.9, receptions 21.4); verdict unchanged. **Not re-run** (2023–25 are scored once); to be fixed before any redo. Also noted: Step 2a uses player-based lines, not F3D's fixed yard thresholds, so it is not a like-for-like replay of F3D (old F3D also showed 2–7 point average calibration error).

## 2026-12-04 — Step 2a redo pre-registration (approved by gp4vp; written and pushed before any run)
2023–25 results have already been seen once, so this redo is a **sanity check, not clean validation**. Steps 3 and 5 are the clean tests.
- **Everything from the first 2a pre-registration stays**, except as changed here.
- **Kick-returner fix:** any player-game with 0 offensive snaps is removed before legs are built: it is never a scored leg and never feeds a line or history. A player-game whose snap value is missing is kept (unknown is not zero).
- **Estimate:** pulled hit rate = (games over the line + 0.5 × k) / (games + k), from the player's earlier same-season games. k = 1 is the old Jeffreys formula; bigger k pulls harder toward 50%.
- **One global k for all markets**, chosen on **2023 legs only**, from k = 1, 2, …, 40. Choice rule: the k with the smallest worst band gap across all four markets (bands and pooling as before); ties go to the lower total Brier score, then the smaller k. k is written down before 2024–25 legs are scored.
- **Scored once:** 2024 and 2025 regular season.
- **Pass bar:** on 2024–25, in each of the four markets, every 10-point band within ±5 points of its actual hit rate (bands under 100 legs merge with their neighbour toward 50%), **and** a lower Brier score than the plain hit rate on the same legs.
- **If it fails:** no third variant. Report the table and stop.

## 2026-12-04 — Step 2a redo result: FAILS again (3 of 4 markets); v0 NOT frozen; no third variant
Run once on code commit `9965341`, after the rules were pushed in `6d75844`. **2023–25 had already been seen, so this is a sanity check, not clean validation; Steps 3 and 5 are the clean tests.**
- **Kick-returner fix:** 848 player-games with 0 offensive snaps (2022–25) removed before building legs.
- **k chosen on 2023 only: k = 7** (worst 2023 gap 9.9 points; k = 1, the old Jeffreys, had 24.9). Written to `k_choice_2a_redo.json` before 2024–25 legs were built.
- **2024–25, scored once (36,305 legs):**
  - Rushing yards: **pass** (worst gap 3.7 pts; Brier 0.237 vs plain 0.247).
  - Receiving yards: fail (worst 7.5 pts, the 70–90% band: 72.6% estimated vs 65.1% actual; Brier 0.238 vs 0.247).
  - Receptions: fail (worst 6.5 pts, the 30–40% band: 35.1% vs 28.6%; Brier 0.226 vs 0.234).
  - Passing yards: fail (worst 9.0 pts; too high at the low end, too low at 50–70%; Brier 0.218 vs 0.223).
- **Beats the plain hit rate in all four markets.** Worst gaps fell from 16–22 points (first run) to 3.7–9.0.
- Per the approved rule, no third variant is tried. Next move is gp4vp's.
- **Independent review: verdict genuine.** All reported numbers recomputed and matching; k = 7 re-derived from 2023 legs rebuilt with data cut at end of 2023 (no 2024–25 leak). Information only (not a re-tune): no k in 5–15 passes all four markets on 2024–25, because passing wants a smaller k and receiving/receptions a larger one. Minor: the report field `brier_jeffreys` holds the pulled estimate's Brier in the redo output.

## 2026-12-04 — Step 2b pre-registration (approved by gp4vp; written and pushed before any run)
**2023–25 have been seen, so Step 2b is a sanity check, not clean validation. Steps 3 and 5 are the clean tests.** Plan: `docs/superpowers/plans/2026-12-04-step2b-context-blocks.md`.
- **Starting point:** v0-candidate = pulled hit rate with k = 7, on exactly the Step 2a redo legs. Not frozen as v0.
- **Blocks, one try each, fixed order:** (a) game total and spread, (b) role/usage (last-5 target share, carry share, snap %), (c) opponent defence vs position (what the opponent allowed to this position in its last 5 games), (d) weather (wind; dome/closed = 0 wind; outdoor with no wind recorded = missing; indoor flag; no rain data in free sources), (e) teammate injuries (target and carry share vacated by teammates listed Out). FTN/scheme skipped.
- **How a block adjusts:** per market, logit(p) = logit(p_current) + Σ c·z. z = feature standardised with its 2023 mean and SD for that market; c fitted on 2023 legs only, with logit(p_current) as a fixed offset and no intercept (the starting estimate is never refitted). Kept blocks stay in; each new block refits on 2023 with all kept features plus its own. A missing feature value adds nothing for that leg (no nudge), never a raw 0. Spread/total are the schedule's pregame betting lines.
- **Keep rule:** keep a block only if, on 2024–25, the overall Brier score (all four markets) is lower than without it **and** no market's worst band gap gets larger (compared at 0.1-point precision). No retries, no variants.
- **Block (e) timing rule:** a teammate's Out status counts only if its injury-report record was last modified **before that team's kickoff** (`date_modified` < kickoff). A record modified after kickoff, or with no timestamp, or with no matching kickoff, does not count. Checked before writing these rules: timestamps exist for 2022–2024 (all but one Out record stamped before kickoff, median ~46 hours before) but **not for 2025**. So block (e) is **untested for 2025 and cannot be kept**. It is still fitted on 2023 and its 2024-only effect is reported as information.
- **Pass bar:** on 2024–25, every band within ±5 points in each of the four markets (bands under 100 legs merge toward 50%), and a lower Brier than the plain hit rate.
- **Stop after (e).** v1 = v0-candidate + kept blocks, frozen whether or not it passes, and reported next to v0-candidate. No further tuning.

## 2026-12-04 — Step 2b result: v1 FROZEN = v0-candidate + role/usage; still fails the pass bar
Run once on code commit `31b0a32`, after the rules were pushed in `a0dacd1`. **2023–25 have been seen, so this is a sanity check; Steps 3 and 5 are the clean tests.** Fit on 18,385 legs (2023), checked on 36,305 legs (2024–25). Feature coverage 100% except wind (93–98%) and injuries (0% in 2025, by the timing rule).
- **Block decisions (one try each):**
  - (a) game total/spread: **dropped** (Brier 0.23255 → 0.23251, but passing worst gap 9.0 → 9.6 and receiving 7.5 → 9.2).
  - (b) role/usage: **kept** (Brier 0.23255 → 0.23188; worst gaps passing 9.0 → 7.5, receiving 7.5 → 5.7, receptions 6.5 → 6.2, rushing 3.7 → 2.6).
  - (c) opponent: **dropped** (Brier 0.23188 → 0.23182, but passing 7.5 → 8.6, receiving 5.7 → 7.0).
  - (d) weather: **dropped** (Brier got worse, 0.23188 → 0.23229).
  - (e) injuries: **untested for 2025, not kept.** Information only, 2024: Brier 0.23181 → 0.23177, but receiving worst gap 3.4 → 12.0.
- **v1 frozen** = v0-candidate (pulled hit rate, k = 7) + per-market role nudge (last-5 target share, carry share, snap %). Coefficients in `models/v1.json`.
- **v1 on 2024–25:** rushing **pass** (worst 2.6 pts); receiving fail (5.7, the 70–90% band); receptions fail (6.2; estimates run ~5–6 points high through the 30–50% bands); passing fail (7.5; too high at the low end, too low at 50–70%). Beats the plain hit rate in all four markets (Brier 0.2175/0.2367/0.2248/0.2372 vs 0.2225/0.2470/0.2342/0.2473).
- **v0-candidate on 2024–25 (for comparison):** worst gaps passing 9.0, receiving 7.5, receptions 6.5, rushing 3.7.
- Per rule 4, no further tuning.
- **Independent review: verdict genuine.** No leakage in blocks (a)–(d) or in (e)'s timing (400 player-games recomputed by brute force, 0 mismatches); v1 reproduced exactly from `models/v1.json` with the code at `31b0a32`; every keep/drop decision follows the rule.
- **Correction (bug fixed, test added):** block (e)'s vacated share was multiplied by the player's number of legs in that game. Fixed in `props/context.py` with `test_vacated_share_not_multiplied_by_number_of_legs`. Corrected information-only numbers replace the ones above: 2024 only, Brier 0.23181 → 0.23152, receiving worst gap 3.4 → 13.2; on 2024–25, Brier 0.23188 → 0.23175, receiving 5.7 → 10.5. Block (e) would have been dropped even with 2025 timestamps. v1 is unaffected (it does not use block (e)).
- **Known weakness of frozen v1 (not changed):** in the passing market, QB "target share" is almost always 0 (5% of legs non-zero, trick plays), so its tiny spread makes a few nudges large (1.7% of passing legs move by more than 0.5 on the log-odds scale). It follows the pre-registered "same features for every market" rule; flagged for Steps 3 and 5.

## 2026-12-04 — Step 3 pre-registration (approved by gp4vp; written and pushed before any scoring or any look at outcomes)
Plan: `docs/superpowers/plans/2026-12-04-step3-real-price-test.md`. Data: `reference/old-codex/outputs/phase1d2/` (28 saved Odds API responses, Weeks 6–7 2026; all 28 match their saved SHA256; no API key in any file). No Odds API credits are used.
1. **Versions:** frozen **v1 is the primary version**. v0-candidate (pulled hit rate, k = 7) is secondary. Both are scored once, together, and reported separately.
2. **Games:** only the 27 timely games: a game counts only if its saved response was received before that game's `decision_cutoff_utc` in `pilot_plan.json` (computed from the manifest). Houston–Jacksonville (late) is excluded. FanDuel only. Markets: passing, rushing and receiving yards (no receptions were saved).
3. **Implied chance (de-vig):** simple proportional scaling: each side's raw implied chance (from its American odds) divided by the sum of both sides' raw implied chances. If only one side is saved, the raw implied chance is used and the line is flagged.
4. **Names:** a FanDuel name matches a player on either team's 2026 weekly roster for that week if the normalised (case, punctuation, Jr/Sr/II/III removed) `full_name` or `football_name + last_name` is equal. 0 matches = unmatched; 2+ different players = ambiguous. Both are dropped, counted and reported by name. No guessed matches.
5. **Eligible player-lines:** passing (QB), rushing (QB, RB), receiving (RB, WR, TE). Others counted as out of scope. An estimate needs at least 3 earlier 2026 games; otherwise abstain (counted). Player-games with 0 offensive snaps are excluded; a matched player with no stat row and no offensive snaps did not play → void (counted, not graded).
6. **Our chance of the over:** v0-candidate = (earlier 2026 games over the line + 3.5) / (games + 7); v1 = v0-candidate plus the frozen role nudge in `models/v1.json`. Chance of the under = 1 − chance of the over.
7. **Picks:** for each player-line, take the side with value (our chance − implied chance) ≥ 5 points and our chance ≥ 40%; if both sides qualify, the larger value. Max one leg per player (his highest-value leg). Ties → player name order.
8. **Baselines**, on the same eligible player-lines, one leg per player, with the **same number of legs as the version they are compared with**:
   - *LinesMate rule:* the side with the highest hit rate over the player's last 10 played games before kickoff (any season; over = stat > line, under = stat < line); the N highest. Ties → shorter price, then name.
   - *Favorites rule:* the N sides with the shortest FanDuel price (highest raw implied chance). Ties → name.
9. **Grading:** over wins if stat > line, under if stat < line; equal = push (excluded from hit rate, stake returned in profit/loss). Profit/loss: flat $1 per leg at the saved American odds.
10. **Measures:** per version and per baseline, pooled and per market: legs, pushes, voids, hit rate, average vig-free implied chance of the picked side, edge = hit rate − average implied chance, profit/loss and ROI. Bootstrap: resample the 27 games with replacement, 2,000 times, seed 20261204; 95% range for edge and profit/loss. Fewer than 40 legs → "too thin to read".
11. **GO rule:** uses **v1's legs and v1's own baselines** (built at v1's leg count). GO if v1's pooled edge > 0 **and** > the LinesMate rule's pooled edge **and** > the favorites rule's pooled edge; otherwise NO-GO, and we stop and rethink before Step 4. If v1's edge bootstrap range includes 0, also say "unclear" next to the verdict. No market subset chosen after seeing results.
12. **One run, no tuning.** A bug found later is fixed test-first and reported openly.

## 2026-12-04 — Step 3 result: NO-GO (unclear) — stop and rethink before Step 4
Run once on code commit `3b82571`, after the pre-registration was pushed in `8bdd502`. No Odds API credits used. Under the GO rule (rule 11), v1 had to beat 0 and both baselines; it beat none of them. The 95% range for v1's edge includes 0, so the verdict is also "unclear".
- **Data:** 27 timely games (HOU–JAX excluded as late); 565 FanDuel player-lines (345 receiving, 166 rushing, 54 passing), 0 one-sided. 562 matched by name; **unmatched:** Drew Ogletree, Joshua Palmer; **ambiguous:** DeVonta Smith. 506 lines could be estimated; 51 abstained (fewer than 3 earlier 2026 games) and 5 were out of scope.
- **v1 (primary), 176 legs:** hit 48.3% vs implied 50.0% → **edge −1.7 pts** (95% range −8.7 to +6.0); P/L **−$16.33** on $176 staked (ROI −9.3%). Per market: passing 13 legs, edge −26.9 (too thin to read); receiving 120 legs, edge −0.1; rushing 43 legs, edge +1.2. No pushes, no voids.
- **v1's baselines (same 176 legs):** LinesMate rule edge **+5.3** (range −2.3 to +13.3), P/L +$7.00, 1 void; favorites rule edge **−2.4** (range −11.0 to +6.5), P/L −$18.16, 1 void.
- **v0-candidate (secondary), 162 legs:** edge −0.7 (range −9.5 to +6.9), P/L −$11.76. Its baselines: LinesMate +5.8, favorites −1.9.
- **Notable, not acted on (no subset picking):** the simple LinesMate rule did best, almost all of it from receiving (125 legs, edge +10.7, range +2.5 to +19.2). This was not a pre-registered hypothesis; with 27 games it is a lead for the rethink, not a finding.
- **Box-score spot check (5 random v1 legs, seed 20261204, vs ESPN box scores): 5/5 match.** Jalon Daniels rush 39 (Under 32.5, loss); Seth McGowan rush 46 (Over 13.5, win); Dak Prescott pass 258 (Over 272.5, loss); Josh Allen pass 255 (Over 242.5, win); Jordan Watkins receiving 56 (Under 25.5, loss).
- **Limits:** only 27 games over 2 weeks, so every range is wide; lines were saved at kickoff − 60 minutes, while the live plan uses − 80 minutes.
- **Independent review (opus, read-only): verdict genuine.** The reviewer rebuilt everything from the raw files. All 176 v1 legs, the estimates, the prior-5 features, the LinesMate scores, the grades, the de-vig, the 562 name matches and the bootstrap ranges match, with 0 differences. No look-ahead was found. No code bug changes any number.
- **Two rule readings, recorded openly (no code change, no re-run; changing them after seeing results would be tuning):**
  1. *"One leg per player"* was applied **across the whole test**, not per game. 70 players qualified in both weeks but kept one leg. Read per game, v1 would have 246 legs with edge **+4.0** (still behind LinesMate's +5.4, so still **NO-GO**). This shows how fragile the sign of v1's edge is.
  2. *Favorites tie-break:* 95.7% of sides are priced −113/−113, so this baseline is mostly decided by tie-breaks. The code broke remaining ties by market, line and then side, so Over came first and 162 of 176 legs are Overs. If ties went to the Under, favorites would read **+3.4**, still below LinesMate. The verdict holds either way.
  - Future tests must state both rules exactly in the pre-registration.
- **Minor, noted:** Cody White (BUF–LV) has no snap data in 2026, so his role nudge is skipped for the missing feature, as the rule says. He played and was graded normally. Kyle Juszczyk is RB on the roster and FB in player_games; the roster position is used, as the rules allow.

## 2026-12-04 — Step 5 pre-registration: live paper run, Week 13 (Dec 6) through Week 18 (approved by gp4vp; pushed before the first live capture)
Step 3 was NO-GO (unclear). gp4vp chose a free, paper-only live test instead of a rethink session. PLAN Steps 4 and 5 are built together, small. Plan: `docs/superpowers/plans/2026-12-04-step5-live-paper-run.md`. Never bet, never spend money.
1. **Windows:** regular-season games grouped by start date and time (ET) from the nflverse schedule, re-read every run (Week 18 times are TBD). Sunday 16:05 and 16:25 are one "Sun 4pm" window. Christmas Friday and Saturday windows count like any other.
2. **Capture:** once per window, when the first kickoff is 75–120 minutes away (target 90; gp4vp's choice over the spec's 80). Saved: FanDuel passing/rushing/receiving yards over/unders per game, plus one game total + spread call per window. A missed window is logged as missed, never back-filled.
3. **Credit cap:** the Odds API's own monthly count (`x-requests-used`) is read on every call. A paid call is skipped and logged `budget_stop` if it would take the month past **400** (stricter than the project's 450). A missing count is treated as a stop, never as zero. Expected ~230 credits in December, ~115 in January.
4. **Candidates:** exactly as Step 3. Proportional de-vig; exact name match against the latest 2026 weekly roster at or before that week; passing QB, rushing QB/RB, receiving RB/WR/TE; ≥3 earlier 2026 games. Frozen v1 and v0-candidate, no tuning.
5. **Four strategies per window, max one leg per player per window** (this settles the Step 3 ambiguity):
   - **v1:** value ≥ 5 points and chance ≥ 40% → N legs.
   - **v0-candidate:** same rule, top N by value.
   - **LinesMate rule:** best last-10 hit rate, top N; ties → shorter price, then name.
   - **Favorites rule:** shortest price, top N; ties → **Under**, then name (fixes Step 3's Over tilt).
   - All four use v1's N. N = 0 → the window logs "nothing qualified". Each pick logs price, our chance, implied chance and edge.
6. **Email per window:** "PAPER PICKS - DO NOT BET" in the subject and body.
   - v1's top 3–5 legs by value; if fewer qualify, it sends fewer and says so.
   - One 2–3 leg parlay from those legs: different games where possible, never opposing legs in one game.
   - A one-line reason per leg, built from the data.
   - A weekly grade summary on Tuesday.
7. **Grading:** per leg, never per parlay. Rules as Step 3: a push is excluded from the hit rate with the stake returned; a player who didn't play is void; 0 offensive snaps is excluded.
   - **Every logged leg counts, not only the emailed ones.**
   - Running table per strategy, pooled and per market: legs, hit rate, average implied chance, edge, 95% bootstrap range by game (2,000 reps, seed 20261204), $1 P/L.
8. **Stop rule (after Week 18 is graded):** **GO only if a strategy's pooled edge is ≥ 3 points and its 95% bootstrap range lies entirely above 0. Otherwise close the project.**
   - Per-market results are reported but cannot trigger GO.
   - With four strategies there are four chances to pass by luck; the final report will say so.
- **Step 5 build, independent review (opus, 2026-12-04): "not ready" → fixed before going live** (each fix test-first, suite 128 passed):
  1. *Critical:* a crash during capture lost the record, so the next run paid for the window again. Fixed: each paid response is saved and recorded as it arrives, and a retry pays only for missing games (`test_crash_midway_records_progress_and_retry_pays_only_missing`).
  2. *Critical:* a missing credit count crashed the run after paying, and the next run paid again. Fixed: it now stops and records `budget_stop` (`test_missing_header_on_paid_call_stops_and_records`).
  3. *Important:* a failed log push showed as success. Fixed: the run fails visibly.
  4. *Important:* Saturday night had only 2 capture tries. Fixed: the cron now covers it; every remaining window (30) gets at least 3 tries, checked by simulating the crons against the real schedule.
  5. *Important:* GitHub Actions minutes. The repo is private, so 2,000 free minutes a month. Capture hours were cut to 16:00–00:59 UTC: about 180 runs a week, ~800–1,000 minutes a month (estimate, to be checked after the first weekend).
  6. *Minor:* a failed data download or email is now recorded as `error` and retried free until kickoff (`test_failed_data_load_is_recorded_and_never_paid_twice`).
  7. *Ruling:* v0-candidate can log fewer than N legs if fewer of its own picks qualify (rule 5: "same rule, top N"). Its legs are never padded.
  8. *Minor:* the error messages now say clearly when a secret is missing.
- **Delivery changed (gp4vp, 2026-12-04, before going live): GitHub issues instead of Gmail.**
  - Picks and the Tuesday summary are posted as issues in the repo that @-mention gp4vp. They are created with the Action's built-in token (`issues: write`).
  - All Gmail code and the GMAIL_* / EMAIL_TO secrets are removed. The only secret is ODDS_API_KEY.
  - The content is unchanged (rule 6). Log field names such as `emailed` now mean "delivered".

## 2026-12-06: GitHub schedule unreliable, so runs wait and chain
- **Evidence:** on Sat Dec 5 and Sun Dec 6, about 3 of roughly 80 scheduled capture slots fired, 3-8 hours late. Zero fired in the Sun 1pm band (16:00-16:45 UTC), so that window was missed (logged "missed", 0 credits). GitHub documents that scheduled runs can be delayed under high load and dropped.
- **Change (`2d4ec56`, tests first):** `next_capture_at` (90 min before the next window still in or before its 75-120 band) and `wait_and_run`: a run waits up to 330 min on the runner for that time, captures, then starts the next run (workflow_dispatch) if another capture is within 330 min. Crons moved off the top of the hour (:07/:37, from 11 UTC). The capture band and target (75-120, aim 90) are unchanged.
- **Cost:** about 6,000 runner minutes in December, against about 2,000 included on a private repo. Decision for gp4vp: go public (free), pay (~$24), or cap waits.

## 2026-12-19: Fix the 4 live-delivery reliability gaps (retry, chain-on-failure, 25h relay, live-tip checkout)
- **Evidence (from Dec 6–19 GitHub Actions logs):**
  1. `nflreadpy` downloads timed out after 30s (`ConnectionError`) on Dec 13 4pm (`49134511462`) and Dec 19 5pm (`50507202267`), failing immediately on the first try.
  2. When a run failed, `wait_and_run` exited before writing `chain=true` and `Hand on to the next run` required `success()`, breaking the chain so later windows that day (Dec 13 night) had no waiting runner.
  3. Mon/Thu and Saturday windows relied on a cron firing within 330 min (afternoon ET). GitHub dropped crons for 15–27 hours at a time (e.g. Mon Dec 7 last cron 07:49Z; Thu Dec 10 only `grade` fired at 01:32Z; Mon Dec 14 last cron 13:51Z), so early runs saw `mins > 330` and exited without waiting or chaining.
  4. Queued run `50531550846` (Dec 19) checked out its queue-time `GITHUB_SHA` (`10f40c2`) instead of the just-pushed `main` (`eb91112`), re-captured the window, and hit a rebase conflict in `logs/` with no `git rebase --abort` between retries.
- **Changes (all test-first; model, 75–120 capture band, and `logs/` untouched):**
  1. `_retry` (3 tries, 5s pause) around `data_loader` in `run_windows` and `grade_and_summarise`, and around `load_schedule`.
  2. `wait_and_run` computes and writes `chain=true/false` in a `finally` block; `Hand on to the next run` runs on `always() && !cancelled() && steps.logs.outcome == 'success'`.
  3. Added a 25-hour relay horizon (`CHAIN_HORIZON = 1500` min, sleeping at most `330` min per runner hop), expanded starter crons to all 24 UTC hours on game days (`0,1,4,5,6`) plus Wed `22-23` UTC and Tue `0` UTC, and let `grade` runs also output `chain=true` when a window is within 25h. Saturday night now chains straight into Sunday, Sunday night chains straight into Monday night (23.9h), and overnight/morning crons start Thursday and Saturday relays early without needing afternoon crons.
  4. `actions/checkout@v4` now uses `ref: main` and `fetch-depth: 0`; `.gitattributes` sets `logs/*.jsonl merge=union`; `Commit logs` aborts failed rebases (`git rebase --abort`) before retrying.
- **Runner-minute estimate:** ~1,228 minutes used Dec 5–19. With the 25h relay horizon, Dec 20–31 (13 windows) will use ~9,500–10,900 additional minutes (~10,700–12,200 total for December), and Jan 1–10 (~5–7 windows through Week 18) will use ~4,500–6,000 minutes. On a private Free repo (2,000 free min/month, $0.006/min after), that is ~$52–$61 in December and ~$15–$24 in January (and GitHub blocks runs at 2,000 min—likely Dec 20—unless a payment method/spending limit is set or the repo is made public, which is $0).
