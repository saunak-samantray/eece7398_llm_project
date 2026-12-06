# np-XM3

**Circuit** `bias_B1_beta_multiplier` | **category** structural | **difficulty** hard | **made by** polarity | **faults in this instance** 1

## What is broken

**Structural — device type replaced by its complement**

Target: `XM3:pfet->nfet` in `dut.spice`

An nfet becomes a pfet or the reverse. The connections are unchanged, so the netlist still reads plausibly, but the device now conducts under the opposite gate condition and the stage usually stops working altogether.

```diff
- XM3 vbp vbp vdd vdd sky130_fd_pr__pfet_01v8 w=16 l=1 m=1
+ XM3 vbp vbp vdd vdd sky130_fd_pr__nfet_01v8 w=16 l=1 m=1
```

## Why this breaks the circuit

**`XM3`** is the diode-connected PMOS of the mirror that forces the two branches to carry equal current. The edit itself: pfet → nfet. The device keeps its name, its connections and its size, but it is now the opposite polarity, so it no longer conducts the way the circuit needs it to: nothing forces the two branches of the reference to carry the same current any more. The whole balance the circuit settles on assumes they match; with that gone there is no defined operating point for the loop to find.

Measured on this instance: `iout1_A` came out 5.80393e-10 where it has to land between 5e-06 and 2e-05.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XM3

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `iout1_A` | between 5e-06 and 2e-05 | 5.80393e-10 | **FAILS** |
| `mirror_ratio` | between 1.8 and 2.2 | 2 | ok |

Fails **1 of 2** visible specs at nominal: `iout1_A`.

Across the 9 supply/temperature points it fails at **9 of 9** — it fails everywhere.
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

Reference SHA-256 `130c9c50725c99f4…` → faulty `49d233e4c3498ecb…`. `verify.py` at the top of this release re-applies the patch and checks both.
