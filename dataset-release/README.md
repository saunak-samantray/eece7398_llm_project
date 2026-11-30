# Circuit debugging dataset

**10 analog circuits, 84 verified fault instances.** Frozen 2026-11-28.

Every instance is a working circuit with one or two deliberate faults injected into its SPICE netlist. Each fault is recorded as a reversible, hash-checked patch, so the broken circuit can always be turned back into the working one byte-for-byte. The dataset exists to test whether an automated agent can find and repair such faults.

## What is in here

| path | what it is |
|---|---|
| `CIRCUITS.md` | the ten circuits, what each one is and what it must achieve |
| `HOW-FAULTS-ARE-MADE.md` | every fault operator, how targets are chosen, and the full combinatorics |
| `circuits/<id>/` | one folder per circuit: reference netlist, images, and all its faults |
| `circuits/<id>/faults/<name>/` | one folder per fault: patch, diff, broken file, images |
| `dataset.json` | every instance, machine-readable |
| `verify.py` | checks the whole release with pure Python — no simulator needed |

## Check it yourself

```bash
python3 verify.py
```

It re-applies all 84 patches to the references shipped here, confirms both SHA-256 hashes, reverses each one and confirms the reference comes back identical.

## The numbers

| | |
|---|---|
| circuits | 10 |
| fault instances | 84 |
| split | 51 development / 33 held-out |
| by category | combined 16, connectivity 15, parameter 23, structural 30 |
| by how it was made | combined 16, fuzzed 38, rule_based 30 |
| by difficulty | easy 42, hard 19, medium 23 |
| single / double fault | 68 / 16 |

## How each fault was accepted

A candidate is kept only if all four hold:

1. the **reference passes every spec at all nine** supply/temperature points — otherwise generation aborts before any fault is injected;
2. the faulty netlist still **simulates**, but measurably **fails at least one spec** — a circuit that merely refuses to converge is not a useful debugging task;
3. reversing the patch **restores the reference byte-for-byte** and it passes again;
4. the instance is **distinct** from everything already kept.

84 of 131 candidates survived. Rejections are kept with their reasons rather than thrown away: 26 does not simulate, 4 duplicate, 17 still passes every spec.

## Reading an image

Circuit pictures are **connectivity graphs rendered from the netlist** — boxes are devices, ellipses are nets, edge labels are terminal roles (D/G/S/B), supplies sit at the top and ground at the bottom. They are not hand-drawn schematics; this project has no schematic source, and presenting a generated layout as one would misrepresent it.

Response plots are built from simulation output captured when the dataset was generated. Nothing was re-simulated to make this release, so every curve matches the frozen data.

## Licences

Circuit provenance is recorded per circuit in `circuits/<id>/README.md`. LOADBench designs are CC-BY-4.0 (doi 10.5281/zenodo.21759759); four circuits (`filter_F1`, `filter_F2`, `bias_B1`, `ref_R1`) are project-authored with limits derived from design equations. Two different SKY130 PDKs are used across the set and each circuit names which.
