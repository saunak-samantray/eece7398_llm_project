# Trial 1 independent results analysis

Trial 1 produced **151 verified repairs in 156 condition runs (96.79%)**. The same 52 held-out fault instances appeared in each condition. B passed one more task than A and one more than C. A and C each passed 50, but failed on different tasks. Only four tasks distinguish any of the conditions.

## What was scored

A had no agent-facing simulator. B was assigned raw nominal feedback and C was assigned structured feedback with targets, deviations and pass/fail indicators. The subsequent validity audit reproduced a nominal-key mismatch on one circuit that could suppress the measurements in both interfaces. [Feedback replay](../experimental-validity-audit/circuit_feedback.csv) Each task had one recorded trial per condition. Six circuits contributed between 5 and 11 tasks each. Rates weight each task equally within a condition.

The script joins snapshots by circuit, instance, agent, trial and condition. It rejects missing keys, duplicate keys and incomplete A/B/C triples. For every row in each snapshot, it uses the saved legality flag and the nine visible lists of failed metrics. It checks the eight H1 corner lists and reapplies strict limits to the saved measurements for each applicable H2–H5 check. A verified repair requires legality, visible success and every applicable hidden check. All 468 reconstructed verdicts agree with the saved flags. Counts also reconcile with the archived aggregates by family, fault category, generation method and difficulty. These are three snapshots of 156 slots.

## How the score changed

| Group | Original / 52 | Regraded / 52 | Replaced | Net rerun gain | Final / 52 | Final rate |
| --- | --- | --- | --- | --- | --- | --- |
| A | 19 | 29 | 21 | 21 | 50 | 96.15% |
| B | 19 | 29 | 26 | 22 | 51 | 98.08% |
| C | 20 | 22 | 32 | 28 | 50 | 96.15% |

![Verified counts by condition before correction, after regrading, and after reruns](figures/scores.png)

**Threshold correction.** All 33 slots on `lb_opamp_47_9` were marked as regraded. In 22 of them the hidden H3 supply-current check was the only failing check. Each recorded current was 9.20212 mA, above the old 5 mA limit and below the corrected 18.4 mA limit. Visible results, the measured current and the agent-side fields were identical across the regrade. All 22 verdicts moved from fail to pass (10 A, 10 B, 2 C). The other 11 stayed failures. The overall numerator rose from 58 to 80 at the same denominator of 156. The archive describes re-simulating the same submissions. The JSON supports a comparison of their saved measurements and metadata. [22 individual changes](tables/threshold_changes.csv) · [Archived regrading procedure](../../../dataset-build/stage5-eval/regrade.py)

**Rerun and merge.** Comparing full row contents by key identifies 77 identical carryovers and 79 replacements. Every replaced record had exit code 1 and a five-hour account-limit message. The replacement counts were 21 A, 26 B and 32 C. The transitions were 71 fail → pass, 6 pass → pass and 2 fail → fail. The six pass → pass rows had already benefited from the threshold correction (4 B, 2 C). The other 16 changed verdicts carried through unchanged. The final numerator is 74 carried-over passes plus 77 passes on replacements, or equivalently 58 + 22 + 71 = 151. [All matched slots](tables/records.csv) · [Historical rerun selection](../../../dataset-build/stage5-eval/rerun.py)

There was partial work before the account limit. Eleven replaced attempts (5 B, 6 C) recorded positive token counts and a combined $9.298742. The other 68 recorded zero tokens and zero cost. The initial and regraded snapshots therefore mix completed runs with interrupted or refused attempts. Using their condition rates to estimate feedback effects would mix infrastructure availability with repair performance.

## Paired task-level outcomes

| A | B | C | Tasks |
| --- | --- | --- | --- |
| Pass | Pass | Pass | 48 |
| Pass | Pass | Fail | 2 |
| Fail | Fail | Pass | 1 |
| Fail | Pass | Pass | 1 |

| Pair | Both pass | Left only | Right only | Both fail | Left − right (pp) |
| --- | --- | --- | --- | --- | --- |
| A / B | 50 | 0 | 1 | 1 | -1.92 |
| A / C | 48 | 2 | 2 | 0 | +0.00 |
| B / C | 49 | 2 | 1 | 0 | +1.92 |

Each pair compares two conditions on the same circuit and fault instance. The percentage-point difference uses all 52 pairs. On `fan_smc/fz5-parameter`, only C passed. On `lb_opamp_47_9/cb3-combined`, B and C passed. On `lb_opamp_47_9/fz6-connectivity` and `lb_opamp_43_9/cb1-combined`, A and B passed. These four instances account for all five failures. [52 matched tasks](tables/paired_tasks.csv) · [Pairwise counts](tables/paired_comparisons.csv)

## Resources consumed by final runs

Each cell gives **observed total / per-run median**. Calls, edits and wall time cover 52/52 runs per group. Token and cost statistics cover A 51/52, B 51/52 and C 50/52. The CSV also gives observed counts, missing counts, means and ranges for each metric, including token components.

| Final resource | A | B | C |
| --- | --- | --- | --- |
| Simulator calls | 0 / 0 | 72 / 1 | 68 / 1 |
| Candidate edits | 62 / 1 | 70 / 1 | 72 / 1 |
| Agent wall time (s) | 8,881.74 / 130.65 | 13,698.44 / 226.92 | 12,866.01 / 194.11 |
| Tokens | 2,074,283 / 36,107.0 | 2,636,090 / 43,155.0 | 2,347,553 / 42,197.5 |
| Recorded cost (USD) | 40.03 / 0.68 | 51.60 / 0.86 | 47.65 / 0.84 |

![Per-run agent wall time, tokens and recorded cost by condition](figures/resources.png)

- **Simulator calls** count agent-facing nominal evaluations. The A interface disables them. Each B and C run used between one and three calls. The grader's own evaluations are outside this count.
- **Candidate edits** count submitted diagnosis records, with one required per candidate. All 156 recorded edit counts agree with the lengths of those logs. An edit count is a proxy for candidate submissions. File-write histories would be needed to verify every individual modification.
- **Elapsed time** is the runner's `wall_seconds` around the agent call, including timeout handling. Its sum of 35,446.19 seconds measures accumulated agent time. Concurrent execution and subsequent grading make end-to-end experiment duration a different quantity.
- **Tokens** total 7,057,926 across the 152 observed final runs. Input includes cache creation, and adding output reproduces the logged total. Cache-read tokens have their own column and are excluded from that sum. B has one recorded run at 166,268 tokens against the monitored 120,000-token threshold. The enforced time cap was 900 seconds.
- **Cost** totals $139.290623 for the 152 final rows with a value. Amounts are summed before rounding. Adding the superseded attempts' recorded $9.298742 gives $148.589365 across the distinct archived attempts with known amounts. Regrading reuses the earlier agent work. Both sums omit unrecorded charges and neither supplies a complete invoice. [Resource statistics](tables/resource_summary.csv) · [Usage field definitions](../../../dataset-build/stage5-eval/agents.py) · [Timing and edit accounting](../../../dataset-build/stage5-eval/runner.py)

## Failure and timeout evidence

All 156 final candidates were marked legal. The merged rows have zero infrastructure-error or agent-error entries. All five unsuccessful candidates failed both visible and hidden checks.

| Final run outcome | A | B | C |
| --- | --- | --- | --- |
| Completed and passed | 50 | 51 | 49 |
| Completed and failed | 1 | 0 | 1 |
| Timed out and passed | 0 | 0 | 1 |
| Timed out and failed | 1 | 1 | 1 |

A and B timed out on `fan_smc/fz5-parameter`. C also timed out on that task, but its saved candidate passed. C's timeout on `lb_opamp_43_9/cb1-combined` left gain and unity-gain frequency failures at some corners. The two completed failures were A on `lb_opamp_47_9/cb3-combined` and C on `lb_opamp_47_9/fz6-connectivity`. Both missed gain, unity-gain frequency, phase margin and swing, as well as hidden offset, current, slew and corner checks. The time flag describes how the run ended. Its causal contribution to a failure cannot be isolated from one attempt. [Six exceptional records and their checks](tables/failures_and_timeouts.csv)

## Limits on interpretation

**Verified facts.** The keyed records reproduce the counts, resource coverage and transitions above. The final score measures satisfaction of the archived electrical checks. A different electrically acceptable repair can receive the same verdict as reversing the injected change.

**Missing evidence.** Each of the four timeouts lacks token usage and cost, including the successful timeout. The resource means and medians use observed values only. A longer-running subset is therefore missing from usage summaries. The three snapshots contain neither a billing ledger nor the full waveforms and final netlists needed for independent electrical simulation. Visible failures can be reconstructed from recorded per-corner lists, but raw visible measurements cannot all be re-derived. The JSON also lacks repeated attempts under identical conditions for estimating run-to-run variability.

**Potential bias.** Forty-eight all-pass triples leave few opportunities to observe differences (a ceiling effect). The tasks share six circuits, and circuits with more faults receive more weight. Rerun exposure also differs by group and could couple collection time or service conditions to feedback condition. Whether fault descriptions or netlist cues made these tasks particularly easy is a plausible benchmark-specific explanation that these records alone cannot test.

**Unsupported conclusions.** A one-task advantage does not establish B's superiority or equivalence among conditions. These data cannot establish a causal effect of structured feedback on cost or success, the effect of extending the timeout, or performance on other agents, circuits or fault distributions. No equivalence margin or repeated-trial uncertainty estimate is supplied.

## Sources and reproduction

The inputs were taken from repository revision `0b687071c2b872629fd4bbc468d0f462ceb6ca77`. The script checks their SHA-256 digests before computing any outputs.

| Snapshot | Source file | SHA-256 |
| --- | --- | --- |
| original | [trial1-held-out-2026-12-01.json](../../../dataset-build/stage5-eval/trial1-held-out-2026-12-01.json) | `be28a19c9185879ed455e15166086d5cddd45ac6f59304b5851661b8296ce7f0` |
| regraded | [trial1-regraded-2026-12-01.json](../../../dataset-build/stage5-eval/trial1-regraded-2026-12-01.json) | `dad5ff2a867df72f5c659efc599bca4183383eb0df1dd58d830e00025af3a2eb` |
| final | [trial1-complete-2026-12-01.json](../../../dataset-build/stage5-eval/trial1-complete-2026-12-01.json) | `8af00d78e11f0b8530c1699fdaad4c5ffe2ec5a440272d10fbf76dacaa6a82bc` |

From the repository root, run the following with Python 3 and Matplotlib (verified with 3.11.2 of Matplotlib). The script reads the three JSON files, uses the adjacent report template and writes seven CSVs, two PNGs and this report alongside the script. CSV verdicts use 1 for pass and 0 for fail. Blank usage cells indicate missing values. For each run, `regrade_applied` marks a rescored submission, `rerun` marks a replaced attempt, and the two signed delta columns record changes to the numerator.

```bash
python3 contributions/jingshu/trial1-independent-analysis/analyze.py
```

[Analysis script](analyze.py) · [Score and execution categories by group](tables/stage_summary.csv) · [中文学习说明](GUIDE.zh-CN.md)
