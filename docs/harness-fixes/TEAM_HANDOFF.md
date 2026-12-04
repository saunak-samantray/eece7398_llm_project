# EECE7398 harness • final cross-review handoff

**For Jingshu and Pratosh.** Review the Tasks 4–7 patch on `jingshu/harness-fixes` against `github/main` at `d06dc5e`. PR #1 already contains the 40 contribution files from `834ad91`. Pratosh’s `9ed59cc` is still on a separate branch. The compatibility checkout includes both sets of changes. The harness reads its output contract without changing diagnosis.py. Use CROSS_REVIEW.md for the A/B finding matrix and final regression counts. FINAL_QA.md is the earlier 87-test checkpoint.

The existing opaque task inputs, shared four-category schema, circuit-specific nominal lookup, five-edit SQLite budget, full-grid grading and pre-diagnosis electrical checkpoint remain in place. This revision separates model prose from service errors, protects failed-attempt evidence, prevents re-drawing model failures, and records feedback infrastructure loss and the measured candidate identity. Model sessions require an explicitly configured, isolated-from-project cwd, pinned CLI/model/reasoning controls and compatible broker capabilities.

**For Saunak.** Follow ORACLE-CHECK.md in the configured checkout. For each of original, subtle and blatant3, inspect the catalog, run real B/C stdio smoke, and grade the repaired reference and unchanged input in A. Use independent result directories and retain the schedule, ledger, raw grid, hidden margins, negative-control failure axes and checker logs. The current catalog contains 52, 29 and 16 tasks respectively. Local catalog, inverse-byte and grid-definition checks passed for all 97 tasks. The electrical gate covers 97 positive and 97 negative controls plus 24 B/C broker runs. Fresh electrical acceptance and real deployment context remain open.

**For the experiment owner.** Select and record the exact model, CLI build, effort and thinking with the team. Bare mode in the locally inspected CLI uses API-key authentication. Confirm the deployed authentication route and billing, mandatory settings, tool surface, served model, process-tree cleanup and same-UID or container isolation before allowing inference. Register the team's decisions on C1–C8 using POLICY_DECISIONS.md. A grader failure can be investigated using the identical stored bytes. Do not remove model-attempt markers to rerun a behavioral outcome.

## Regression evidence for delivery

The 105 distinct tests ran on each code combination. All failures were assertions in the original 44. The harness suites use fixtures, archived measurements and local subprocesses. The 87-test report in FINAL_QA.md records an earlier checkpoint.

| Suite | Main + harness, passed / failed | Main + harness + Pratosh, passed / failed |
|---|---:|---:|
| Historical audit (44) | 29 / 15 | 32 / 12 |
| Input and feedback (6) | 6 / 0 | 6 / 0 |
| Grading and budgets (24) | 24 / 0 | 24 / 0 |
| Integration QA (13) | 13 / 0 | 13 / 0 |
| Cross-review (18) | 18 / 0 | 18 / 0 |
| **Total (105)** | **90 / 15** | **93 / 12** |

### Historical failures on both trees

| Unchanged test | Failing expectation and disposition |
|---|---|
| `test_a_has_no_simulator_interface` | Expects legacy Read/Edit/Write tool names. A now exposes a public reader and a counted submit operation. A rejects simulation. |
| `test_b_c_normal_interfaces` | Expects a Bash simulator permission. B/C now expose the broker’s named simulation tool. |
| `test_agent_timeout_grades_latest_candidate` | The fixture supplies the nominal H4 probe only. Eight missing corner logs prevent its expected positive verdict. |
| `test_empty_diagnosis_log` | The empty diagnosis parses as expected. Eight missing H4 corner logs fail the joint electrical assertion. |
| `test_h3_strict_boundary_in_amperes` | The test also requires a passing H4 result. Its eight non-nominal probe logs are absent. |
| `test_legal_visible_hidden_pass` | The public grid is complete, but the positive hidden fixture contains only nominal slew evidence. |
| `test_malformed_diagnosis_preserves_electrical_score` | The electrical checkpoint survives malformed diagnosis data. Its expected positive verdict lacks eight H4 corner logs. |
| `test_missing_diagnosis_preserves_electrical_score` | The missing log is recorded. The earlier electrical checkpoint reflects the same eight missing corners. |
| `test_unsimulatable_submission` | The evaluator fixture returns a failed grid and exits zero. Frozen evaluators exit one on a failed grid. The harness records contradictory output as infrastructure failure. |
| `test_unparseable_agent_stdout_does_not_fabricate_tokens` | Unknown token usage stays null. The final assertion expects repair credit after exit 1 before the first accepted edit. The runner retains the baseline grade and records an unresolved agent failure. The fixture also lacks corner logs. See C1. |
| `test_grader_timeout_is_unresolved_and_recorded` | The timeout is recorded. The last assertion expects the slot to qualify for another agent run. Recovery uses the archived submission. The classification of persistent timeouts needs a C2 decision. |
| `test_all_scheduled_slots_denominator` | The legacy grouped count uses evaluable slots. The assertion includes scheduled timeouts. Both denominators are available in accounting. The primary endpoint needs a C8 decision. |

The earlier six-case sensitivity check supplied the missing synthetic H4 logs and recovered all six positive-fixture assertions. It is separate from the 105 tests.

### Historical failures specific to the main scorer

| Unchanged test | Scorer defect on main |
|---|---|
| `test_cli_exact_repair_is_edit_consistent` | Exact-repair consistency uses an incorrectly reconstructed faulty start. |
| `test_parameter_change_survives_following_param_line` | A subsequent `.param` line overwrites an earlier parameter entry. |
| `test_constant_single_label_kappa_is_undefined` | A constant single-label rating produces a defined agreement value even though kappa is undefined. |

All three pass with Pratosh’s scorer. His branch and its diagnosis outputs are a separate delivery. Preserve the raw audit and Trial 1 records under their original revisions.

From the repository root, run both discovery commands and retain the outputs independently. The historical suite exits nonzero on both revisions.

```bash
python3 -B -m unittest discover -v -s contributions/jingshu/grader-regression-tests
python3 -B -m unittest discover -v -s dataset-build/stage5-eval/tests
```
