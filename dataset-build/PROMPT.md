# Execution prompt: build the Part 1 circuit-debugging dataset

Use this as the standing brief for each work session. Complete one stage at a time and stop at each gate for review. Read `dataset-build/RESEARCH.md` first.

## Goal

Produce the Part 1 deliverables of EECE 7398 Topic 3: (1) a documented debugging dataset of verified reference circuits and reversibly faulted variants with a development/held-out split, (2) runnable generation and verification pipelines with evidence, (3) a dataset analysis. Target 10–12 non-trivial analog circuits (transistor-level, multi-stage or feedback, several coupled specs), about 3 rule-based and 2–3 fuzzed verified faults each.

## Fixed rules (do not relax)

1. No fault is generated for a circuit until its reference passes qualification (Stage 3).
2. A simulator exit code is never evidence of electrical correctness. Qualification needs numeric specs, margins, and corner checks.
3. Never invent source specifications. Label each limit as `source-stated`, `derived-from-source`, or `project-defined` with justification.
4. Never mutate stimuli, supplies, loads, models, ports, testbenches or grader files. Faults go only in the DUT subcircuit.
5. Run experiments in copies. Preserve all logs, rejected candidates, seeds and hashes. Pin simulator and PDK versions, record SHA-256 of every input.
6. Keep agent-visible material separate from references, patches and hidden tests. Hidden tests are written by a different team member and are out of scope here; leave an interface for them.
7. Record license and upstream revision for every circuit. Flag non-commercial or unknown licenses.
8. Report failures and gaps plainly. Do not claim coverage that was not measured.

## Environment

Primary simulator: project-local ngspice 45.2 (`tools/ngspice-45.2`) with the pinned SKY130 tree (`tools/pdk-sganalog-54435919`); settings `ngbehavior=hsa`, `skywaterpdk`, KLU, no `ng_nomodcheck`. System ngspice 42 is for quick screening only, never for qualification numbers. Python 3.12, run with `-I` on untrusted inputs.

## Stages and gates

**Stage 1 — Screening (started).** Run all candidates at default points in copies and tabulate exit, metrics, warnings. Output: `dataset-build/stage1-screen/screen-results.json`. Gate: shortlist of at least 14 circuits that simulate and show finite metrics.

**Stage 2 — Selection.** Apply the criteria in RESEARCH.md section 4. Output `selection.json` with, per circuit: id, family, source, revision, license, DUT boundary, ancestry group, split (development about one-third, held-out about two-thirds), and reason. Gate: user approves the 10–12 circuits and the split.

**Stage 3 — Reference qualification.** For each selected circuit define the visible spec table (metric, analysis, limit, provenance label), the stimulus and load, and run nominal plus 3 supply by 3 temperature points under ngspice 45.2. Require margin (state it) and zero unexplained warnings. Replace or drop circuits that fail. Output `references/<id>/` with netlist, testbench, spec JSON, run log, hashes, and a `qualification.json`. Gate: each retained circuit has `qualified: true` with evidence.

**Stage 4 — Fault engine.** Extend `repair-dataset-tools/patches.py` into a seeded, component-aware generator: connectivity (pin swap, rewire to another net), structural (remove, replace device type), parameter (scale W, L, m, R, C, bias current, outside the spec-tolerant range). Fuzzer: random targets and log-uniform scaling, then stacks of 1–3 mutations after single faults are validated. DUT-only target scoping, syntax/semantic validation, patch JSON with whole-file hash and inverse. Tests: reversibility and boundary protection.

**Stage 5 — Instance verification.** For each candidate fault: reference passes, faulted netlist simulates (reject parse and non-convergence and record the reason), at least one spec measurably fails, reverse patch restores a pass at all conditions, and the failure signature is distinct from instances already kept. Store every instance record fields listed in the proposal (id, provenance, family, netlists, fault category and count, generation method, affected elements and nodes, component count, seed, patch, specs, test settings, outcomes). Report yield at each filter stage.

**Stage 6 — Split and analysis.** Freeze the ancestry-aware split, write dataset statistics (coverage by family, fault category, generation method, difficulty), solvability notes, limitations, and an explanation of how the split avoids overlap. Add a README with reproduction commands. Gate: dataset frozen with checksums.

## Output conventions

Everything under `dataset-build/`, one folder per stage, each with a short README stating what was run, versions, and what is not claimed. Never overwrite earlier evidence; use dated subfolders.

## Decisions pending from the user

Dataset size from the instructor; whether LDOs may count as the bias/reference family; whether non-commercial AMPICBench circuits may be used; whether to download part of LOADBench (large); how many circuits per family; who writes the hidden tests (a different team member from the spec author).
