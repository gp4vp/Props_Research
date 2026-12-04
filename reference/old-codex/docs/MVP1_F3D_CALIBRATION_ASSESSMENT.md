# MVP1-F3D calibration assessment

The fixed five probability bins and Wilson 95% intervals for observed event rates are in `outputs/mvp1_f3d/calibration_reliability.csv`, including empty and <30-row cells. ECE below is a **descriptive, bin-dependent** average absolute forecast/observed gap on scored rows. All thresholds are hypothetical. Each threshold in a market has the same 2025 game denominator: QB 595, RB 1,485, WR 2,262, TE 1,147.

| Market | Yard threshold | Observed rate | Jeffreys ECE | Normal ECE | Normal mean p − observed |
| --- | ---: | ---: | ---: | ---: | ---: |
| QB passing | 180 | .590 | .068 | .061 | −.043 |
| QB passing | 230 | .385 | .060 | .062 | −.010 |
| QB passing | 280 | .178 | .072 | .073 | +.037 |
| RB rushing | 10 | .627 | .041 | .085 | +.050 |
| RB rushing | 30 | .414 | .021 | .065 | +.065 |
| RB rushing | 60 | .209 | .040 | .034 | +.018 |
| WR receiving | 15 | .576 | .038 | .068 | +.068 |
| WR receiving | 35 | .352 | .043 | .095 | +.095 |
| WR receiving | 60 | .180 | .064 | .053 | +.053 |
| TE receiving | 10 | .613 | .046 | .042 | +.041 |
| TE receiving | 20 | .449 | .034 | .067 | +.067 |
| TE receiving | 40 | .205 | .051 | .057 | +.057 |

Normal ECE exceeds the smoothed frequency reference in 8 of 12 2025 cells and its mean probability exceeds the observed rate in 10 of 12. The largest gap is WR >=35: Normal mean p .447 versus observed .352, with ECE .095. RB >=10 has worse Brier and ECE than the smoothed rate. Some Normal proper scores improve while these calibration diagnostics worsen; neither a lower Brier nor a five-bin ECE alone certifies calibrated probabilities.

Reliability intervals describe event-rate sampling on the scored subset. Season-week bootstrap score intervals condition on the same subset and do not account for unresolved outcomes, source revisions, candidate/offer selection or prior use of 2024/2025. There is no untouched holdout.
