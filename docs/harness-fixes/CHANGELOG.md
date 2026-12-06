# Stage 5 harness changes for tasks 4–6

2026-12-03 · Working tree based on PR #1 merge commit `d06dc5e`. The original contribution commit is `834ad91`. The separate integration replay used the scorer at `9ed59cc`.

## Nominal feedback

Stage 5 now selects the middle supply listed in the circuit specification at 27 °C. The protected single-point entry point checks that the selected pair exists in the frozen evaluator's full grid and invokes its existing `run_point` implementation. The grader's nominal key and the feedback key come from the same circuit object. The frozen evaluator CLI remains available for reproducing historical runs.

For `lb_opamp_47_9`, feedback now measures 1.89 V at 27 °C. Its legacy quick command measured 1.8 V while the wrapper looked up 1.89 V. Circuits such as `lb_opamp_43_9` still measure at 1.8 V. B and C print the same public metric names, units, point, simulation status and numeric values. C adds limits, deviations and verdicts. Both expose missing and non-finite measurements as unavailable. A missing point or a failed simulation returns a nonzero status. Failed simulations can display partial readings without a passing verdict.

## Agent inputs and scoring

- Each title uses a 128-bit prefix of the SHA-256 digest of the two public netlists, separated by a zero byte. The title is identical across conditions for the same inputs. The actual agent working directory has an independently generated temporary name. After the agent exits, the runner archives the workspace under the original private run key, including the trial suffix where applicable.
- The builder removes the generated full-line SPICE deletion annotation from the agent copy. Ordinary design comments, continuation cards, model names, sizing and connectivity are preserved. Missing gitignored case directories can be reconstructed from the reference with the existing hash-checked forward patch. Inverse-patch consumers verify the public candidate and reverse the original protected bytes.
- All three conditions receive the same diagnosis categories, `connectivity|structural|parameter|combined`. The task-specific answer remains in the protected instance and run record. The public simulator metadata identifies the circuit, nominal point and common feedback program. This change addresses disclosure through routine agent inputs. Filesystem access outside the workspace still depends on the execution environment.

## Verification

| Code under test | Original suite, passed / failed | New suite, passed / failed |
|---|---:|---:|
| Audited code at `0b68707` | 31 / 13 | — |
| Pratosh at `9ed59cc` | 34 / 10 | — |
| Current working tree on `d06dc5e` | 32 / 12 | 6 / 0 |
| Current changes with Pratosh's scorer in an isolated source copy | 35 / 9 | 6 / 0 |

All 44 test IDs from `834ad91` were exercised in each comparison. The combined-schema assertion changed from fail to pass on both scorer bases. No prior pass regressed. The new suite built 459 workspaces for the 153 retained instances, compared both netlists against independent starting inputs, and replayed archived ngspice output for both feedback conditions on all ten circuits. In the replay the evaluator generated each nominal deck and parsed the archived log and AC output. No fresh electrical simulation ran. A synthetic agent and grade exercised the live-to-archive path and the diagnosis CLI on a combined fault.

The nine remaining integrated failures concern candidate and call limits (2), diagnosis-log handling (2), incomplete measurement grids (1), missing inputs or evaluator output (3), and the scheduled-run denominator (1). Real Oracle Check and budget/grader changes are subsequent work.

## Final integration QA • 2026-12-03

- Made accepted broker submissions and diagnoses transactional and reconstructed the scorer workspace after closing the ledger. A refused over-budget simulation leaves the remaining edit allowance intact.
- Used the protected circuit specification for B/C feedback and checked evaluator exit status, point status and duplicate JSON keys. Captured failed feedback details privately. Tightened hidden numeric-token parsing and kept leak checks active under optimized Python.
- Tracked unknown token usage, authentication failures and process-group cleanup explicitly. Added final regression coverage for budget fairness, restricted tool reads, malformed measurements and both deterministic oracle selections.
