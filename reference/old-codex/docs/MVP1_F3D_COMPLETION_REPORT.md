# MVP1-F3D — historical threshold probability baselines

**Status:** Complete; stop for independent review. **Decision:** Simple chronological probabilities can be scored reproducibly on the F3A roster-derived population, but the results do **not** justify promoting a calibrated probability model or starting contextual probability development. The Normal distribution around the season-yard mean offers selective Brier gains with uneven calibration; unresolved outcomes and final-vintage timing limit the claim. 2024/2025 are previously exposed, not untouched holdouts.

The [specification](research/sprints/MVP1_F3D_EXPERIMENT_SPEC.md) fixed three **hypothetical research** yard thresholds per market from 2022–23 quantiles only. These were never represented as historical sportsbook lines. It compared a raw earlier-game attainment rate, fixed Jeffreys-smoothed attainment, and a Normal tail around F3A's season-yard mean. The Normal spread uses only residuals from strictly earlier season-weeks. No target-game stat, opportunity or label enters a predictor.

## 2025 later evaluation

All three methods have the same scored game count within each market in 2025: QB 595, RB 1,485, WR 2,262, TE 1,147. The table gives raw / Jeffreys / Normal Brier and the paired Normal-minus-Jeffreys difference with a 95% season-week block interval. Negative differences favor Normal. [The full scorecard](outputs/mvp1_f3d/threshold_scorecard.csv) includes Brier and log loss, all denominators, events, ECE and uncertainty for every period, season, market, threshold and method. [Paired comparisons](outputs/mvp1_f3d/paired_comparisons.csv) include identical-row log differences.

| Market | Hypothetical >= yards | Raw / Jeffreys / Normal Brier | Paired Normal − Jeffreys [95% interval] |
| --- | ---: | ---: | ---: |
| QB passing | 180 | .2298 / .2095 / .2058 | −.0037 [−.0112, +.0050] |
| QB passing | 230 | .2436 / .2238 / .2225 | −.0013 [−.0089, +.0060] |
| QB passing | 280 | .1725 / .1622 / .1516 | −.0105 [−.0172, −.0043] |
| RB rushing | 10 | .1400 / .1306 / .1422 | +.0116 [+.0057, +.0170] |
| RB rushing | 30 | .1638 / .1547 / .1490 | −.0056 [−.0097, −.0010] |
| RB rushing | 60 | .1362 / .1329 / .1286 | −.0043 [−.0092, +.0004] |
| WR receiving | 15 | .2080 / .1902 / .1875 | −.0027 [−.0088, +.0025] |
| WR receiving | 35 | .1970 / .1838 / .1807 | −.0031 [−.0066, +.0006] |
| WR receiving | 60 | .1368 / .1321 / .1274 | −.0047 [−.0084, −.0014] |
| TE receiving | 10 | .2051 / .1871 / .1798 | −.0072 [−.0144, −.0002] |
| TE receiving | 20 | .2121 / .1962 / .1862 | −.0100 [−.0150, −.0054] |
| TE receiving | 40 | .1434 / .1393 / .1336 | −.0057 [−.0120, +.0001] |

The Normal Brier difference is favorable in 11/12 2025 cells, but six paired intervals cross zero; RB >=10 is clearly worse. Individual-year differences are in the paired CSV: QB all three and TE all three are numerically favorable in each 2022–25 year; RB >=10 is mixed, and WR lower thresholds are mixed. This repeats some numerical directions but does not establish calibrated probabilities. [Calibration assessment](MVP1_F3D_CALIBRATION_ASSESSMENT.md) shows Normal ECE worse than Jeffreys in 8/12 2025 cells; WR >=35 forecasts average .447 against .352 observed. Simple shrinkage materially reduces raw rate log loss from early 0/1 probabilities; the complete log score rows remain in the scorecard.

## Population and decision

The [population report](MVP1_F3D_POPULATION_COVERAGE_REPORT.md) and scorecard separate each threshold's candidate, ACT/INA, cold-start, forecast available, unresolved, scored and event counts. In 2025, 968/1,829/2,835/1,601 QB/RB/WR/TE candidates receive a forecast, but 373/344/573/454 of those have unresolved outcomes. The 2022–23 Normal model additionally abstains until 30 earlier residuals exist. No missing target becomes a zero or non-attainment. The scored subset does not establish all-candidate calibration.

**F3D decision:** Retain the simple Jeffreys historical rate as a transparent probability reference and the Normal season-mean tail as an unpromoted diagnostic challenger. The mixed calibration, one clear Brier loss and unresolved candidate outcomes make further probability-model development premature on this evidence. A future independently authorized study would need point-in-time candidate/outcome reconciliation and later evidence; F3D stops here. F3C's accepted negative result stands: its recent opportunity/efficiency products do not replace the direct season-yard reference.

## Reproduction

Run from the repository root with pinned local inputs:

```bash
./.venv/bin/python scripts/mvp1_f3d.py
./.venv/bin/python scripts/verify_mvp1_f3d.py
./.venv/bin/python -m unittest tests.test_mvp1_f3d -v
```

The verifier passed 34,552 candidate keys, 103,656 threshold rows, 252 score cells and 84 paired cells. Both focused tests passed. [Manifest](outputs/mvp1_f3d/manifest.json) pins inputs, script, specification and outputs; [methodological audit](MVP1_F3D_METHODOLOGICAL_AUDIT.md) explains the limits. The independent-review bundle includes these artifacts and the row-level forecasts. No contextual model or next sprint was started.
