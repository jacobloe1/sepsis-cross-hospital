# Final exploratory evidence

All follow-up analyses are exploratory because Hospital B was already inspected. Models and thresholds are frozen; intervals are conditional on those fits, not retraining or new-hospital intervals.

## Transfer and pooled comparison

| Seed | A utility | B utility | B minus A (95% CI) | Pooled utility |
|---|---:|---:|---|---:|
| 7 | 0.2353 | 0.0713 | -0.1640 [-0.2347, -0.0852] | 0.1946 |
| 42 | 0.2294 | 0.0608 | -0.1687 [-0.2354, -0.0948] | 0.2071 |
| 2026 | 0.2734 | 0.0947 | -0.1786 [-0.2391, -0.1063] | 0.2267 |

The A and B bootstrap samples are independent patients. Pooled random fitting includes B development data and differs in exposure and case mix; this is not an isolated causal estimate of splitting strategy. Three-seed sample SD is distinct from these bootstrap intervals.

## Case mix and recorded availability

| Measure | A (full cohort) | B (full cohort) |
|---|---:|---:|
| Patients | 20336.00 | 20000.00 |
| Ever-positive patients (%) | 8.80 | 5.71 |
| Positive hours (%) | 2.17 | 1.41 |
| Median age | 64.67 | 62.00 |
| Median stay hours | 39.00 | 38.00 |
| Median completeness (%) | 19.98 | 19.28 |

Observation frequency means nonmissing hourly records, not the number of actual clinical measurements. See case_mix.json for all 34 variables and demographic/unit counts. These comparisons identify possible explanations, not causes.

## Subgroups

| Seed | B unit-2 sensitivity | Gap to overall B (95% CI), percentage points | Septic patients |
|---|---:|---|---:|
| 7 | 46.8% | -7.96 [-11.07, -4.86] | 428 |
| 42 | 41.6% | -13.71 [-16.81, -10.66] | 428 |
| 2026 | 32.6% | -16.19 [-19.01, -13.29] | 428 |

Intervals are pointwise, unadjusted, patient-clustered and reuse draws for subgroup and overall. Groups overlap. A point estimate exceeding the ten-point proposed deficit is not proof the true deficit exceeds ten points. Full hourly and early-case sensitivity intervals/counts are in inference.json.

## Calibration

| Cohort | Risk bin | Hours | Patients | Predicted | Observed (95% CI) |
|---|---|---:|---:|---:|---|
| A_test | 3 | 85 | 11 | 0.3427 | 0.0824 [0.0192, 0.3125] |
| A_test | threshold_region | 77749 | 3017 | 0.0161 | 0.0177 [0.0151, 0.0200] |
| B_transfer | 3 | 521 | 45 | 0.3402 | 0.0998 [0.0543, 0.1756] |
| B_transfer | threshold_region | 441962 | 18870 | 0.0153 | 0.0129 [0.0120, 0.0138] |

Threshold region is [0.5t, 2t), where t is the A-tuned probability threshold. Ten-bin ECE can hide higher-risk failures. Intervals resample whole patients, not hours. Sparse/single-patient bins cannot establish adequate calibration.

## Controlled vital-dropout stress

| Cohort | Suppressed | LR utility | Gated utility | SIRS utility | LR sensitivity | Gated coverage | Gate minus LR utility (95% CI) |
|---|---:|---:|---:|---:|---:|---:|---|
| A_test | 0% | 0.2294 | 0.2205 | 0.0721 | 67.3% | 96.8% | -0.0089 [-0.0211, 0.0007] |
| A_test | 25% | 0.1944 | 0.1832 | 0.0851 | 64.4% | 93.9% | -0.0112 [-0.0260, 0.0010] |
| A_test | 50% | 0.1774 | 0.1664 | 0.0832 | 61.2% | 86.8% | -0.0109 [-0.0301, 0.0059] |
| A_test | 75% | 0.1849 | 0.1196 | 0.0734 | 57.6% | 53.9% | -0.0653 [-0.1026, -0.0301] |
| A_test | 100% | 0.2259 | 0.0000 | -0.0060 | 52.3% | 0.0% | -0.2259 [-0.2779, -0.1675] |
| B_transfer | 0% | 0.0608 | 0.0601 | -0.0159 | 55.3% | 96.5% | -0.0007 [-0.0031, 0.0012] |
| B_transfer | 25% | 0.0276 | 0.0274 | -0.0146 | 52.8% | 94.3% | -0.0002 [-0.0035, 0.0027] |
| B_transfer | 50% | 0.0275 | 0.0265 | -0.0117 | 50.1% | 89.0% | -0.0010 [-0.0067, 0.0039] |
| B_transfer | 75% | 0.0610 | 0.0385 | 0.0122 | 46.6% | 60.7% | -0.0225 [-0.0365, -0.0083] |
| B_transfer | 100% | 0.1028 | 0.0000 | 0.0187 | 42.7% | 0.0% | -0.1028 [-0.1333, -0.0751] |

All patients/hours remain in denominators. Other inputs and labels are unchanged. The SIRS comparator sees the same corrupted vitals. Zero-dropout metrics match saved original revised results within 1e-10. One nested independent mask per patient tests observation dropout only: it does not simulate a validated hospital mechanism, missing-not-at-random shift, or clinical intervention. Bootstrap intervals do not include mask or retraining uncertainty.

## Supported conclusion

In this two-hospital retrospective experiment, capped logistic regression improves normalized utility over a partial SIRS rule but loses utility on transfer. Pooled random performance is higher than transfer performance, with confounding from B development exposure and cohort composition. Subgroup/calibration failures and the dropout experiment narrow reliance; the results do not establish clinical safety, benefit, or a generally useful abstention policy.

## Interpretation of the stress result

The gate reduces utility at 75% suppression on both cohorts, with paired conditional intervals excluding zero. Raw utility is non-monotonic despite decreasing hourly sensitivity, so an improved composite score under some corruption levels does not establish robustness. The other inputs, case mix, changing alert burden and score definition remain relevant. A zero-coverage policy is no model service, not evidence of safe deferral.

## Remaining limits

Only two hospitals; no independent fresh validation after B inspection; 50,000-hour fit/preprocessing cap; heuristic partial SIRS; no clinical review; pointwise subgroup intervals; no causal attribution, prospective outcomes or actual notification workflow. Boosted trees and training-cap/convergence sensitivity remain unimplemented. The independent dropout stress uses one saved fit and one mask realization.
