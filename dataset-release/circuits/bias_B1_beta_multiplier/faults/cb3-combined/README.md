# cb3-combined

**Circuit** `bias_B1_beta_multiplier` | **category** combined | **difficulty** hard | **made by** combined | **faults in this instance** 2

## What is broken

**Step 1: Connectivity — passive terminal moved**

Target: `Rkick:terminal1->sky130_fd_pr__res_high_po_1p41` in `dut.spice`

One end of a resistor or capacitor is moved to a different existing net, changing what the passive network actually computes.

```diff
- Rkick vdd vbn 3Meg
+ Rkick vdd sky130_fd_pr__res_high_po_1p41 3Meg
```

**Step 2: Parameter — device card sizing scaled**

Target: `XM3.w` in `dut.spice`

Same idea as a `.param` scale, but the circuit writes its sizing inline on the device card (`w=8 l=1 m=1`), so the number is edited on the device itself.

```diff
- XM3 vbp vbp vdd vdd sky130_fd_pr__pfet_01v8 w=16 l=1 m=1
+ XM3 vbp vbp vdd vdd sky130_fd_pr__pfet_01v8 w=1.6 l=1 m=1
```

The two edits are applied **in this order**, and step 2 was generated against the netlist step 1 had already changed, so the pair is a real sequence rather than two independent edits. Reversal replays them backwards.

## What it does to the circuit

Devices touched: Rkick, XM3 | nets involved: sky130_fd_pr__res_high_po_1p41, vbn

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `iout1_A` | between 5e-06 and 2e-05 | 0.00021329 | **FAILS** |
| `mirror_ratio` | between 1.8 and 2.2 | 2 | ok |

Fails **1 of 2** visible specs at nominal: `iout1_A`.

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

Reference SHA-256 `130c9c50725c99f4…` → faulty `caf5534cceab8f8d…`. `verify.py` at the top of this release re-applies the patch and checks both.
