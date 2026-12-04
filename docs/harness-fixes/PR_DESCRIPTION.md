# Harden Stage 5 grading, agent budgets and experimental failure accounting

This PR targets `main` at `d06dc5e` from `jingshu/harness-fixes`. Pratosh’s scorer at `9ed59cc` was tested separately and is pending integration.

- Derive feedback and grading points from the circuit specification. Remove generated answer hints, share the diagnosis schema across conditions, and validate every public point and applicable hidden check.
- Use harness-owned candidate snapshots and one-use simulation reservations. Save the electrical grade before diagnosis parsing. Report scheduled, evaluable, unresolved, infrastructure and verified counts.
- Classify typed service errors independently from model answers. Preserve partial ledgers and agent records on exceptional finalization. Keep behavioral failures terminal. Regrade stored submissions after grading problems.
- Require explicit model/CLI/reasoning pins, clean external model workspaces and a non-inference preflight. Add neutral fixture tests for the actual Python stdio and nominal child processes.
- Parameterize oracle acceptance by the retained source catalog. Include paired reference/start controls, per-circuit B/C broker smoke, hidden margins and evidence retention.

## Validation

| Checkout | Historical audit (44) | Added harness tests (61) | Total (105) |
|---|---:|---:|---:|
| Main plus patch | 29 passed, 15 failed | 61 passed | 90 passed, 15 failed |
| Same patch with Pratosh’s branch | 32 passed, 12 failed | 61 passed | 93 passed, 12 failed |

The 12 shared historical failures comprise two legacy tool assertions, six fixtures missing H4 corner evidence, one inconsistent evaluator exit fixture, and three assertions about baseline repair credit, grader-timeout recovery and the success-rate denominator. Pratosh’s scorer also fixes faulty-start reconstruction, multi-line parameter handling and single-label kappa. The handoff maps each failed assertion to its cause. [Historical failure details](TEAM_HANDOFF.md#historical-failures-on-both-trees)

## Acceptance before the next experiment

- Local catalog and grid checks covered 97 tasks across original (52), subtle (29) and blatant3 (16). Saunak must run 97 repaired references, 97 unchanged starts and 24 B/C broker runs on the configured ngspice/PDK host. [Oracle procedure](ORACLE-CHECK.md)
- Live agent isolation, effective CLI settings, accessible data and tools, served model and process cleanup still require deployment evidence. The team must approve the exact experiment pins, budget accounting, recovery and primary denominator before a model trial. [Decision register](POLICY_DECISIONS.md)
- The patch preserves the frozen inputs, original audit, historical Trial 1 and each branch’s own `diagnosis.py`.
