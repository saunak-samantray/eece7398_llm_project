# Statistics: trial1-complete-2026-12-01.json
52 task-trials, conditions A, B, C, 6 circuits. Cluster bootstrap: 10000 resamples of whole circuits, seed 7, percentile 95% interval. With 6 circuits these intervals are rough; Wilson intervals treat tasks as independent and are narrower than the design supports. McNemar is exact, two-sided, on discordant tasks only; with few discordant tasks it cannot detect a difference, and a large p is absence of evidence, not evidence of equivalence.

## Rates
| measure | condition | k | n | rate | wilson_lo | wilson_hi | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|---|
| verified repair | A | 50 | 52 | 0.9615 | 0.8702 | 0.9894 | 0.9149 | 1.0 |
| verified repair | B | 51 | 52 | 0.9808 | 0.8988 | 0.9966 | 0.9333 | 1.0 |
| verified repair | C | 50 | 52 | 0.9615 | 0.8702 | 0.9894 | 0.9286 | 1.0 |
| visible-only pass | A | 50 | 52 | 0.9615 | 0.8702 | 0.9894 | 0.9149 | 1.0 |
| visible-only pass | B | 51 | 52 | 0.9808 | 0.8988 | 0.9966 | 0.9333 | 1.0 |
| visible-only pass | C | 50 | 52 | 0.9615 | 0.8702 | 0.9894 | 0.9286 | 1.0 |
| localization (first diagnosis) | A | 51 | 52 | 0.9808 | 0.8988 | 0.9966 | 0.9333 | 1.0 |
| localization (first diagnosis) | B | 51 | 52 | 0.9808 | 0.8988 | 0.9966 | 0.9333 | 1.0 |
| localization (first diagnosis) | C | 51 | 52 | 0.9808 | 0.8988 | 0.9966 | 0.9333 | 1.0 |

## Paired comparisons (left minus right)
| measure | pair | n_pairs | both | left_only | right_only | neither | diff_pp | boot_lo | boot_hi | mcnemar_p |
|---|---|---|---|---|---|---|---|---|---|---|
| verified repair | A/B | 52 | 50 | 0 | 1 | 1 | -1.9231 | -5.3571 | 0.0 | 1.0 |
| verified repair | A/C | 52 | 48 | 2 | 2 | 0 | 0.0 | -6.383 | 5.0847 | 1.0 |
| verified repair | B/C | 52 | 49 | 2 | 1 | 0 | 1.9231 | -5.0 | 7.0175 | 1.0 |
| visible-only pass | A/B | 52 | 50 | 0 | 1 | 1 | -1.9231 | -5.3571 | 0.0 | 1.0 |
| visible-only pass | A/C | 52 | 48 | 2 | 2 | 0 | 0.0 | -6.383 | 5.0847 | 1.0 |
| visible-only pass | B/C | 52 | 49 | 2 | 1 | 0 | 1.9231 | -5.0 | 7.0175 | 1.0 |
| localization (first diagnosis) | A/B | 52 | 51 | 0 | 0 | 1 | 0.0 | 0.0 | 0.0 | 1.0 |
| localization (first diagnosis) | A/C | 52 | 51 | 0 | 0 | 1 | 0.0 | 0.0 | 0.0 | 1.0 |
| localization (first diagnosis) | B/C | 52 | 51 | 0 | 0 | 1 | 0.0 | 0.0 | 0.0 | 1.0 |

## Cost, paired by task (left minus right)
| metric | pair | n_pairs | median_left | median_right | median_diff | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|
| agent wall time (s) | A/B | 52 | 130.65 | 226.92 | -76.5 | -148.44 | -16.47 |
| agent wall time (s) | A/C | 52 | 130.65 | 194.11 | -46.31 | -97.63 | -16.37 |
| agent wall time (s) | B/C | 52 | 226.92 | 194.11 | 12.265 | 5.99 | 33.91 |
| tokens | A/B | 51 | 36107 | 43155 | -3367 | -25843 | -872.5 |
| tokens | A/C | 50 | 36072.5 | 42197.5 | -3840.5 | -12169 | -1568.0 |
| tokens | B/C | 50 | 42990.0 | 42197.5 | 1490.5 | -991 | 7050.0 |
| recorded USD | A/B | 51 | 0.6817 | 0.8575 | -0.0723 | -0.528 | -0.0093 |
| recorded USD | A/C | 50 | 0.6783 | 0.8423 | -0.1167 | -0.341 | -0.0579 |
| recorded USD | B/C | 50 | 0.8442 | 0.8423 | 0.0284 | -0.095 | 0.1098 |
