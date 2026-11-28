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

## The dataset

10 circuits, 65 verified fault instances.

| | |
|---|---|
| Families | two-stage op-amp, multi-stage amplifier, active filter, bias/voltage reference |
| Split | 6 designs development / 4 held-out; 37 / 28 instances |
| Categories | 29 structural, 22 parameter, 14 connectivity |
| Methods | 30 rule-based (81% accepted), 35 fuzzed (55% accepted) |
| Difficulty | 31 easy, 17 medium, 17 hard |

Every retained instance: starts from a reference that passes all nine supply/temperature
points, measurably fails at least one visible spec after mutation, and reverses to a
byte-identical copy of the reference. Rejected candidates are kept with their reasons.

## Prerequisites

These are **not** in the repository and must be installed first.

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

## Honest status

**Part 1 is complete and frozen.** Part 2 is not run. What is missing is recorded in
`audit/` rather than left for a reader to discover:

- Diagnosis scoring (proposal III.C) is not implemented.
- Results are not aggregated by family, category, method or difficulty.
- Runs do not log model id, version, prompts, tokens, cost or elapsed time.
- The harness is bound to one circuit; held-out instances cannot be run yet.
- Four of ten circuits do not regenerate byte-identically under the current generator,
  because the generator was fixed after they were built.
- No combined (multi-) faults.
- No process-corner or Monte Carlo verification.

## Reproducibility caveats

The dataset is reproducible only for the six circuits noted above. Two different SKY130
PDKs are used across the dataset. Claude Code is a proprietary, versioned dependency; its
behaviour is not guaranteed stable across releases, and no credentials are distributed with
this repository.

## Licences

Reference circuits carry their upstream licences, recorded per circuit in the `provenance`
field of each `instances.json`: LOADBench (CC-BY-4.0), AnalogGym / Open-Source Analog
Circuit Sizing Benchmark Suite (BSD-3-Clause). Project-authored circuits are the team's own.
