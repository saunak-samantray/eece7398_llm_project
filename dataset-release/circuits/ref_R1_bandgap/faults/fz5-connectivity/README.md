# fz5-connectivity

**Circuit** `ref_R1_bandgap` | **category** connectivity | **difficulty** hard | **made by** fuzzed | **faults in this instance** 1

## What is broken

**Connectivity — two terminals of one device swapped**

Target: `Xrb2:drain<->source` in `dut.spice`

Two pins of a single device are exchanged, for example drain with gate. The device is still present and still connected to the same set of nets, so a net-count check cannot see it, but the device is now doing a different job in the circuit.

```diff
- Xrb2 rb1 rb2 vdd sky130_fd_pr__res_high_po_1p41 w=1.41 l=10.25
+ Xrb2 vdd rb2 rb1 sky130_fd_pr__res_high_po_1p41 w=1.41 l=10.25
```

## What it does to the circuit

Devices touched: Xrb2 | nets involved: rb1, vdd

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `vref_V` | between 1.1 and 1.22 | 1.89 | **FAILS** |
| `iq_A` | between 2e-05 and 8e-05 | 7.02449e-05 | ok |

Fails **1 of 2** visible specs at nominal: `vref_V`.

Across the nine supply/temperature points it fails at **9 of 9** — it fails everywhere.
![grid](images/grid.png)

## Images

![schematic with the fault marked](images/schematic.svg)

The same schematic as the circuit page, redrawn from the **faulty** netlist. Red is what
changed; a deleted device is left in place in grey and dashed with a ✗ so the gap is
visible. A moved terminal shows the net it is on now, with the net it left beneath it.
Nothing here is drawn from the patch text — the image is built by diffing the faulty
netlist against the reference, and the build fails if that diff disagrees with the
targets recorded for this instance.

![faulty netlist](images/fault.svg)

The changed device is outlined in red; nets it touches are orange. Rendered from the faulty netlist, not a drawn schematic.

![effect](images/effect.png)

## Files

| file | what it is |
|---|---|
| `patch.json` | the reversible patch, with SHA-256 of the netlist before and after |
| `change.diff` | the exact lines removed and added |
| `faulty_dut.spice` | the broken file as the agent receives it |

Reference SHA-256 `33c32bf49e430d49…` → faulty `739d1a1b6f1412ad…`. `verify.py` at the top of this release re-applies the patch and checks both.
