# Harness fixes • final integration QA

3 December 2026. Reviewed for manual delivery on the T9 ext4 workspace. Python 3.14.10, NumPy 2.5.4, SQLite 3.54.1. The model CLI and ngspice were never launched by this QA.

## Integration and provenance

Fetched github/main d06dc5e and github/pratosh/diagnosis-scoring 9ed59cc. Their common base is 0e994d4, with 2 and 11 commits on the respective sides. The main-side delta contains the 40 personal contribution files. The Pratosh-side delta contains 24 files. Neither delta overlaps the harness patch. In a private local Git repository, one detached worktree started at main and one at the Pratosh head. The latter received the exact main-side patch including the frozen tests. The harness patch was applied and both working trees were compared byte-for-byte against the tested source files. No merge commit was created. The local origin snapshot and the experimental-validation branch remain available.

## Results

| Suite | Current passed / failed | Integrated passed / failed |
|---|---:|---:|
| Frozen audit (44) | 30 / 14 | 33 / 11 |
| Tasks 4–6 (6) | 6 / 0 | 6 / 0 |
| Task 7 (24) | 24 / 0 | 24 / 0 |
| All existing (74) | **60 / 14** | **63 / 11** |
| Final QA (13) | 13 / 0 | 13 / 0 |
| All distinct tests (87) | **73 / 14** | **76 / 11** |
| Separate synthetic full-probe control | 6 / 0 | 6 / 0 |

All failures above are assertion failures. No tests were skipped. The sensitivity control reruns six frozen methods after adding the missing synthetic corner logs only in memory/scratch. It is excluded from the 87. The ZIP contains the verbose transcripts and the control driver. The preceding Task 7 transcripts recorded 31/44 on main and 34/44 on integration. The historical audit's own results remain attached to their original source revision.

## Individual historical failures

Rows 1–10 are the ten outstanding on the preceding integrated run. Row 11 was exposed by the final evaluator contract check. Every row still fails in the untouched frozen suite.

| # | Historical method | Classification | Reason and evidence |
|---:|---|---|---|
| 1 | `test_a_has_no_simulator_interface` | Tool contract | Requires legacy Read/Edit/Write names. A exposes public read and counted submit. A rejects a direct simulation request. |
| 2 | `test_b_c_normal_interfaces` | Tool contract | Requires the legacy shell simulator permission. The B/C broker supplies a named simulate operation. The real stdio tool-list test checks its presence and absence by condition. |
| 3 | `test_unparseable_agent_stdout_does_not_fabricate_tokens` | Eligibility policy | The token and exit assertions succeed. The final assertion awards a verified outcome after exit 1 with no accepted edit. The runner retains the ID 0 electrical checkpoint and leaves the experimental row unresolved as agent_failure. This fixture also lacks the eight corner logs. |
| 4 | `test_agent_timeout_grades_latest_candidate` | Fixture contract | Timeout and unknown usage are recorded. The expected positive half supplies only nominal H4 evidence. Completing its eight corner logs restores both timeout verdict assertions. |
| 5 | `test_all_scheduled_slots_denominator` | Denominator policy | Expects aggregate.tasks to include a grader timeout. The legacy group counts evaluable rows. The new accounting fields expose scheduled and evaluable denominators and both rates. |
| 6 | `test_empty_diagnosis_log` | Fixture contract | The parsed diagnosis count and list are empty. H4 lacks eight logs. With the missing synthetic probes supplied the original joint assertion passes. |
| 7 | `test_h3_strict_boundary_in_amperes` | Fixture contract | The fixture exercises the per-circuit strict current bound. Other applicable probes lack eight corners. With those logs supplied the original boundary assertion passes. |
| 8 | `test_legal_visible_hidden_pass` | Fixture contract | Positive visible measurements cover nine points. Only the nominal hidden slew is present. The unchanged positive assertion passes with full probe coverage. |
| 9 | `test_malformed_diagnosis_preserves_electrical_score` | Fixture contract | Electrical grading runs before the malformed line is parsed. Its stored negative hidden verdict reflects the incomplete probe fixture. Full probes recover the original positive assertion. |
| 10 | `test_missing_diagnosis_preserves_electrical_score` | Fixture contract | A missing log is recorded independently of the grade. The positive fixture omitted eight hidden probe logs. The same assertion passes when they are present. |
| 11 | `test_unsimulatable_submission` | Additional fixture contract found in final QA | Reports a failed point and simulation_ok=false while the process mock exits 0. All ten frozen evaluators exit 1 for a failed grid. The grader records the conflict as infrastructure failure. A new paired test checks both the consistent electrical failure and the contradictory output. |

Three additional real defects appear with the main scorer. `test_cli_exact_repair_is_edit_consistent` checks reconstruction of the faulty start for an exact repair. `test_parameter_change_survives_following_param_line` catches multi-line parameter-key collisions. `test_constant_single_label_kappa_is_undefined` checks an undefined agreement statistic. All three pass with the branch-owned scorer unmodified. The engineering and policy issues below have separate dispositions from the historical fixture assertions.

## Review findings

| Area | What the review or tests establish | Remaining exposure or next evidence |
|---|---|---|
| Submission and budget | The public tool checks method and argument shape. SQLite serializes candidate registration and reservations. Full paired bytes and a SHA-256 digest identify each accepted ID. The broker records the diagnosis in the same transaction. Closing seals the ledger before archival. Duplicate and sixth submissions and concurrent reservations are exercised. The compatibility counter cannot authorize an operation. | A digest distinguishes bytes. Electrically equivalent submissions with different comments can use additional IDs, each charged to the five-edit/five-call cap. Trusted offline stubs have a file-import adapter. Its use must remain limited to trusted code. |
| Protected data | The real stdio tool list was queried locally with Python. read_task returns TASK.md, spec.json and the two accepted netlists. Fixed arguments give the agent no general path or shell operation. The live directory has an opaque name. Candidate snapshots, labels, reference, ledger and final grades stay outside the public reader. Post-build leak checks also run under optimized Python. | OS isolation is absent in this host model. Same-user filesystem access can reach private artifacts given an independent execution or file channel. CLI flags alone cannot establish isolation of hooks, plugins, settings, parent directories or simulator subprocesses. No hostile agent, raw bypass or paid agent was run. |
| Fairness and feedback | A/B/C all accept up to five distinct paired edits. A rejects simulation. B/C use one reservation per ID and five per task across ID 0 and edits. ID 0 consumes no edit. Both groups read the trusted circuit spec and share the backend, units, missingness and nominal key. Archival replay compares values across all ten circuits. C derives feedback using public limits. | A baseline measurement leaves B/C four further feedback calls and five editing slots. A condition comparison concerns this defined intervention. Fresh numerical parity on the configured simulator awaits Task 8. |
| Grid and grading | Strict JSON rejects duplicate keys. Configured point sets must match exactly. Visible metrics, per-point status, applicable H1–H5 probes and finite values determine verification. Incomplete H4 corner evidence fails. Malformed probe tokens cannot be accepted by numeric-prefix parsing. The process exit must agree with its grid verdict. | Hidden and public checks share the frozen deck and simulation. Archive replay checks analysis of existing electrical data. Independent physics and fresh execution require the configured host. |
| Failures and time | Electrical checkpoint precedes diagnosis parsing. Missing and broken diagnoses preserve the checkpoint. Timeout records, journal recovery, five-slot fairness, abnormal exits and unknown usage are exercised. Group cleanup uses the owned process group even if its leader exited. Authentication refusal is classified as infrastructure. The model wall cap is 900 s. Tokens above 120,000 are monitored. | The grading timeout is separate and circuit-dependent. The process group cannot establish containment for an independently detached child. End-to-end CLI shutdown and telemetry remain deployment checks. Usage-limit refusals can be unresolved before grading. |
| Evidence and statistics | Manifest and journal retain scheduled slots. Evaluable outcomes and infrastructure failures are reported explicitly. A grader timeout contributes to unresolved and infrastructure counts. An agent timeout can still have an evaluable electrical verdict. | Team to choose the primary denominator and the credit rule for a failed agent before its first submission. Neither changes historical Trial 1. |

## Data integrity

Compared Git blob bytes for every tracked path outside the harness payload on both detached trees and the primary checkout. This includes all 40 contribution files from 834ad91, 779 files in dataset-release, 236 under stage4-faults, 819 under audit, and 1,408 existing Stage 5 trial1-prefixed artifacts on main. The Pratosh checkout also retains his additional diagnosis-result file. The SHA-256 of the original audit transcript is `1892aac6b26b09f7702229bef8b63d4526116c1c742db8ab5a7e73932e7ba366`. The complete Trial 1 JSON is `8af00d78e11f0b8530c1699fdaad4c5ffe2ec5a440272d10fbf76dacaa6a82bc`. The per-tree scorer SHA-256 values and file counts are in logs/integrity.json. Original transcripts and archives were read in place or from immutable objects.

## Individual execution matrix

The labels below match Python unittest discovery. The six input tests include all retained alternatives in each condition. Final QA also runs the 4-row smoke and 52-row full acceptance procedure using synthetic nominal feedback and archived reference grids. These two tests measure runner and checker behavior. They are not fresh oracle scores.

| Suite | Test | Current | Integrated |
|---|---|---|---|
| 44 | `test_archive.Archive.test_combined_label_coverage` | ok | ok |
| 44 | `test_archive.Archive.test_matched_denominators_and_timeouts` | ok | ok |
| 44 | `test_archive.Archive.test_recorded_edit_and_call_counts` | ok | ok |
| 44 | `test_archive.Archive.test_recorded_grids_and_verdict_schema` | ok | ok |
| 44 | `test_archive.Archive.test_recorded_token_coverage_and_excess` | ok | ok |
| 44 | `test_budgets.Budgets.test_a_has_no_simulator_interface` | FAIL | FAIL |
| 44 | `test_budgets.Budgets.test_b_c_normal_interfaces` | FAIL | FAIL |
| 44 | `test_budgets.Budgets.test_five_sequential_calls_then_denial` | ok | ok |
| 44 | `test_budgets.Budgets.test_one_simulation_per_unchanged_candidate` | ok | ok |
| 44 | `test_budgets.Budgets.test_process_timeout_requests_cleanup` | ok | ok |
| 44 | `test_budgets.Budgets.test_sixth_distinct_candidate_cannot_be_credited` | ok | ok |
| 44 | `test_budgets.Budgets.test_token_threshold_monitored_without_termination` | ok | ok |
| 44 | `test_budgets.Budgets.test_unparseable_agent_stdout_does_not_fabricate_tokens` | FAIL | FAIL |
| 44 | `test_diagnosis.Diagnosis.test_cli_exact_repair_is_edit_consistent` | FAIL | ok |
| 44 | `test_diagnosis.Diagnosis.test_combined_category_available_in_task_schema` | ok | ok |
| 44 | `test_diagnosis.Diagnosis.test_combined_second_part_and_category` | ok | ok |
| 44 | `test_diagnosis.Diagnosis.test_consistency_on_faulty_to_final_diff` | ok | ok |
| 44 | `test_diagnosis.Diagnosis.test_parameter_change_survives_following_param_line` | FAIL | ok |
| 44 | `test_diagnosis.Kappa.test_constant_single_label_kappa_is_undefined` | FAIL | ok |
| 44 | `test_diagnosis.Kappa.test_empty_and_unpaired_ratings` | ok | ok |
| 44 | `test_diagnosis.Kappa.test_perfect_agreement_multiple_labels` | ok | ok |
| 44 | `test_diagnosis.Kappa.test_regular_agreement_with_incomplete_pair` | ok | ok |
| 44 | `test_grading.Grading.test_agent_timeout_grades_latest_candidate` | FAIL | FAIL |
| 44 | `test_grading.Grading.test_all_scheduled_slots_denominator` | FAIL | FAIL |
| 44 | `test_grading.Grading.test_applicable_but_missing_probe` | ok | ok |
| 44 | `test_grading.Grading.test_empty_diagnosis_log` | FAIL | FAIL |
| 44 | `test_grading.Grading.test_grader_timeout_is_unresolved_and_recorded` | ok | ok |
| 44 | `test_grading.Grading.test_h3_family_default_without_override` | ok | ok |
| 44 | `test_grading.Grading.test_h3_strict_boundary_in_amperes` | FAIL | FAIL |
| 44 | `test_grading.Grading.test_incomplete_grid_cannot_verify` | ok | ok |
| 44 | `test_grading.Grading.test_inconsistent_positive_grade_missing_hidden_pass` | ok | ok |
| 44 | `test_grading.Grading.test_infrastructure_exception_is_persisted` | ok | ok |
| 44 | `test_grading.Grading.test_invalid_evaluator_json_is_infrastructure_failure` | ok | ok |
| 44 | `test_grading.Grading.test_legal_visible_hidden_pass` | FAIL | FAIL |
| 44 | `test_grading.Grading.test_malformed_diagnosis_preserves_electrical_score` | FAIL | FAIL |
| 44 | `test_grading.Grading.test_missing_diagnosis_preserves_electrical_score` | FAIL | FAIL |
| 44 | `test_grading.Grading.test_missing_dut_is_scored_failure` | ok | ok |
| 44 | `test_grading.Grading.test_missing_params_is_scored_failure` | ok | ok |
| 44 | `test_grading.Grading.test_no_result_file_keeps_evaluator_reason` | ok | ok |
| 44 | `test_grading.Grading.test_not_applicable_is_excluded` | ok | ok |
| 44 | `test_grading.Grading.test_task_ctx_numeric_comparators` | ok | ok |
| 44 | `test_grading.Grading.test_unsimulatable_submission` | FAIL | FAIL |
| 44 | `test_grading.Grading.test_visible_failure_on_one_corner` | ok | ok |
| 44 | `test_grading.Grading.test_visible_pass_hidden_fail` | ok | ok |
| 6 | `test_harness_inputs.HarnessInputs.test_all_retained_workspaces` | ok | ok |
| 6 | `test_harness_inputs.HarnessInputs.test_full_line_cleanup_preserves_other_bytes` | ok | ok |
| 6 | `test_harness_inputs.HarnessInputs.test_inverse_patch_uses_original_bytes` | ok | ok |
| 6 | `test_harness_inputs.HarnessInputs.test_missing_metrics_failed_points_and_wrong_keys` | ok | ok |
| 6 | `test_harness_inputs.HarnessInputs.test_nominal_replay_all_circuits_and_both_formats` | ok | ok |
| 6 | `test_harness_inputs.HarnessInputs.test_runner_hides_live_path_and_preserves_scoring_key` | ok | ok |
| 24 | `test_task7.Robustness.test_agent_launch_failure_is_unresolved` | ok | ok |
| 24 | `test_task7.Robustness.test_applicable_hidden_probes_require_every_point` | ok | ok |
| 24 | `test_task7.Robustness.test_archive_replay_all_ten_hidden_suites` | ok | ok |
| 24 | `test_task7.Robustness.test_broker_submission_and_final_grade_match` | ok | ok |
| 24 | `test_task7.Robustness.test_concurrent_reservation_tampered_counter_and_task_cap` | ok | ok |
| 24 | `test_task7.Robustness.test_condition_a_and_direct_entry_fail_closed` | ok | ok |
| 24 | `test_task7.Robustness.test_distinct_submissions_compete_for_last_slot` | ok | ok |
| 24 | `test_task7.Robustness.test_duplicate_json_key` | ok | ok |
| 24 | `test_task7.Robustness.test_five_candidates_each_condition_and_sixth_rejected` | ok | ok |
| 24 | `test_task7.Robustness.test_full_grid_and_checkpoint` | ok | ok |
| 24 | `test_task7.Robustness.test_grade_precedes_diagnosis_and_survives_corrupt_lines` | ok | ok |
| 24 | `test_task7.Robustness.test_h3_uses_nominal_and_strict_threshold_with_full_probes` | ok | ok |
| 24 | `test_task7.Robustness.test_invalid_card_never_reaches_evaluator` | ok | ok |
| 24 | `test_task7.Robustness.test_ledger_is_independent_of_log_and_unsubmitted_bytes` | ok | ok |
| 24 | `test_task7.Robustness.test_malformed_output_and_abnormal_exit` | ok | ok |
| 24 | `test_task7.Robustness.test_missing_diagnosis_and_agent_timeout` | ok | ok |
| 24 | `test_task7.Robustness.test_missing_extra_empty_and_point_count` | ok | ok |
| 24 | `test_task7.Robustness.test_nonfinite_values_and_invalid_types` | ok | ok |
| 24 | `test_task7.Robustness.test_point_timeout_is_unresolved` | ok | ok |
| 24 | `test_task7.Robustness.test_schedule_aborts_and_resumes_all_slots` | ok | ok |
| 24 | `test_task7.Robustness.test_scheduled_accounting_and_recovery_keys` | ok | ok |
| 24 | `test_task7.Robustness.test_stdio_tools_and_real_agent_command_surface` | ok | ok |
| 24 | `test_task7.Robustness.test_ticket_cannot_be_replayed_or_redirected` | ok | ok |
| 24 | `test_task7.Robustness.test_timeout_and_invalid_submission_field_contract` | ok | ok |
| qa | `test_delivery_qa.DeliveryQA.test_auth_refusal_is_a_launch_failure` | ok | ok |
| qa | `test_delivery_qa.DeliveryQA.test_broker_read_surface_and_edit_capacity_in_all_conditions` | ok | ok |
| qa | `test_delivery_qa.DeliveryQA.test_feedback_rejects_abnormal_and_contradictory_output` | ok | ok |
| qa | `test_delivery_qa.DeliveryQA.test_feedback_uses_ledger_circuit_and_protected_spec` | ok | ok |
| qa | `test_delivery_qa.DeliveryQA.test_optimized_interpreter_preserves_workspace_checks` | ok | ok |
| qa | `test_delivery_qa.DeliveryQA.test_oracle_compares_values_and_missingness` | ok | ok |
| qa | `test_delivery_qa.DeliveryQA.test_oracle_full_checker_with_archived_reference_grids` | ok | ok |
| qa | `test_delivery_qa.DeliveryQA.test_oracle_smoke_checker_with_synthetic_feedback` | ok | ok |
| qa | `test_delivery_qa.DeliveryQA.test_partial_probe_number_is_never_a_measurement` | ok | ok |
| qa | `test_delivery_qa.DeliveryQA.test_process_cleanup_uses_owned_group_id` | ok | ok |
| qa | `test_delivery_qa.DeliveryQA.test_rejected_simulation_does_not_consume_an_edit` | ok | ok |
| qa | `test_delivery_qa.DeliveryQA.test_unknown_token_usage_stays_unknown` | ok | ok |
| qa | `test_delivery_qa.DeliveryQA.test_unsimulatable_grid_and_process_exit_are_consistent` | ok | ok |
