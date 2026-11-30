# Build prompt — shareable dataset release

## Goal

One folder, `dataset-release/`, that a person who has never seen this project can open and
understand without installing ngspice, without the PDKs, and without running anything. It must
answer four questions for every circuit and every fault:

1. **What is this circuit?** topology, what each device does, what it is specified to achieve.
2. **What are we breaking?** the exact line changed, in electrical terms, not just a diff.
3. **What is the full space of breakages?** every operator, how targets are chosen, how two faults
   are chained, and how many candidates each produced — kept and rejected.
4. **What did it do to the circuit?** the measured effect, as a picture.

## Hard rules

- **No invented schematics.** There is no schematic source in this project; the inputs are SPICE
  netlists. Images are rendered *from the netlist*, and every caption says so. A connectivity graph
  labelled as a connectivity graph is honest; the same picture captioned "schematic" is not.
- **No re-simulation.** Every number and every curve must come from data already on disk
  (`instances/*/cand-*/faulty/<nominal>/ac_out.txt`, `audit/results/work-circuits/<cid>/ref/`,
  `instances.json` with its `grid` field). Re-running the simulator would take hours and would
  produce numbers that no longer match the frozen manifest.
- **Self-verifying.** The release carries `verify.py`, pure Python, no dependencies: it re-applies
  every patch to the reference it ships and checks the SHA-256 recorded in the manifest. The
  recipient can confirm the dataset is intact without any EDA tooling.
- **Every claim traceable.** Counts come from `DATASET-MANIFEST.json`, not from recounting by hand.

## Layout

```
dataset-release/
  README.md                  what this is, what is in it, how to check it
  HOW-FAULTS-ARE-MADE.md     operators, target selection, fuzzing, chaining, permutation table
  CIRCUITS.md                index of the ten circuits
  dataset.json               all 84 instances, flattened, machine-readable
  verify.py                  pure-Python integrity check
  circuits/<circuit>/
    README.md                topology, devices, specs, provenance, fault inventory
    reference/               dut.spice, params.cir, spec.json, testbench.cir
    images/topology.svg      netlist graph, supplies at top, ground at bottom
    images/response.png      reference frequency response (or DC operating chart)
    faults/<instance>/
      README.md              what broke, electrically; which specs fail; where across the grid
      patch.json             the reversible patch, hashes included
      change.diff            old line / new line
      images/fault.svg       the graph with the touched device and nets highlighted
      images/effect.png      reference vs faulty, with the spec limit drawn
```

## Image specification

**topology.svg / fault.svg** — graphviz `dot`. Devices are boxes (transistors by type, passives by
value, subcircuit instances as a different shape). Nets are small ellipses. Supply nets rank at the
top, ground at the bottom, so current flows down the page. MOSFET edges are labelled with the pin
role (D/G/S/B). On a fault image the changed device is red and thick, the nets it touches are
orange, and a caption below states the edit. A combined fault highlights both parts in different
shades and says which came first.

**response.png / effect.png** — matplotlib. For the eight AC circuits: magnitude in dB and phase in
degrees against frequency, reference in grey and faulty in red, with horizontal lines at the spec
limits and the measured value annotated. For the two DC circuits (`bias_B1`, `ref_R1`) there is no
sweep, so plot the measured metrics against their limits as a bar chart instead, and say in the
caption that this circuit is DC-only.

## Acceptance checks (run before declaring it done)

- instance count in the release == manifest total (84), and each appears exactly once
- every fault folder contains README.md, patch.json, change.diff and both images
- `verify.py` reports 84/84 patches reapply to the shipped references with matching hashes
- no absolute path from this machine appears anywhere in the release
- the ten circuit READMEs together mention every device in each reference netlist
