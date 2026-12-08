# Statistics: trial2-complete-246.json
82 task-trials, conditions A, B, C, 10 circuits. Cluster bootstrap: 10000 resamples of whole circuits, seed 7, percentile 95% interval. With 10 circuits these intervals are rough; Wilson intervals treat tasks as independent and are narrower than the design supports. McNemar is exact, two-sided, on discordant tasks only; with few discordant tasks it cannot detect a difference, and a large p is absence of evidence, not evidence of equivalence. ARM: SENSITIVITY (--drop-recovered). Interrupted runs are dropped even where a grade was recovered from a verified checkpoint. The primary analysis keeps them.

## Rates
| measure | condition | k | n | rate | wilson_lo | wilson_hi | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|---|
| verified repair | A | 55 | 81 | 0.679 | 0.5712 | 0.7706 | 0.5474 | 0.8353 |
| verified repair | B | 59 | 72 | 0.8194 | 0.7152 | 0.8913 | 0.7077 | 0.9444 |
| verified repair | C | 65 | 82 | 0.7927 | 0.6928 | 0.8663 | 0.6707 | 0.9184 |
| visible-only pass | A | 55 | 81 | 0.679 | 0.5712 | 0.7706 | 0.5474 | 0.8353 |
| visible-only pass | B | 61 | 72 | 0.8472 | 0.7468 | 0.9125 | 0.7312 | 0.962 |
| visible-only pass | C | 66 | 82 | 0.8049 | 0.7063 | 0.8762 | 0.68 | 0.9315 |

## Paired comparisons (left minus right)
| measure | pair | n_pairs | both | left_only | right_only | neither | diff_pp | boot_lo | boot_hi | mcnemar_p |
|---|---|---|---|---|---|---|---|---|---|---|
| verified repair | A/B | 71 | 53 | 1 | 6 | 11 | -7.0423 | -14.9254 | 0.0 | 0.125 |
| verified repair | A/C | 81 | 53 | 2 | 12 | 14 | -12.3457 | -23.0769 | -2.5316 | 0.0129 |
| verified repair | B/C | 72 | 57 | 2 | 4 | 9 | -2.7778 | -11.1111 | 7.4074 | 0.6875 |
| visible-only pass | A/B | 71 | 53 | 1 | 8 | 9 | -9.8592 | -19.7674 | -1.4493 | 0.0391 |
| visible-only pass | A/C | 81 | 53 | 2 | 13 | 13 | -13.5802 | -24.359 | -3.2609 | 0.0074 |
| visible-only pass | B/C | 72 | 59 | 2 | 3 | 8 | -1.3889 | -7.9545 | 8.4746 | 1.0 |

## Cost, paired by task (left minus right)
| metric | pair | n_pairs | median_left | median_right | median_diff | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|
| agent wall time (s) | A/B | 71 | 140.76 | 312.43 | -87.56 | -228.55 | -3.45 |
| agent wall time (s) | A/C | 81 | 177.82 | 438.22 | -67.36 | -304.52 | -2.98 |
| agent wall time (s) | B/C | 72 | 318.76 | 397.655 | 1.155 | -24.25 | 7.95 |
| tokens | A/B | 57 | 24856 | 25641 | 1054 | -509 | 2787 |
| tokens | A/C | 65 | 25963 | 25194 | 1721 | 804 | 2214 |
| tokens | B/C | 57 | 25641 | 22914 | 1071 | 156.0 | 5065.0 |
| recorded USD | A/B | 57 | 0.4037 | 0.4489 | 0.0081 | -0.0165 | 0.0303 |
| recorded USD | A/C | 65 | 0.4105 | 0.406 | 0.0134 | -0.0107 | 0.0248 |
| recorded USD | B/C | 57 | 0.4489 | 0.3836 | 0.0197 | 0.0034 | 0.086 |
