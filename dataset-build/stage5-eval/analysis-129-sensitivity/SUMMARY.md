# Statistics: trial2-complete-129.json
43 task-trials, conditions A, B, C, 5 circuits. Cluster bootstrap: 10000 resamples of whole circuits, seed 7, percentile 95% interval. With 5 circuits these intervals are rough; Wilson intervals treat tasks as independent and are narrower than the design supports. McNemar is exact, two-sided, on discordant tasks only; with few discordant tasks it cannot detect a difference, and a large p is absence of evidence, not evidence of equivalence. ARM: SENSITIVITY (--drop-recovered). Interrupted runs are dropped even where a grade was recovered from a verified checkpoint. The primary analysis keeps them.

## Rates
| measure | condition | k | n | rate | wilson_lo | wilson_hi | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|---|
| verified repair | A | 31 | 43 | 0.7209 | 0.5731 | 0.8325 | 0.5102 | 1.0 |
| verified repair | B | 33 | 40 | 0.825 | 0.6805 | 0.9125 | 0.6579 | 1.0 |
| verified repair | C | 37 | 43 | 0.8605 | 0.7274 | 0.9344 | 0.7551 | 1.0 |
| visible-only pass | A | 31 | 43 | 0.7209 | 0.5731 | 0.8325 | 0.5102 | 1.0 |
| visible-only pass | B | 33 | 40 | 0.825 | 0.6805 | 0.9125 | 0.6579 | 1.0 |
| visible-only pass | C | 37 | 43 | 0.8605 | 0.7274 | 0.9344 | 0.7551 | 1.0 |
| localization (first diagnosis) | A | 34 | 43 | 0.7907 | 0.6479 | 0.8858 | 0.6098 | 1.0 |
| localization (first diagnosis) | B | 32 | 40 | 0.8 | 0.6524 | 0.895 | 0.6053 | 1.0 |
| localization (first diagnosis) | C | 35 | 43 | 0.814 | 0.6738 | 0.9026 | 0.6182 | 1.0 |

## Paired comparisons (left minus right)
| measure | pair | n_pairs | both | left_only | right_only | neither | diff_pp | boot_lo | boot_hi | mcnemar_p |
|---|---|---|---|---|---|---|---|---|---|---|
| verified repair | A/B | 40 | 30 | 0 | 3 | 7 | -7.5 | -21.4286 | 0.0 | 0.25 |
| verified repair | A/C | 43 | 31 | 0 | 6 | 6 | -13.9535 | -25.7143 | 0.0 | 0.0312 |
| verified repair | B/C | 40 | 33 | 0 | 2 | 5 | -5.0 | -10.9091 | 0.0 | 0.5 |
| visible-only pass | A/B | 40 | 30 | 0 | 3 | 7 | -7.5 | -21.4286 | 0.0 | 0.25 |
| visible-only pass | A/C | 43 | 31 | 0 | 6 | 6 | -13.9535 | -25.7143 | 0.0 | 0.0312 |
| visible-only pass | B/C | 40 | 33 | 0 | 2 | 5 | -5.0 | -10.9091 | 0.0 | 0.5 |
| localization (first diagnosis) | A/B | 40 | 32 | 0 | 0 | 8 | 0.0 | 0.0 | 0.0 | 1.0 |
| localization (first diagnosis) | A/C | 43 | 34 | 0 | 1 | 8 | -2.3256 | -7.8431 | 0.0 | 1.0 |
| localization (first diagnosis) | B/C | 40 | 32 | 0 | 0 | 8 | 0.0 | 0.0 | 0.0 | 1.0 |

## Cost, paired by task (left minus right)
| metric | pair | n_pairs | median_left | median_right | median_diff | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|
| agent wall time (s) | A/B | 40 | 134.875 | 400.455 | -186.505 | -327.32 | -11.705 |
| agent wall time (s) | A/C | 43 | 140.76 | 457.9 | -262.16 | -440.94 | -3.34 |
| agent wall time (s) | B/C | 40 | 400.455 | 463.805 | -0.1 | -89.82 | 4.75 |
| tokens | A/B | 31 | 22806 | 25641 | 993 | -1986.5 | 4185.5 |
| tokens | A/C | 36 | 22853.5 | 21342.0 | 2013.5 | 843 | 2740 |
| tokens | B/C | 31 | 25641 | 14456 | 1010 | -376.5 | 2207.5 |
| recorded USD | A/B | 31 | 0.3647 | 0.4489 | 0.0128 | -0.0453 | 0.0565 |
| recorded USD | A/C | 36 | 0.3698 | 0.3633 | 0.0217 | 0.0031 | 0.0266 |
| recorded USD | B/C | 31 | 0.4489 | 0.2441 | 0.0197 | -0.0077 | 0.0329 |
