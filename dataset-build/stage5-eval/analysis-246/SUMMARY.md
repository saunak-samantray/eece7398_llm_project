# Statistics: trial2-complete-246.json
82 task-trials, conditions A, B, C, 10 circuits. Cluster bootstrap: 10000 resamples of whole circuits, seed 7, percentile 95% interval. With 10 circuits these intervals are rough; Wilson intervals treat tasks as independent and are narrower than the design supports. McNemar is exact, two-sided, on discordant tasks only; with few discordant tasks it cannot detect a difference, and a large p is absence of evidence, not evidence of equivalence. ARM: PRIMARY. Interrupted runs whose grade was recovered from a verified checkpoint are kept, the choice made on 7 December 2026. Re-run with --drop-recovered for the sensitivity arm.

## Rates
| measure | condition | k | n | rate | wilson_lo | wilson_hi | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|---|
| verified repair | A | 55 | 81 | 0.679 | 0.5712 | 0.7706 | 0.5474 | 0.8353 |
| verified repair | B | 60 | 78 | 0.7692 | 0.6644 | 0.8487 | 0.6404 | 0.9153 |
| verified repair | C | 65 | 82 | 0.7927 | 0.6928 | 0.8663 | 0.6707 | 0.9184 |
| visible-only pass | A | 55 | 81 | 0.679 | 0.5712 | 0.7706 | 0.5474 | 0.8353 |
| visible-only pass | B | 62 | 78 | 0.7949 | 0.6925 | 0.8696 | 0.6628 | 0.9429 |
| visible-only pass | C | 66 | 82 | 0.8049 | 0.7063 | 0.8762 | 0.68 | 0.9315 |

## Paired comparisons (left minus right)
| measure | pair | n_pairs | both | left_only | right_only | neither | diff_pp | boot_lo | boot_hi | mcnemar_p |
|---|---|---|---|---|---|---|---|---|---|---|
| verified repair | A/B | 77 | 54 | 1 | 6 | 16 | -6.4935 | -13.3333 | 0.0 | 0.125 |
| verified repair | A/C | 81 | 53 | 2 | 12 | 14 | -12.3457 | -23.0769 | -2.5316 | 0.0129 |
| verified repair | B/C | 78 | 58 | 2 | 5 | 13 | -3.8462 | -11.828 | 6.0606 | 0.4531 |
| visible-only pass | A/B | 77 | 54 | 1 | 8 | 14 | -9.0909 | -18.0328 | -1.2987 | 0.0391 |
| visible-only pass | A/C | 81 | 53 | 2 | 13 | 13 | -13.5802 | -24.359 | -3.2609 | 0.0074 |
| visible-only pass | B/C | 78 | 60 | 2 | 4 | 12 | -2.5641 | -8.8235 | 6.6667 | 0.6875 |

## Cost, paired by task (left minus right)
| metric | pair | n_pairs | median_left | median_right | median_diff | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|
| agent wall time (s) | A/B | 77 | 151.94 | 306.65 | -76.28 | -228.55 | -2.97 |
| agent wall time (s) | A/C | 81 | 177.82 | 438.22 | -67.36 | -304.52 | -2.98 |
| agent wall time (s) | B/C | 78 | 309.54 | 431.35 | -0.035 | -24.42 | 4.75 |
| tokens | A/B | 63 | 25963 | 28220 | 1783 | 103.0 | 2935 |
| tokens | A/C | 65 | 25963 | 25194 | 1721 | 804 | 2214 |
| tokens | B/C | 61 | 26193 | 24745 | 974 | 105 | 2455 |
| recorded USD | A/B | 63 | 0.4105 | 0.5107 | 0.0151 | -0.0078 | 0.0373 |
| recorded USD | A/C | 65 | 0.4105 | 0.406 | 0.0134 | -0.0107 | 0.0248 |
| recorded USD | B/C | 61 | 0.4519 | 0.3983 | 0.0177 | 0.0032 | 0.0346 |
