# Final class-survey case and comparison-matrix entry

## One-sentence thesis

In this two-hospital retrospective experiment, a capped logistic-regression sepsis alert improves on a partial SIRS proxy but loses utility on transfer; subgroup, calibration and withholding failures leave clinical reliance unsupported.

## Case summary

Using PhysioNet 2019, we develop logistic regression only on Hospital A and compare its held-out A utility with transfer to all Hospital B patients. A separate pooled A+B random-split experiment provides context, not an isolated causal test of splitting strategy. Three seeds show an average utility decline from 0.2460 to 0.0756, despite improvement over partial SIRS at both sites. Fitting/preprocessing are capped at 50,000 training hours; evaluation is uncapped. Independently resampled whole-patient transfer-gap intervals exclude zero for each fit. Exploratory follow-up identifies recorded-availability/case-mix differences, unit-2 sensitivity deficits, and higher-risk calibration errors with patient-cluster intervals and bin counts. The first missingness gate never activated. The revised gate activates without a demonstrated unchanged-B utility gain and reduces utility at severe controlled vital dropout. All B-informed follow-up is exploratory. Clinicians retain diagnosis/treatment authority; evidence does not support reliance or a generally beneficial abstention policy.

## Matrix entry

| Domain/task | User/action | Evidence/split | Models/comparator | Shift/failure | Measures/uncertainty | Lifecycle/human role | Supported conclusion |
|---|---|---|---|---|---|---|---|
| Clinical ML: ICU sepsis warning | Clinician prioritizes further evaluation | PhysioNet 2019; A train/calibrate/tune/test; B transfer; separate pooled A+B split | Capped logistic; partial SIRS; trees unimplemented | Hospital transfer; unit-2 deficits; higher-risk calibration; inactive original gate; revised gate harms utility under 75% independent vital suppression | Utility, hourly/early-case sensitivity, PPV, alert burden, calibration/support, coverage; 1,000 patient-cluster bootstrap draws; three-seed SD separately | Human diagnosis/treatment; zero coverage is no model service; no validated fallback | Advantage over partial SIRS plus transfer deficit; clinical reliance unsupported; causal mechanism unresolved |

Subgroup intervals are pointwise/unadjusted, conditional on each fixed fit. Pooled fitting includes B development data. Bootstrap intervals do not include retraining, dropout-mask or new-hospital uncertainty, and do not repair reuse of B after inspection. See `final_project_summary.md` and `results/final_exploratory/findings.md` for the complete record.
