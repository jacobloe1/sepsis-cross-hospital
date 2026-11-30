# Final project synthesis

## Claim supported by completed evidence

In this two-hospital retrospective PhysioNet 2019 experiment, logistic regression improves normalized early-warning utility over a partial SIRS proxy, but loses substantial utility on transfer. Within-hospital and pooled random results are insufficient evidence of reliable cross-hospital clinician-review alerts. Current subgroup, calibration and abstention evidence does not support clinical reliance.

This is a bounded diagnostic result, not a failed project: documenting where reliance is unsupported answers the proposal's conditional thesis. It is not evidence of clinical outcome benefit or a causal estimate of evaluation design.

## What is now complete

- Original pipeline and logistic fallback, frozen A-only and separate pooled fits, 3 seeds, 50,000-hour cap, official utility verification.
- Whole-patient conditional uncertainty for each A-to-B utility gap, subgroup sensitivity and subgroup-minus-overall gaps, and calibration bins with hours/distinct-patient counts.
- Full-hospital case-mix/recorded-availability audit and seed-42 A-test descriptors. All 40,336 raw patient hashes match the original cohort manifest.
- A controlled nested vital-observation-dropout stress experiment on all 23,051 seed-42 A-test/B patients. Fits/thresholds unchanged; SIRS sees the same corrupted inputs. No model retraining is required to reproduce these analyses.
- Four scientific figures, machine-readable JSON, a detailed findings document, and a NeurIPS experimental synthesis (three content pages plus references). The historical milestone report remains unchanged.
- 21 software tests, including vectorized inference equivalence, causal gate equivalence, bootstrap edge cases and baseline integration checks.

## Findings

Mean utility is 0.2460 on A versus 0.0756 on B. Independently bootstrapped B-minus-A 95% intervals exclude zero for all three fits. This complements paired evidence that B utility improves over partial SIRS. Neither type of conditional interval includes refitting uncertainty.

B unit-2 hourly-sensitivity gaps are -7.96, -13.71 and -16.19 percentage points; pointwise patient-bootstrap intervals exclude zero in every fit. For seeds 42 and 2026 the full intervals fall below -10 points. These are dataset-unit indicators, not verified equivalent clinical units or causal group effects.

Case mix and recorded availability differ: ever-positive prevalence is 8.80% on A versus 5.71% on B; DBP availability is 51.9% versus 86.1%. Associations do not attribute the transfer gap to a particular mechanism.

For seed42 B, predicted risk in the .30-.40 bin is .340 versus .100 observed, supported by 521 hours from 45 patients, with a patient-bootstrap observed interval [.054,.176]. Overall ECE alone conceals sparse-bin problems.

Under 75% independent vital suppression, the recent-vitals gate lowers utility relative to raw logistic at both hospitals; paired conditional intervals exclude zero. At full suppression it emits no model alerts. Raw utility is non-monotonic while hourly sensitivity declines, demonstrating why utility, sensitivity, burden and coverage must be interpreted together. This does not show that removing clinically useful information improves a clinically validated system.

Pooled utility is 0.2094 on average. Its B development exposure and patient composition differ from transfer, so this comparison does not isolate evaluation design as the cause.

## Evidence location and status

`results/final_exploratory/findings.md` contains complete tables; JSON files retain all intervals and counts. `docs/final_analysis_protocol.md` records analysis choices. All new diagnoses and stress tests are exploratory because B was inspected previously. Seeds are not independent hospital replicates; bootstrap intervals do not repair reused-test-set inference.

## Completion status and remaining decisions

The analysis and report draft are ready for team review. Team members still need to confirm final wording, check any course-specific final-report requirements not supplied in this conversation, arrange instructor access to the private repository, and submit. No new clinical input, fresh hospital validation, trees, larger-cap fit, or actual alert-workflow validation is claimed. Those are future extensions, not dependencies for the bounded diagnostic conclusion.

Confirmed past contributions remain in `docs/contributions.md`. New exploratory coding, analysis execution and writing were AI-assisted in Jacob's session; do not attribute independent completion to Trisha or Basmala without their confirmation.
