# Statistics: trial2-sofar.json
37 task-trials, conditions A, B, C, 5 circuits. Cluster bootstrap: 10000 resamples of whole circuits, seed 7, percentile 95% interval. With 5 circuits these intervals are rough; Wilson intervals treat tasks as independent and are narrower than the design supports. McNemar is exact, two-sided, on discordant tasks only; with few discordant tasks it cannot detect a difference, and a large p is absence of evidence, not evidence of equivalence. ARM: SENSITIVITY (--drop-recovered). Interrupted runs are dropped even where a grade was recovered from a verified checkpoint. The primary analysis keeps them.

## Rates
| measure | condition | k | n | rate | wilson_lo | wilson_hi | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|---|
| verified repair | A | 28 | 37 | 0.7568 | 0.5988 | 0.8664 | 0.5135 | 1.0 |
| verified repair | B | 30 | 34 | 0.8824 | 0.7338 | 0.9533 | 0.7308 | 1.0 |
| verified repair | C | 33 | 37 | 0.8919 | 0.7529 | 0.9571 | 0.7838 | 1.0 |
| visible-only pass | A | 28 | 37 | 0.7568 | 0.5988 | 0.8664 | 0.5135 | 1.0 |
| visible-only pass | B | 30 | 34 | 0.8824 | 0.7338 | 0.9533 | 0.7308 | 1.0 |
| visible-only pass | C | 33 | 37 | 0.8919 | 0.7529 | 0.9571 | 0.7838 | 1.0 |
| localization (first diagnosis) | A | 31 | 37 | 0.8378 | 0.6886 | 0.9235 | 0.6552 | 1.0 |
| localization (first diagnosis) | B | 29 | 34 | 0.8529 | 0.6987 | 0.9355 | 0.6538 | 1.0 |
| localization (first diagnosis) | C | 32 | 37 | 0.8649 | 0.7202 | 0.9409 | 0.6757 | 1.0 |

## Paired comparisons (left minus right)
| measure | pair | n_pairs | both | left_only | right_only | neither | diff_pp | boot_lo | boot_hi | mcnemar_p |
|---|---|---|---|---|---|---|---|---|---|---|
| verified repair | A/B | 34 | 27 | 0 | 3 | 4 | -8.8235 | -21.7391 | 0.0 | 0.25 |
| verified repair | A/C | 37 | 28 | 0 | 5 | 4 | -13.5135 | -27.5862 | 0.0 | 0.0625 |
| verified repair | B/C | 34 | 30 | 0 | 1 | 3 | -2.9412 | -8.1081 | 0.0 | 1.0 |
| visible-only pass | A/B | 34 | 27 | 0 | 3 | 4 | -8.8235 | -21.7391 | 0.0 | 0.25 |
| visible-only pass | A/C | 37 | 28 | 0 | 5 | 4 | -13.5135 | -27.5862 | 0.0 | 0.0625 |
| visible-only pass | B/C | 34 | 30 | 0 | 1 | 3 | -2.9412 | -8.1081 | 0.0 | 1.0 |
| localization (first diagnosis) | A/B | 34 | 29 | 0 | 0 | 5 | 0.0 | 0.0 | 0.0 | 1.0 |
| localization (first diagnosis) | A/C | 37 | 31 | 0 | 1 | 5 | -2.7027 | -8.1081 | 0.0 | 1.0 |
| localization (first diagnosis) | B/C | 34 | 29 | 0 | 0 | 5 | 0.0 | 0.0 | 0.0 | 1.0 |

## Cost, paired by task (left minus right)
| metric | pair | n_pairs | median_left | median_right | median_diff | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|
| agent wall time (s) | A/B | 34 | 111.765 | 384.69 | -178.865 | -327.32 | -5.495 |
| agent wall time (s) | A/C | 37 | 113.39 | 457.51 | -262.16 | -440.94 | -0.15 |
| agent wall time (s) | B/C | 34 | 384.69 | 454.96 | -10.885 | -89.82 | 7.62 |
| tokens | A/B | 28 | 16510.0 | 17740.5 | 596.5 | -3387 | 2412.0 |
| tokens | A/C | 32 | 19147.0 | 14541.0 | 2392.0 | 843 | 2991 |
| tokens | B/C | 28 | 17740.5 | 13901.0 | 1117.5 | 26.0 | 3148 |
| recorded USD | A/B | 28 | 0.266 | 0.3064 | 0.0079 | -0.074 | 0.0303 |
| recorded USD | A/C | 32 | 0.3073 | 0.2452 | 0.022 | 0.0031 | 0.0367 |
| recorded USD | B/C | 28 | 0.3064 | 0.2339 | 0.0221 | -0.0003 | 0.0394 |
