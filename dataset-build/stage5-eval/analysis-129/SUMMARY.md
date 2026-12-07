# Statistics: trial2-complete-129.json
43 task-trials, conditions A, B, C, 5 circuits. Cluster bootstrap: 10000 resamples of whole circuits, seed 7, percentile 95% interval. With 5 circuits these intervals are rough; Wilson intervals treat tasks as independent and are narrower than the design supports. McNemar is exact, two-sided, on discordant tasks only; with few discordant tasks it cannot detect a difference, and a large p is absence of evidence, not evidence of equivalence. ARM: PRIMARY. Interrupted runs whose grade was recovered from a verified checkpoint are kept, the choice made on 7 December 2026. Re-run with --drop-recovered for the sensitivity arm.

## Rates
| measure | condition | k | n | rate | wilson_lo | wilson_hi | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|---|
| verified repair | A | 31 | 43 | 0.7209 | 0.5731 | 0.8325 | 0.5102 | 1.0 |
| verified repair | B | 34 | 43 | 0.7907 | 0.6479 | 0.8858 | 0.6327 | 1.0 |
| verified repair | C | 37 | 43 | 0.8605 | 0.7274 | 0.9344 | 0.7551 | 1.0 |
| visible-only pass | A | 31 | 43 | 0.7209 | 0.5731 | 0.8325 | 0.5102 | 1.0 |
| visible-only pass | B | 34 | 43 | 0.7907 | 0.6479 | 0.8858 | 0.6327 | 1.0 |
| visible-only pass | C | 37 | 43 | 0.8605 | 0.7274 | 0.9344 | 0.7551 | 1.0 |
| localization (first diagnosis) | A | 34 | 43 | 0.7907 | 0.6479 | 0.8858 | 0.6098 | 1.0 |
| localization (first diagnosis) | B | 34 | 43 | 0.7907 | 0.6479 | 0.8858 | 0.6098 | 1.0 |
| localization (first diagnosis) | C | 35 | 43 | 0.814 | 0.6738 | 0.9026 | 0.6182 | 1.0 |

## Paired comparisons (left minus right)
| measure | pair | n_pairs | both | left_only | right_only | neither | diff_pp | boot_lo | boot_hi | mcnemar_p |
|---|---|---|---|---|---|---|---|---|---|---|
| verified repair | A/B | 43 | 31 | 0 | 3 | 9 | -6.9767 | -16.2162 | 0.0 | 0.25 |
| verified repair | A/C | 43 | 31 | 0 | 6 | 6 | -13.9535 | -25.7143 | 0.0 | 0.0312 |
| verified repair | B/C | 43 | 34 | 0 | 3 | 6 | -6.9767 | -12.2449 | 0.0 | 0.25 |
| visible-only pass | A/B | 43 | 31 | 0 | 3 | 9 | -6.9767 | -16.2162 | 0.0 | 0.25 |
| visible-only pass | A/C | 43 | 31 | 0 | 6 | 6 | -13.9535 | -25.7143 | 0.0 | 0.0312 |
| visible-only pass | B/C | 43 | 34 | 0 | 3 | 6 | -6.9767 | -12.2449 | 0.0 | 0.25 |
| localization (first diagnosis) | A/B | 43 | 33 | 1 | 1 | 8 | 0.0 | 0.0 | 0.0 | 1.0 |
| localization (first diagnosis) | A/C | 43 | 34 | 0 | 1 | 8 | -2.3256 | -7.8431 | 0.0 | 1.0 |
| localization (first diagnosis) | B/C | 43 | 34 | 0 | 1 | 8 | -2.3256 | -7.8431 | 0.0 | 1.0 |

## Cost, paired by task (left minus right)
| metric | pair | n_pairs | median_left | median_right | median_diff | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|
| agent wall time (s) | A/B | 43 | 140.76 | 385.83 | -185.39 | -327.32 | -10.96 |
| agent wall time (s) | A/C | 43 | 140.76 | 457.9 | -262.16 | -440.94 | -3.34 |
| agent wall time (s) | B/C | 43 | 385.83 | 457.9 | -15.48 | -89.82 | 3.69 |
| tokens | A/B | 34 | 22853.5 | 25917.0 | 1265.0 | -586 | 4500 |
| tokens | A/C | 36 | 22853.5 | 21342.0 | 2013.5 | 843 | 2740 |
| tokens | B/C | 34 | 25917.0 | 18613.5 | 555.5 | -2390.0 | 1225.0 |
| recorded USD | A/B | 34 | 0.3698 | 0.4504 | 0.014 | -0.0165 | 0.0694 |
| recorded USD | A/C | 36 | 0.3698 | 0.3633 | 0.0217 | 0.0031 | 0.0266 |
| recorded USD | B/C | 34 | 0.4504 | 0.315 | 0.0105 | -0.0379 | 0.0244 |
