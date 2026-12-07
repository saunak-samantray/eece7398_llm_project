# Statistics: trial2-sofar.json
37 task-trials, conditions A, B, C, 5 circuits. Cluster bootstrap: 10000 resamples of whole circuits, seed 7, percentile 95% interval. With 5 circuits these intervals are rough; Wilson intervals treat tasks as independent and are narrower than the design supports. McNemar is exact, two-sided, on discordant tasks only; with few discordant tasks it cannot detect a difference, and a large p is absence of evidence, not evidence of equivalence. ARM: PRIMARY. Interrupted runs whose grade was recovered from a verified checkpoint are kept, the choice made on 7 December 2026. Re-run with --drop-recovered for the sensitivity arm.

## Rates
| measure | condition | k | n | rate | wilson_lo | wilson_hi | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|---|
| verified repair | A | 28 | 37 | 0.7568 | 0.5988 | 0.8664 | 0.5135 | 1.0 |
| verified repair | B | 31 | 37 | 0.8378 | 0.6886 | 0.9235 | 0.6757 | 1.0 |
| verified repair | C | 33 | 37 | 0.8919 | 0.7529 | 0.9571 | 0.7838 | 1.0 |
| visible-only pass | A | 28 | 37 | 0.7568 | 0.5988 | 0.8664 | 0.5135 | 1.0 |
| visible-only pass | B | 31 | 37 | 0.8378 | 0.6886 | 0.9235 | 0.6757 | 1.0 |
| visible-only pass | C | 33 | 37 | 0.8919 | 0.7529 | 0.9571 | 0.7838 | 1.0 |
| localization (first diagnosis) | A | 31 | 37 | 0.8378 | 0.6886 | 0.9235 | 0.6552 | 1.0 |
| localization (first diagnosis) | B | 31 | 37 | 0.8378 | 0.6886 | 0.9235 | 0.6552 | 1.0 |
| localization (first diagnosis) | C | 32 | 37 | 0.8649 | 0.7202 | 0.9409 | 0.6757 | 1.0 |

## Paired comparisons (left minus right)
| measure | pair | n_pairs | both | left_only | right_only | neither | diff_pp | boot_lo | boot_hi | mcnemar_p |
|---|---|---|---|---|---|---|---|---|---|---|
| verified repair | A/B | 37 | 28 | 0 | 3 | 6 | -8.1081 | -17.2414 | 0.0 | 0.25 |
| verified repair | A/C | 37 | 28 | 0 | 5 | 4 | -13.5135 | -27.5862 | 0.0 | 0.0625 |
| verified repair | B/C | 37 | 31 | 0 | 2 | 4 | -5.4054 | -10.8108 | 0.0 | 0.5 |
| visible-only pass | A/B | 37 | 28 | 0 | 3 | 6 | -8.1081 | -17.2414 | 0.0 | 0.25 |
| visible-only pass | A/C | 37 | 28 | 0 | 5 | 4 | -13.5135 | -27.5862 | 0.0 | 0.0625 |
| visible-only pass | B/C | 37 | 31 | 0 | 2 | 4 | -5.4054 | -10.8108 | 0.0 | 0.5 |
| localization (first diagnosis) | A/B | 37 | 30 | 1 | 1 | 5 | 0.0 | 0.0 | 0.0 | 1.0 |
| localization (first diagnosis) | A/C | 37 | 31 | 0 | 1 | 5 | -2.7027 | -8.1081 | 0.0 | 1.0 |
| localization (first diagnosis) | B/C | 37 | 31 | 0 | 1 | 5 | -2.7027 | -8.1081 | 0.0 | 1.0 |

## Cost, paired by task (left minus right)
| metric | pair | n_pairs | median_left | median_right | median_diff | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|
| agent wall time (s) | A/B | 37 | 113.39 | 383.55 | -172.34 | -327.32 | -0.03 |
| agent wall time (s) | A/C | 37 | 113.39 | 457.51 | -262.16 | -440.94 | -0.15 |
| agent wall time (s) | B/C | 37 | 383.55 | 457.51 | -21.63 | -89.82 | 4.75 |
| tokens | A/B | 31 | 16686 | 19630 | 993 | -586 | 2412 |
| tokens | A/C | 32 | 19147.0 | 14541.0 | 2392.0 | 843 | 2991 |
| tokens | B/C | 31 | 19630 | 14456 | 955 | -1447 | 1225 |
| recorded USD | A/B | 31 | 0.2707 | 0.3421 | 0.0128 | -0.0165 | 0.0303 |
| recorded USD | A/C | 32 | 0.3073 | 0.2452 | 0.022 | 0.0031 | 0.0367 |
| recorded USD | B/C | 31 | 0.3421 | 0.2441 | 0.0177 | -0.0246 | 0.0244 |
