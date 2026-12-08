# Statistics: trial2-complete-228.json
76 task-trials, conditions A, B, C, 10 circuits. Cluster bootstrap: 10000 resamples of whole circuits, seed 7, percentile 95% interval. With 10 circuits these intervals are rough; Wilson intervals treat tasks as independent and are narrower than the design supports. McNemar is exact, two-sided, on discordant tasks only; with few discordant tasks it cannot detect a difference, and a large p is absence of evidence, not evidence of equivalence. ARM: SENSITIVITY (--drop-recovered). Interrupted runs are dropped even where a grade was recovered from a verified checkpoint. The primary analysis keeps them.

## Rates
| measure | condition | k | n | rate | wilson_lo | wilson_hi | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|---|
| verified repair | A | 52 | 75 | 0.6933 | 0.5817 | 0.7861 | 0.5522 | 0.8451 |
| verified repair | B | 56 | 66 | 0.8485 | 0.7431 | 0.9156 | 0.75 | 0.9452 |
| verified repair | C | 61 | 76 | 0.8026 | 0.6996 | 0.8766 | 0.6709 | 0.9286 |
| visible-only pass | A | 52 | 75 | 0.6933 | 0.5817 | 0.7861 | 0.5522 | 0.8451 |
| visible-only pass | B | 58 | 66 | 0.8788 | 0.7786 | 0.9373 | 0.7869 | 0.9623 |
| visible-only pass | C | 62 | 76 | 0.8158 | 0.7142 | 0.887 | 0.6818 | 0.9412 |

## Paired comparisons (left minus right)
| measure | pair | n_pairs | both | left_only | right_only | neither | diff_pp | boot_lo | boot_hi | mcnemar_p |
|---|---|---|---|---|---|---|---|---|---|---|
| verified repair | A/B | 65 | 50 | 1 | 6 | 8 | -7.6923 | -15.9091 | 0.0 | 0.125 |
| verified repair | A/C | 75 | 50 | 2 | 11 | 12 | -12.0 | -23.6111 | -2.2727 | 0.0225 |
| verified repair | B/C | 66 | 54 | 2 | 3 | 7 | -1.5152 | -10.3448 | 8.1967 | 1.0 |
| visible-only pass | A/B | 65 | 50 | 1 | 8 | 6 | -10.7692 | -20.8333 | -1.5385 | 0.0391 |
| visible-only pass | A/C | 75 | 50 | 2 | 12 | 11 | -13.3333 | -25.0 | -2.7027 | 0.0129 |
| visible-only pass | B/C | 66 | 56 | 2 | 2 | 6 | 0.0 | -6.25 | 8.9552 | 1.0 |

## Cost, paired by task (left minus right)
| metric | pair | n_pairs | median_left | median_right | median_diff | boot_lo | boot_hi |
|---|---|---|---|---|---|---|---|
| agent wall time (s) | A/B | 65 | 127.04 | 306.65 | -80.52 | -228.55 | -2.93 |
| agent wall time (s) | A/C | 75 | 146.27 | 436.71 | -43.84 | -305.06 | 0.85 |
| agent wall time (s) | B/C | 66 | 309.54 | 355.595 | 2.385 | -24.39 | 8.69 |
| tokens | A/B | 54 | 24380.0 | 24662.5 | 1023.5 | -509 | 2599.5 |
| tokens | A/C | 61 | 24856 | 23132 | 1721 | 804 | 2558 |
| tokens | B/C | 54 | 24662.5 | 22737.0 | 1148.0 | 164 | 5354 |
| recorded USD | A/B | 54 | 0.386 | 0.4002 | 0.0057 | -0.0165 | 0.0273 |
| recorded USD | A/C | 61 | 0.4037 | 0.3949 | 0.0134 | -0.0107 | 0.0255 |
| recorded USD | B/C | 54 | 0.4002 | 0.3799 | 0.0221 | 0.0082 | 0.086 |
