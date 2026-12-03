# Behavioral coverage matrix

One row is one collected unittest on revision `0b687071c2b872629fd4bbc468d0f462ceb6ca77`. Names below omit the common `test_` prefix. PASS and FAIL refer to the stated expectation. Every FAIL is a real assertion in the [execution transcript](execution-results.txt). Coverage here describes the requested behaviors; no statement or branch percentage was measured.

## Grading and failure accounting

These 22 tests exercise [grading](test_grading.py) with synthetic measurements or injected exceptions. The real grader, hidden checks and runner are used unless a row specifies an injected grader result. No circuit is simulated.

| Test | Input and expected behavior | Observed |
| --- | --- | --- |
| legal_visible_hidden_pass | Copied candidate, nine passing points and passing probes should verify. | PASS |
| visible_pass_hidden_fail | Excess H3 current should fail a visibly passing candidate and count one task. | PASS |
| visible_failure_on_one_corner | A visible metric exactly at a strict lower limit should fail both that corner and H1. | PASS |
| unsimulatable_submission | Evaluator reports unsuccessful simulation. All verdict flags should be false, with 0/1 successes. | PASS |
| missing_dut_is_scored_failure | Missing DUT should produce a failed submission in the denominator. | FAIL · null verdict, missing hidden_pass |
| missing_params_is_scored_failure | Missing parameter file should produce a failed submission in the denominator. | FAIL · same schema defect |
| no_result_file_keeps_evaluator_reason | Evaluator terminates without a result. The persisted row should identify the cause. | FAIL · KeyError masks original reason |
| inconsistent_positive_grade_missing_hidden_pass | Inject a malformed positive grader response. A verified pass must never be credited. | PASS · explicit unresolved row |
| missing_diagnosis_preserves_electrical_score | Delete the log, then supply passing electrical measurements. The completed grade should survive. | FAIL · FileNotFoundError replaces grade |
| malformed_diagnosis_preserves_electrical_score | Truncate a diagnosis JSON object. The completed grade should survive. | FAIL · JSONDecodeError replaces grade |
| empty_diagnosis_log | A present, empty log should yield zero diagnoses while preserving the grade. | PASS |
| invalid_evaluator_json_is_infrastructure_failure | A syntactically invalid evaluator result should be recorded as unresolved. | PASS |
| incomplete_grid_cannot_verify | Supply just one of nine configured points with passing probes. A complete pass must require the full grid. | FAIL · verified true |
| grader_timeout_is_unresolved_and_recorded | Inject an evaluator timeout at the circuit-scaled 4,800 s mock cap. Persist a null grade eligible for retry. | PASS |
| all_scheduled_slots_denominator | With one pass and a separate grader timeout, the requested all-scheduled denominator should be two. | FAIL · existing evaluable-only aggregate counts one |
| infrastructure_exception_is_persisted | Inject an evaluator OSError. Keep the row and its cause, flag it for retry, exclude it from the existing evaluable-only aggregate. | PASS |
| agent_timeout_grades_latest_candidate | At a mocked 900 s timeout, grade each saved candidate. A passing and failing candidate should produce 1/2 with unknown tokens. | PASS |
| h3_strict_boundary_in_amperes | Test 9.20212 mA and the floating-point neighbors immediately below and above 18.4 mA, including equality. | PASS · strict less-than |
| h3_family_default_without_override | With no per-circuit override, apply the 5 mA family limit and reject equality. | PASS |
| applicable_but_missing_probe | An applicable H3 probe without a current reading should fail. | PASS |
| not_applicable_is_excluded | With no applicable probes or H5 spread check, H1 alone counts. Inapplicable checks have no passing grade. | PASS |
| task_ctx_numeric_comparators | Test missing values, strict single-sided boundaries and inclusive interval endpoints. | PASS |

## Budgets and process handling

These eight [interface tests](test_budgets.py) run the real configuration and wrapper logic. External process calls and measurements are mocked.

| Test | Input and expected behavior | Observed |
| --- | --- | --- |
| a_has_no_simulator_interface | Build A. Check the workspace, command tool list, normal simulator helper and recorded calls. | PASS · zero |
| b_c_normal_interfaces | Build B and C. Check simulator availability and an initial call budget of five. | PASS |
| five_sequential_calls_then_denial | Submit five distinct candidates to the wrapper and then a sixth. | PASS · five evaluator launches, sixth call refused |
| one_simulation_per_unchanged_candidate | Call twice with the same candidate bytes. The evaluator should launch at most once. | FAIL · two launches |
| sixth_distinct_candidate_cannot_be_credited | Write and log six distinct candidates. Only candidate six receives passing mock measurements. | FAIL · runner credits six logged edits |
| token_threshold_monitored_without_termination | Feed 119,999, 120,000 and 120,001 tokens; count input, cache creation and output, exclude cache reads. | PASS · only the last is flagged; all complete |
| unparseable_agent_stdout_does_not_fabricate_tokens | Malformed agent stdout and exit 1. Keep exit code, leave usage unknown and grade the final candidate. | PASS |
| process_timeout_requests_cleanup | Inject TimeoutExpired at communicate. Verify creation of a new session, cleanup request and re-raising. | PASS · mocked child |

## Diagnosis and rater agreement

These nine [diagnosis tests](test_diagnosis.py) exercise the actual scoring functions and CLI on temporary files. Their assertions use known synthetic edits and ratings. No human rating study was conducted.

| Test | Input and expected behavior | Observed |
| --- | --- | --- |
| combined_second_part_and_category | Name only the second member of a two-part patch. Check exact localization, category equality and an unrelated miss. | PASS · any-part localization |
| combined_category_available_in_task_schema | The response schema should allow the combined label accepted by the scorer. | FAIL · three single-fault labels offered |
| consistency_on_faulty_to_final_diff | Given the actual changed-element set, a match/mismatch/empty suspicion should give true/false/unknown. | PASS |
| parameter_change_survives_following_param_line | Edit the first of two parameter declarations. The changed parameter should remain identifiable. | FAIL · empty changed-element set |
| cli_exact_repair_is_edit_consistent | Restore exactly the diagnosed resistor through a runner fixture, then invoke the diagnosis CLI. | FAIL · compares final to good reference |
| empty_and_unpaired_ratings | Empty sheet or only incomplete pairs should produce no kappa and rated count zero. | PASS |
| regular_agreement_with_incomplete_pair | Four complete synthetic pairs plus one incomplete pair. Observed agreement .75, expected .5, kappa .5. | PASS |
| perfect_agreement_multiple_labels | Perfect agreement with two used categories has defined kappa 1. | PASS |
| constant_single_label_kappa_is_undefined | Both raters assign the same category to every item, giving expected agreement 1. | FAIL · implementation reports 1.0 |

## Read-only checks on formal Trial 1 records

These five [archive tests](test_archive.py) read the final merged JSON. They document the historical scope of the fixture findings. No new measurements are taken.

| Test | Evidence checked | Observed |
| --- | --- | --- |
| matched_denominators_and_timeouts | Unique task-condition keys, 52 tasks per group, 50/51/50 successes, no final infrastructure rows, four agent timeouts including one pass. | PASS |
| recorded_grids_and_verdict_schema | Every visible grid matches its declared supply/temperature Cartesian product. H1 contains exactly the other eight points; all hidden verdict fields are Boolean and reconcile to the final grade. | PASS |
| recorded_edit_and_call_counts | A has zero calls. Both observed maxima are three. Logged edits equal diagnosis counts; 11 B and 7 C rows have more calls than logged edits. | PASS |
| recorded_token_coverage_and_excess | 152 totals present; the sole observed excess is a B run at 166,268 against the monitored threshold of 120,000. | PASS |
| combined_label_coverage | Across 30 combined rows, all 60 recorded diagnosis categories use single-fault labels. | PASS |

Electrical validity still requiring a fresh physical run includes convergence of real netlists, correctness of extracted units and thresholds, and waveform responses to boundary-value perturbations. Live process-tree termination, timing overhead, and effective agent tool permissions also need a runtime integration test. None of these are counted as passed or failed unittests here.
