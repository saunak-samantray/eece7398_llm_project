# Trial 1 experimental validation

This directory contains Jingshu's three contributions to the EECE 7398 circuit-repair study and the materials for handing them over. The evidence supports **151 verified repairs in 156 final condition runs** under the corrected Trial 1 grading and feedback implementation. Start with the [team handoff](TEAM_HANDOFF.md) for the result and its scope. The [Chinese delivery review and complete file inventory](QA.zh-CN.md) records the reproduction checks.

## Contribution overview and file structure

| Location | Main deliverable | Evidence underneath |
| --- | --- | --- |
| [Independent results analysis](trial1-independent-analysis/REPORT.md) | Reconstructs the original, regraded and final verdict for each slot and compares conditions on the same tasks. | One analysis script, a report template, English and Chinese documents, seven CSV tables and two figures. |
| [Experimental validity audit](experimental-validity-audit/REPORT.md) | Traces exposed fault information, B/C feedback, task isolation and hidden-test validity against the Proposal. | Two scripts, five CSV evidence tables, English report and Chinese guide. |
| [Grader regression tests](grader-regression-tests/REPORT.md) | Exercises the evaluator-to-runner interface, budgets, diagnosis and agreement, and checks exposure in the formal archive. | Fixture support, four test modules, coverage matrix, captured execution log and two language guides. |
| [Human diagnosis evaluation](diagnosis-evaluation/PROTOCOL.md) | Coordinator protocol, independent rubric, two blind blank packets and ID-joined agreement calculation. | Thirty first diagnoses with injection evidence, separate packet order, empty response cells and a reproducible coordinator key. |
| [IEEE report text](ieee-final-report.tex) | Four LaTeX subsections for integration into the paper. | Results, Experimental Validity, Limitations and Grader Validation. |

## Key findings

- **Only four tasks distinguish conditions.** A (no simulator), B (raw feedback) and C (structured feedback) passed 50/52, 51/52 and 50/52. A and C failed on disjoint task sets. The call totals were 0/72/68, edit totals 62/70/72 and median seconds 130.65/226.92/194.11. Token and cost coverage was 51/52, 51/52 and 50/52. [Paired tasks](trial1-independent-analysis/tables/paired_tasks.csv) · [Resource coverage](trial1-independent-analysis/tables/resource_summary.csv)
- **Scoring and replacement changed different things.** An H3 threshold correction changed 22 verdicts on existing submissions. Replacing 79 limit-affected attempts added 71 net successes; six of those attempts were already passes after regrading. The three numerators were 58, 80 and 151. [Stage summary](trial1-independent-analysis/tables/stage_summary.csv) · [H3 rows](experimental-validity-audit/h3_regrade.csv)
- **A task label was available in all 52 titles.** Twenty-four netlists also named a deleted component. A quick-mode operating-point mismatch on one circuit suppressed the values in both replayed feedback interfaces; the remaining 41 tasks yielded 40 passes in each condition. The corrected known-inverse oracle passed all 52 held-out tasks. [Task-level evidence](experimental-validity-audit/task_leakage.csv) · [Feedback replay](experimental-validity-audit/circuit_feedback.csv) · [Controls](experimental-validity-audit/reference_controls.csv)
- **44 software tests reproduced 31 passes and 13 failures.** Nine implementation issues and one denominator-policy difference account for the 13 assertions. All five archive checks passed, including exact grid coverage and all four agent timeouts in the final denominator. [Coverage](grader-regression-tests/COVERAGE.md) · [Failure transcript](grader-regression-tests/execution-results.txt)

## Confirmed defects and recommended priorities

| Priority | Confirmed behavior | Recommended change and acceptance check |
| --- | --- | --- |
| Before collecting more feedback comparisons | On one 11-task circuit the quick evaluator emits `1.8_27` and the wrapper requests `1.89_27`. B/C also expose different precision, metric inventory and failure diagnostics in controlled fixtures. | Define a shared nominal key and status schema. Replay a known-good reference and failed, partial and near-limit cases for every circuit before freezing the interfaces. |
| Before accepting another result set | A missing candidate or absent evaluator result can trigger a `hidden_pass` schema error. A damaged diagnosis log can erase a completed electrical grade. A partial grid can verify. Infrastructure rows persist but drop from the evaluable denominator. | Use typed results with original causes, persist grades before diagnosis ingestion, require exact configured grid coverage and publish scheduled, evaluated and unresolved counts. |
| Before comparing costs or candidate budgets | A sixth candidate can be credited; identical candidate bytes can be simulated twice despite the sequential five-call cap. | Bind each accepted candidate and simulator call to an immutable ID and record how initial diagnostic calls count. Exercise the sixth-submission and duplicate-call tests. |
| Before reporting diagnosis accuracy | The combined label is missing from the response schema. The CLI uses the good reference as its edit baseline, and parameter diffs can lose earlier changes. Constant-label human sheets yield a spurious kappa of 1 in the frozen utility. | Use a common multi-label rubric, diff against the faulty candidate by parameter name and retain per-edit snapshots. Use the supplied independent scorer for undefined kappa. |
| Before claiming unaided discovery or independent electrical validation | Fault clues are exposed, hidden predicates share the visible simulation deck, and H2/H3 log ordering can choose a different supply from declared nominal. | Blind title and deletion cues in a new version, bind probes to explicit points and validate an independently reviewed deck with positive and negative controls. |

**How to interpret the 13 failed assertions.** The suite deliberately retains all 13 failures as evidence. Twelve assertions expose nine implementation defects. One exposes a reporting-policy difference over whether infrastructure failures belong in the denominator. These failures alone do not invalidate the historical Trial 1 result. All 156 final runs had complete recorded grading grids, none was marked as an infrastructure failure, and all four agent timeouts remained in the denominator. Recomputing the archived verdicts gave 151/156 under the recorded rules. The archive cannot establish how the defects affected unrecorded intermediate actions. [Regression matrix](grader-regression-tests/COVERAGE.md) · [Archive checks](grader-regression-tests/test_archive.py)

## Experimental limitations and remaining work

The archive contains one run per task and condition on six shared circuits. Forty-eight tasks pass under all three conditions. Neither equivalence nor a causal ranking follows from this design. Timeout usage is missing, 79 attempts were selectively replaced, and the archive lacks full per-call transcripts, complete candidate histories and proof of effective historical operating-system isolation. Mock regressions and archived control replays supply no fresh electrical measurements.

Two human raters still need to rate explanations independently; preserve their pre-adjudication responses to calculate agreement. The coordinator can distribute [R1](diagnosis-evaluation/blank/R1.csv), [R2](diagnosis-evaluation/blank/R2.csv) and the [rubric](diagnosis-evaluation/RUBRIC.md) separately. The team can integrate the IEEE paragraphs, replace stale manuscript placeholders, and compile the complete manuscript. Any corrected apparatus or new trials should have a new version and a paired validation plan. The frozen Trial 1 record remains the basis of this delivery.

## Reproduction commands

Use a checkout of revision `0b687071c2b872629fd4bbc468d0f462ceb6ca77`. If using the delivery ZIP, extract it at the checkout root so the scripts are under `contributions/jingshu/`. They read the repository's frozen inputs in place, including `dataset-build/`, `dataset-release/` and `audit/results/work-circuits/`. The ZIP contains the contribution files only. Use a writable temporary directory for fixtures and a writable contribution directory for regenerated outputs.

| Workflow | Python environment used in QA |
| --- | --- |
| Results analysis and figures | Linux x86-64, CPython 3.14.10, Matplotlib 3.11.2 with its existing dependencies. The script selects the headless Agg backend. |
| Validity audit | The same Python environment with NumPy 2.5.4. Some circuit evaluator modules import NumPy when loaded for archive replay. |
| Regression suite and diagnosis packets | Python standard library and the project files in the checkout. The suite uses `unittest` and mocks. |

These are tested versions. The following commands check the current interpreter and imports without installing anything. If the default Matplotlib cache is read-only, set `MPLCONFIGDIR` to a writable temporary directory.

```bash
git rev-parse HEAD
python3 -B -c "import platform; print(platform.python_implementation(), platform.python_version(), platform.system(), platform.machine())"
python3 -B -c "import matplotlib, numpy; print('Matplotlib', matplotlib.__version__, 'NumPy', numpy.__version__)"
```

Run the following commands separately from the repository root. The first two regenerate contribution outputs in place. The regression command intentionally returns a nonzero status on the audited revision. These workflows run locally with archived data and mocks and require no agent, simulator or PDK.

```bash
python3 -B contributions/jingshu/trial1-independent-analysis/analyze.py
python3 -B contributions/jingshu/experimental-validity-audit/audit.py
python3 -B -m unittest discover -v -s contributions/jingshu/grader-regression-tests
python3 -B -m unittest discover -v -s contributions/jingshu/grader-regression-tests -p 'test_archive.py'
```

Expected outcomes are 156 matched slots and 151 final successes, 52 tasks and one quick-key mismatch in six replays, 44 tests with exit 1, and five archive checks with exit 0. To check the blank packets, run:

```bash
python3 -B contributions/jingshu/diagnosis-evaluation/evaluate.py score contributions/jingshu/diagnosis-evaluation/blank/R1.csv contributions/jingshu/diagnosis-evaluation/blank/R2.csv
```

This returns 30 assigned, zero paired and an undefined kappa. Follow the [coordinator protocol](diagnosis-evaluation/PROTOCOL.md) for completed returns.

## Git handoff

In this development checkout, the fetch and push URLs for `origin` point to the local T9 source snapshot. Its own configured origin identifies `saunak-samantray/eece7398_llm_project` on GitHub. The checked-out branch is `jingshu/experimental-validation` with no upstream. Local HEAD, local main and cached origin/main resolved to the same audited commit. These are local observations; live GitHub access, permissions and the current remote tip were not tested.

**Proposed only.** Once the team confirms this is the intended repository, the simplest connection is a second remote named `github`. This preserves the T9 snapshot and main's existing tracking configuration. The following commands are for a later authorized connection; none was executed during QA.

```bash
git remote add github https://github.com/saunak-samantray/eece7398_llm_project.git
git ls-remote --symref github HEAD
git fetch github
git rev-list --left-right --count HEAD...github/main
```

Use the default branch reported by GitHub if its name differs. Inspect divergence before deciding on any integration or publication.
