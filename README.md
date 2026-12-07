# Circuit Debugging and Repair with LLM Agents

EECE 7398 final project, Topic 3. Part 1 (benchmark construction) plus Part 2 Option A
(evaluating frontier LLM agents).

**Research question.** Does giving an agent simulator feedback — and the *format* of that
feedback — change how often it produces a *verified* circuit repair, as opposed to a netlist
that merely parses and runs?

## What is here

| Path | What it holds |
|---|---|
| `dataset-build/stage4-faults/references/` | the 10 verified reference circuits |
| `dataset-build/stage4-faults/instances/*/instances.json` | **the dataset** — every candidate, kept or rejected |
| `dataset-build/stage4-faults/DATASET-MANIFEST.json` | per-circuit checksums and totals |
| `dataset-build/stage4-faults/DATASET-ANALYSIS.md` | Part 1 deliverable 3 |
| `dataset-build/stage4-faults/generate.py` | fault generator (rule-based + seeded fuzzer) |
| `dataset-build/patches.py` | reversible, hash-checked patch engine |
| `dataset-build/stage5-eval/` | agent harness: task builder, grader, hidden tests, runner |
| `audit/` | independent audit of this project against its own proposal |
| `dataset-build/stage1-screen/` … `stage3-*/` | how circuits were screened and qualified |

## Sharing the dataset

`dataset-release/` is a self-contained, shareable copy: every circuit explained in prose and
drawn as a schematic, every fault documented with its exact diff and redrawn with the break
marked. It needs no simulator and no PDK to read, and carries `verify.py`, which re-applies all
84 patches in pure Python to prove the contents are intact.

Each fault page also explains **why** that edit breaks that circuit, assembled from the device's
role, the kind of edit the diff found, and the measured outcome — so nothing in it is written per
instance except the numbers.

Three checkers keep all of that honest, and the build fails if any of them does:

| checker | what it proves |
|---|---|
| `schematic-build/check.py` | each finished drawing matches its netlist device for device and net for net |
| `schematic-build/check_text.py` | every device named in prose exists; the structural claims hold (242 checks) |
| `schematic-build/check_roles.py` | every touched device has a role, and the role's predicted specs are compared with the specs that actually failed (376 checks) |

```bash
cd dataset-release && python3 verify.py
```

Built by `release-build/build.py` from the frozen dataset. `release-build/BUILD-PROMPT.md` and
`schematic-build/SCHEMATIC-PROMPT.md` are the specifications it was built to.

## The dataset

10 circuits, 780 verified fault instances. The first 84 were frozen on
28 November; the subtlety, three-fault and December widening passes brought it to
780, and all of them are in `dataset-release/`. There is one dataset: the cohorts
sit in separate files on disk because each records a different generation run, not because they
are different datasets.

| | |
|---|---|
| Families | two-stage op-amp, multi-stage amplifier, active filter, bias reference, voltage reference |
| Categories | 116 structural, 87 parameter, 69 combined, 508 connectivity |
| Methods | 16 generation methods; largest are mirror 183 (71%), port_order 149 (79%), short 64 (90%), rail 56 (79%). Full table in `DATASET-MANIFEST.json`. |
| Difficulty | 366 easy, 232 medium, 182 hard |
| Fault count | 711 single-fault, 33 double-fault, 36 triple-fault |

There is no development / held-out split in the released dataset. The 10 circuits were assigned
to one or the other while the benchmark was being built, and the build record keeps that, but no
released instance carries a split label and results are reported over all 780.

Every retained instance: starts from a reference that passes all nine supply/temperature
points, measurably fails at least one visible spec after mutation, and reverses to a
byte-identical copy of the reference. Combined faults are hash-chained patch pairs and
reverse the same way. Rejected candidates are kept with their reasons. Independently
re-verified by `audit/verify_dataset.py`: 780/780 reversible, 0
problems — which `dataset-release/verify.py` reproduces independently by a different code path.

## Prerequisites

These are **not** in the repository and must be installed first.

Run `./setup.sh check` to see what is missing on a fresh machine, `./setup.sh ngspice`
to build the simulator, and `./setup.sh verify` to prove the result by simulating a
reference circuit over its full nine-point grid.

1. **ngspice 45.2**, built to `tools/ngspice-45.2/bin/ngspice`.
   The evaluators look for exactly that path, walking up from their own location.
2. **SKY130 PDK**, two variants:
   - pinned open_pdks `54435919` at `tools/pdk-sganalog-54435919`
   - LOADBench's continuous (unbinned) models at `dataset-build/loadbench/reduced_pdk`
3. **Python 3.12** with `numpy`.
4. **Claude Code CLI** on `PATH`, for the Part 2 experiment only.

A `.spiceinit` providing `ngbehavior=hsa`, `skywaterpdk` and `option sparse` must be in
effect. `ng_nomodcheck` is deliberately **not** set: model-binning errors must surface, not
be silently tolerated.

## Running it

Verify one reference and generate its faults:

```bash
cd dataset-build/stage4-faults && python3 generate.py lb_opamp_1_1 --fuzz 6
```

The generator refuses to emit anything if the reference does not pass all nine points first.

Re-freeze the manifest and difficulty labels:

```bash
cd dataset-build/stage4-faults && python3 freeze.py
```

Audit the whole project against the proposal:

```bash
cd audit && python3 verify_circuits.py
```

## Evaluation protocol (Part 2A)

Three conditions over an identical task set and an identical budget of five candidate
netlists per task. Only simulator access differs.

| Condition | Simulator |
|---|---|
| A | none; zero calls |
| B | `simulate.py`, raw ngspice output, ≤1 per candidate |
| C | `simulate.py`, same measurements as structured pass/fail with deviations |

The agent sees the faulty netlist, the visible specs, and the edit rules. It never sees the
reference, the patch, the testbench, the evaluator, the grader, or the hidden tests —
`task_builder.leak_check` asserts this on every workspace it builds, including that the
pre-fault line never appears as a line in any file the agent can read.

Grading re-simulates a clean copy outside the agent's workspace. Verified repair requires
legal + every visible spec + every hidden test.

## The subtlety extension

Trial 1 put all three conditions at the ceiling, and the explanation is that the damage was
visible by reading: every fault in the original 84 is a 4–10x scaling, a deletion, a type swap or
a rewiring. 69 instances were added on 2 December to test that explanation.

| | |
|---|---|
| **45 subtle** | gentle 1.5x scalings only. For a chain, every part is simulated alone first and must pass every visible spec, so no single line reads as wrong. No edit touches a value another part shared, so none breaks a matched pair. |
| **24 three-fault** | blatant damage, three faults at once, so "number of faults" is not confounded with subtlety |

Built by `stage4-faults/subtle.py` and `stage4-faults/combine.py`. Every one was oracle-verified
before being scored: the exact inverse patch verified 69/69, the unchanged netlist 0/69.

These **are** in `dataset-release/`. An earlier version of this file said they were not;
that was true only in the days between building them and the release rebuild.

## Honest status

**Part 1 is complete and frozen. Part 2 has been run once, and its result is a ceiling.**
What is still missing or wrong is recorded in `audit/` rather than left for a reader to discover:

- **Trial 1 is complete: 52 held-out instances x 3 conditions = 156 runs.** Verified repairs:
  A 50/52, B 51/52, C 50/52. One task apart across three conditions, which is noise. Zero
  infrastructure failures, zero specification-overfitting cases.
- **A defect in the agent-facing feedback affected 22 of those 156 rows.** On three circuits the
  wrapper requested a measurement key the evaluator never emitted, so conditions B and C returned
  nothing and were effectively condition A. Dropping those rows leaves A 50/52, B 40/41, C 40/41 —
  still a ceiling, so the headline survives. Found by an independent audit, not by us. The fix is
  open as PR #3 and has been verified on hardware; `stage5-eval/oracle-check-2026-12-04/` is the
  evidence — all 97 held-out and extension tasks, perfect repairer 97/97, do-nothing 0/97, zero
  infrastructure errors. It is **not merged**.
- **The task tells the agent to find "the fault", singular**, while 53 of the 69 new instances
  carry two or three. The category list it is shown has no word for a combined fault. Both are
  fixed in PR #3 and in the decisions draft; neither is merged.
- **The subtlety experiment has not produced a usable result.** A run was started on 2 December
  and stopped on an account limit after 60 rows; 27 of those sit on the circuit with the broken
  feedback. It needs restarting once the fixes land.
- **Task titles and netlist comments leak the fault.** 129 of 153 instance names disclose the
  kind of damage, and 55 instances carry a literal `* removed <component>` comment. This partly
  explains the ceiling.
- **The pilot also hit a ceiling: 4/4 verified in every condition.** See `stage5-eval/BUDGET.md`.
- Budgets are measured, not guessed: 900 s hard cap, 120,000-token monitored threshold,
  frozen in `agents.py` from the pilot.
- Diagnosis explanation validity needs two human raters; only the automatic scores
  (localization, category, diagnosis-edit consistency) and the Cohen's kappa calculation
  are in code.
- Hidden tests H2/H3 (offset, supply current) only apply to the five LOADBench op-amps;
  the other five circuits are covered by nine-point corner compliance alone, and report
  `not_applicable` rather than a silent pass.
- "Hidden suite frozen before any agent run" cannot be evidenced for the period before
  version control existed. It is provable from the first commit onward.
- No process-corner (ss/ff/sf/fs) or Monte Carlo verification.
- No IEEE-format report yet.

## Reproducibility caveats

All ten circuits were regenerated with the current generator, so the dataset matches the
shipped code. Two different SKY130 PDKs are used across the dataset, and neither they nor
ngspice are in this repository — both must be built or fetched first. Claude Code is a proprietary, versioned dependency; its
behaviour is not guaranteed stable across releases, and no credentials are distributed with
this repository.

## Licences

Reference circuits carry their upstream licences, recorded per circuit in the `provenance`
field of each `instances.json`: LOADBench (CC-BY-4.0), AnalogGym / Open-Source Analog
Circuit Sizing Benchmark Suite (BSD-3-Clause). Project-authored circuits are the team's own.
