# Statistics: trial2-complete-228.json
76 task-trials, conditions A, B, C, 10 circuits. Cluster bootstrap: 10000 resamples of whole circuits, seed 7, percentile 95% interval. With 10 circuits these intervals are rough; Wilson intervals treat tasks as independent and are narrower than the design supports. McNemar is exact, two-sided, on discordant tasks only; with few discordant tasks it cannot detect a difference, and a large p is absence of evidence, not evidence of equivalence. ARM: PRIMARY. Interrupted runs whose grade was recovered from a verified checkpoint are kept, the choice made on 7 December 2026. Re-run with --drop-recovered for the sensitivity arm.

## Rates
| measure | condition | k | n | rate | wilson_lo | wilson_hi | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|---|
| verified repair | A | 52 | 75 | 0.6933 | 0.5817 | 0.7861 | 0.5522 | 0.8451 |
| verified repair | B | 57 | 72 | 0.7917 | 0.6843 | 0.8695 | 0.6579 | 0.9219 |
| verified repair | C | 61 | 76 | 0.8026 | 0.6996 | 0.8766 | 0.6709 | 0.9286 |
| visible-only pass | A | 52 | 75 | 0.6933 | 0.5817 | 0.7861 | 0.5522 | 0.8451 |
| visible-only pass | B | 59 | 72 | 0.8194 | 0.7152 | 0.8913 | 0.6825 | 0.9444 |
| visible-only pass | C | 62 | 76 | 0.8158 | 0.7142 | 0.887 | 0.6818 | 0.9412 |

## Paired comparisons (left minus right)
| measure | pair | n_pairs | both | left_only | right_only | neither | diff_pp | boot_lo | boot_hi | mcnemar_p |
|---|---|---|---|---|---|---|---|---|---|---|
| verified repair | A/B | 71 | 51 | 1 | 6 | 13 | -7.0423 | -14.0845 | 0.0 | 0.125 |
| verified repair | A/C | 75 | 50 | 2 | 11 | 12 | -12.0 | -23.6111 | -2.2727 | 0.0225 |
| verified repair | B/C | 72 | 55 | 2 | 4 | 11 | -2.7778 | -11.2903 | 6.6667 | 0.6875 |
| visible-only pass | A/B | 71 | 51 | 1 | 8 | 11 | -9.8592 | -18.9189 | -1.3699 | 0.0391 |
| visible-only pass | A/C | 75 | 50 | 2 | 12 | 11 | -13.3333 | -25.0 | -2.7027 | 0.0129 |
| visible-only pass | B/C | 72 | 57 | 2 | 3 | 10 | -1.3889 | -7.6923 | 7.3529 | 1.0 |

## Cost, paired by task (left minus right)
| metric | pair | n_pairs | median_left | median_right | median_diff | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|
| agent wall time (s) | A/B | 71 | 131.4 | 303.43 | -70.31 | -228.55 | -0.83 |
| agent wall time (s) | A/C | 75 | 146.27 | 436.71 | -43.84 | -305.06 | 0.85 |
| agent wall time (s) | B/C | 72 | 305.04 | 397.655 | -0.065 | -27.9 | 7.62 |
| tokens | A/B | 60 | 25025.0 | 25917.0 | 1660.0 | 103 | 2787 |
| tokens | A/C | 61 | 24856 | 23132 | 1721 | 804 | 2558 |
| tokens | B/C | 58 | 25275.0 | 23023.0 | 992.0 | 134.5 | 2893.0 |
| recorded USD | A/B | 60 | 0.4065 | 0.4504 | 0.014 | -0.0078 | 0.0288 |
| recorded USD | A/C | 61 | 0.4037 | 0.3949 | 0.0134 | -0.0107 | 0.0255 |
| recorded USD | B/C | 58 | 0.4277 | 0.3893 | 0.0184 | 0.0034 | 0.0412 |
