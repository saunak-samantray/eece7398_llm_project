# Self-audit specification

**Written 2026-12-03, before the audit was run.** Fixing the method before seeing the results is
the point: an audit designed after the fact tends to check what it expects to pass.

## Why this exists

A teammate's independent audit found a defect in the agent feedback path that I had not caught,
on a circuit I had been reporting results from. That is evidence my own checking was not good
enough, so this audit treats my claims as the primary suspect rather than a baseline.

I have also made at least four mistakes in this project that reached the user before I caught
them. Each one shares a shape: a number stated from memory or from a hard-coded string instead of
measured, or a result reported before its confound was checked. The audit is built around that
shape.

## Rules

1. **Every claim is guilty until measured.** No number enters the report because it appeared in an
   earlier message, a commit message, a slide or a document. It is recomputed from primary data —
   the JSON on disk, the files in the repository, the live remote — or it is recorded as unverified.
2. **Primary data only.** `instances.json` and the result JSONL files are primary. `DATASET-ANALYSIS.md`,
   `README.md`, any deck and any of my own prose are not: they are claims to be checked.
3. **A check that cannot fail is not a check.** For each item, state what result would have counted
   as a failure. If nothing could have, the item is dropped.
4. **Separate "wrong" from "unverified".** A claim I cannot test here is recorded as unverified,
   not quietly asserted and not silently dropped.
5. **Report every discrepancy**, including ones that make my work look worse, and including ones
   that are trivial. Trivial errors are evidence about the process that produced them.
6. **Other people's findings get reproduced, not cited.** A teammate's conclusion is a hypothesis
   until this audit derives it independently from the same primary data.
7. **Count the misses.** The audit ends with what it did *not* cover, so the next person knows the
   boundary.

## Sections

### A — The claims ledger

Collect every quantitative claim I have made to the user in this project and recompute it.
At minimum: circuit count, instance counts by split and category, rejection counts, trial 1 scores
per condition, costs, token medians, oracle results, the subtle generation yields, the symmetry-tell
counts, the repository commit and file counts, and the partial results of the run in progress.

For each: the claim, the measured value, and a verdict of `confirmed`, `corrected` or `unverified`.

### B — Dataset integrity

- Every retained instance's patch applies to the reference and reverses to a byte-identical copy,
  checked by SHA-256, for all three instance files (`instances.json`, `combined3-instances.json`,
  `subtle-instances.json`).
- Every instance's stored `case` directory exists and its files match what the patch produces.
- The development / held-out split obeys the ancestry rule: no held-out circuit shares a design
  ancestor with a development circuit.
- Every subtle chain part is recorded as harmless alone, and the recorded `symmetry_tell` is
  recomputed from the reference rather than trusted.

### C — Harness correctness

- The nominal feedback key the wrapper requests versus the key each evaluator emits, for all ten
  circuits, decided by running the evaluator rather than by reading it.
- Whether the grader's verdict can be reconstructed from the stored measurements for every row of
  trial 1, independently of the stored verdict.
- What the agent's workspace discloses: the title, the task text, and any comment in the netlist
  that names the injected fault. Counted per instance, not sampled.
- Whether the leak check would catch a reference, patch or evaluator placed in a workspace.

### D — Experiment validity

- Which rows of each run are measurements and which are artefacts of the harness or the account.
- For every condition comparison I have reported, whether it is confounded by circuit, by the
  feedback defect, or by unbalanced coverage; state the confound or state that there is none.
- The usable evidence that remains after exclusions, stated as a count, not a rate.

### E — The teammates' findings, reproduced

Independently derive, from primary data: the nominal-key mismatch and its circuit list; the task
title disclosure counts; the deletion-marker counts; and trial 1's per-condition totals as their
analysis reports them. Agree or disagree with a number, not a sentiment.

### F — Repository and publication state

Working tree, local and remote hashes, what is tracked that should not be, what is ignored that
should not be, and whether anything published carries personal paths or secrets.

## Output

`audit/SELF-AUDIT-2026-12-03.md`. Findings first, method second, and the uncovered boundary last.
Every row carries its evidence. The report is committed whatever it says.
