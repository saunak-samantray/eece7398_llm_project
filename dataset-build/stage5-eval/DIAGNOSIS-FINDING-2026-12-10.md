# The simulator does not help the agent find the fault. It helps it fix one it has already found.

Computed 2026-12-10 from data already collected. No new agent runs, no new spend.

Source: `trial2-complete-228-balanced.json` -- the 228 runs with the five cells the API
rate limiter destroyed re-run and folded in by `supersede.py`, so every measure below rests
on **228 of 228 graded, 76 tasks, fully paired 76**. Scored through the repository's own
`diagnosis.py score`, tested with `stats.py`'s own `mcnemar_exact`.
Sidecar: `trial2-complete-228-balanced-diagnosis.json`.

## Denominators

Both measures are now **76 / 76 / 76**. Diagnosis always was: every run writes to
`diagnosis.jsonl` BEFORE it edits anything, so the record survives a run that is later cut
off. Repair was 75 / 72 / 76 until the five rate-limited cells were re-run on 2026-12-10.

The PRIMARY score is the FIRST diagnosis of a run, written before any simulator feedback.

## Localisation: the three conditions are indistinguishable

Did the agent name a device or node that is actually part of the injected fault?

| condition | localised | rate |
|---|---|---|
| A, no simulator | 62/76 | 81.6% |
| B, raw values | 64/76 | 84.2% |
| C, pass/fail | 62/76 | 81.6% |

Paired exact McNemar over all 76 tasks:

| pair | difference | p |
|---|---|---|
| A vs B | +2.6 pp | 0.7744 |
| A vs C | **0.0 pp** | **1.0000** |
| B vs C | −2.6 pp | 0.6875 |

A and C localise **exactly the same number of tasks, 62 each**, and p = 1.0000. There is no
effect here to find.

Naming EVERY faulty part is also flat: A 56/76, B 56/76, C 53/76.
Stating the fault's category is flat too: A 51/76, B 58/76, C 54/76.

Allowing LATER diagnoses, written after the agent has simulated, barely moves it:
A 61 (unchanged), B 66 (+2), C 62 (unchanged). Measuring does not improve the diagnosis.

## Repair: the conditions are not indistinguishable

| condition | repaired | rate | bootstrap CI |
|---|---|---|---|
| A | 52/76 | 68.4% | 54.3 – 83.8% |
| B | 58/76 | 76.3% | 64.2 – 88.5% |
| C | 61/76 | 80.3% | 67.1 – 92.9% |

Paired on all 76 tasks: A vs C **−11.84 pp**, CI [−23.53, −2.22], **p = 0.0225**;
A vs B −7.89 pp, p = 0.0703; B vs C −3.95 pp, p = 0.4531.

## The mechanism: conversion, not detection

Of the runs that named the right part, how many went on to repair the circuit?

| condition | localised | of those, repaired | conversion | repaired without localising |
|---|---|---|---|---|
| A | 62 | 50 | **80.6%** | 2 of 14 |
| B | 64 | 57 | 89.1% | 1 of 12 |
| C | 62 | 58 | **93.5%** | 3 of 14 |

A and C each localise 62 tasks. A then fails to repair **12 of those 62**; C fails **4**.
Repairing a fault the agent never localised is rare everywhere (2, 1, 3 cases).

So the feedback is not working as a detector. It is working as a check on the edit:
the agent proposes the right place, writes a value or a connection that is wrong, and
only a simulator tells it so.

This also explains the parameter / structural split in the repair data. A deleted device
is localised and repaired in one step, and all three conditions score 14/14. A changed
width is localised easily and repaired wrongly without feedback, which is where A falls
to 57.7% against B's 76.0%.

## What is NOT claimed here

- **The right-fix / wrong-reason cross-tab is not reported.** "Right reason" requires
  diffing the agent's final netlist, and only 68 of the 228 workspaces are on this
  machine; the rest ran on teammates' machines. With `edit_consistent` null for 160 runs
  those counts track which workspaces survived, not which reasons were right. The numbers
  `diagnosis_tables.py` printed for that table are an artefact and must not be quoted.
  Collecting the three workspace archives would make it real.
- **The five re-run cells moved the result against the headline, and are reported anyway.**
  B repaired 1 of its 4, A repaired 0 of 1, so A fell from 69.3% to 68.4% and B from 79.2%
  to 76.3%. The decision to re-run and report whatever came back was written down before
  the runs started.
- **Equal localisation is partly structural.** The first diagnosis is written before any
  feedback arrives, so at that instant the three conditions have seen the same thing. The
  load-bearing result is not that the first diagnoses match; it is that the LATER ones
  still match (61 / 66 / 62) while the repair rates do not.
- Subtle tasks alone trend the other way (A 12/20, B 14/20, C 15/20) but n = 20.
- Trial 2, a full replication of all 76 tasks, is running. These numbers are trial 1 only.
