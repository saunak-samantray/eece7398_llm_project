# Circuit debugging dataset

**10 analog circuits, 780 verified fault instances.** Frozen 2026-11-28.

Every instance is a working circuit with one or two deliberate faults injected into its SPICE netlist. Each fault is recorded as a reversible, hash-checked patch, so the broken circuit can always be turned back into the working one byte-for-byte. The dataset exists to test whether an automated agent can find and repair such faults.

## What is in here

| path | what it is |
|---|---|
| `CIRCUITS.md` | the ten circuits, what each one is and what it must achieve |
| `HOW-FAULTS-ARE-MADE.md` | every fault operator, how targets are chosen, and the full combinatorics |
| `circuits/<id>/` | one folder per circuit: reference netlist, images, and all its faults |
| `circuits/<id>/faults/<name>/` | one folder per fault: patch, diff, broken file, images |
| `LICENSE` | how you may use this dataset (CC BY 4.0 for the project's own work) |
| `NOTICE.md` | third-party notices you must keep if you pass this dataset on |
| `dataset.json` | every instance, machine-readable |
| `verify.py` | checks the whole release with pure Python — no simulator needed |

A fault folder holds the patch, the exact diff, the broken file, three images and a page that explains what the device did, what the edit did to it, and what was measured.

## Check it yourself

```bash
python3 verify.py
```

It re-applies all 780 patches to the references shipped here, confirms both SHA-256 hashes, reverses each one and confirms the reference comes back identical.

## The numbers

| | |
|---|---|
| circuits | 10 |
| fault instances | 780 |
| by category | combined 69, connectivity 508, parameter 87, structural 116 |
| by how it was made | combined 16, combined_3 24, family 17, flavour 38, fuzzed 38, gate 41, mirror 183, mismatch 4, polarity 31, port_order 149, rail 56, rule_based 30, short 64, subtle_chain 29, subtle_single 16, value_shape 44 |
| by difficulty | easy 366, hard 182, medium 232 |
| single / double fault | 711 / 33 |

## How each fault was accepted

A candidate is kept only if all four hold:

1. the **reference passes every spec at all nine** supply/temperature points — otherwise generation aborts before any fault is injected;
2. the faulty netlist still **simulates**, but measurably **fails at least one spec** — a circuit that merely refuses to converge is not a useful debugging task;
3. reversing the patch **restores the reference byte-for-byte** and it passes again;
4. the instance is **distinct** from everything already kept.

780 of 1207 candidates survived. Rejections are kept with their reasons rather than thrown away: 107 does not simulate, 15 duplicate, 305 still passes every spec.

## Why each fault breaks what it breaks

Every fault page carries a **Why this breaks the circuit** section. It is assembled from three pieces, and each piece is checked on its own:

1. the **job the device holds** in its circuit — the tail current source, the diode side of the mirror load, the loss resistor that sets Q — written once per device and checked against the netlist;
2. the **kind of edit**, taken from diffing the faulty netlist against the reference, not from the patch text;
3. the **measurement**, read from the frozen record: which specs failed, by how much, and at how many of the nine supply/temperature points.

The sentence joining the first two is a general statement about that role under that kind of edit, so it is true of every instance that combines them. Nothing in it was written for one instance, and nothing between the mechanism and the measurement is asserted. Where a fault stacks two edits, the page says plainly that the measurement is of the pair and does not attribute halves of it.

As a test of those role claims, each is also tagged with the specs it should most directly move, and that tag is compared with what actually failed. All 75 top-level instances fail at least one spec the role predicts, and 50 of them fail only specs the role predicts. The tags are broad — they name 82% of a circuit's specs on average — so the first number is a weak result and the second is the one worth reading.

## Reading an image

Each circuit is drawn two ways, and each fault is drawn the same two ways again with the break marked.

**The schematic** uses standard symbols: a supply rail along the top, ground along the bottom, PMOS devices above and NMOS below, signal running left to right. Rounded tags are named nets — two tags with the same name are the same wire, which is what keeps a twenty-four-transistor amplifier free of crossing lines. Device labels carry W/L in micrometres and the multiplier.

Only the *placement* of devices in those schematics was chosen by hand. Every pin, every net and every wire is read out of the netlist when the image is built, and a checker then reads the finished drawing back and refuses it unless it matches: same devices, same nets on the same terminals, and no piece of a net left drawn joined to nothing. The schematics are therefore as trustworthy as the netlists.

Every schematic is SVG, so it is vector: open it on its own and it stays sharp at any zoom. The wide ones — `fan_smc`, `lb_opamp_47_9`, `ref_R1_bandgap` — are worth opening rather than reading inline.

**The connectivity graph** is the same circuit with no placement decision at all: every device is a box, every net an ellipse, every edge labelled with its terminal role. It is the mechanical view, useful when you want to check the schematic rather than read it.

On a fault page, red marks what changed, a deleted device stays in place in grey and dashed with a ✗, and a moved terminal shows the net it is on now with the net it left beneath it. Those marks come from diffing the faulty netlist against the reference, not from the patch text, and the build fails if the diff disagrees with the targets recorded for that instance.

Response plots are built from simulation output captured when the dataset was generated. Nothing was re-simulated to make this release, so every curve matches the frozen data.

## Running the circuits yourself

You do not need a simulator to check the dataset — `verify.py` does that with pure Python. You do need one to re-measure the circuits.

Each circuit ships its `dut.spice`, `params.cir`, `testbench.cir`, `spec.json` and `evaluator.py`. It does **not** ship a PDK: the SKY130 model libraries are far larger than this release. The `.lib` line in every `testbench.cir` therefore reads `{PDK_LIB}`, and you substitute the library yourself. Each circuit names which of the two it needs, at the top of its testbench and in its `spec.json`:

| PDK | where it comes from |
|---|---|
| pinned SKY130 open_pdks 54435919 | `sky130A/libs.tech/ngspice/sky130.lib.spice`, corner `tt` |
| LOADBench continuous SKY130 | `reduced_sky130_combined/sky130.lib.spice`, corner `tt` |

The original paths were removed deliberately: they named the machine and the account this release was built on, and a dataset meant to be handed to someone else should carry neither.

## Licences

Circuit provenance is recorded per circuit in `circuits/<id>/README.md`. LOADBench designs are CC-BY-4.0 (doi 10.5281/zenodo.21759759); four circuits (`filter_F1`, `filter_F2`, `bias_B1`, `ref_R1`) are project-authored with limits derived from design equations. Two different SKY130 PDKs are used across the set and each circuit names which.
