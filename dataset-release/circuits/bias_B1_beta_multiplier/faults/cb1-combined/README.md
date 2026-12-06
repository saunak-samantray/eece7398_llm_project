# cb1-combined

**Circuit** `bias_B1_beta_multiplier` | **category** combined | **difficulty** medium | **made by** combined | **faults in this instance** 2

## What is broken

**Step 1: Structural — device deleted**

Target: `XMo1:removed` in `dut.spice`

A device card is commented out. The device is gone: its bias path, its load, or its compensation disappears with it. Commenting rather than deleting keeps the change a single-line edit, which is what makes it exactly reversible.

```diff
- XM4 vbn vbp vdd vdd sky130_fd_pr__pfet_01v8 w=16 l=1 m=1
XMo1 o1 vbp vdd vdd sky130_fd_pr__pfet_01v8 w=16 l=1 m=1
+ XM4 vbn vbp vdd vdd sky130_fd_pr__pfet_01v8 w=16 l=1 m=1
```

**Step 2: Structural — device deleted**

Target: `XM2:removed` in `dut.spice`

A device card is commented out. The device is gone: its bias path, its load, or its compensation disappears with it. Commenting rather than deleting keeps the change a single-line edit, which is what makes it exactly reversible.

```diff
- XM1 vbn vbn 0 0 sky130_fd_pr__nfet_01v8 w=8 l=1 m=1
XM2 vbp vbn sR 0 sky130_fd_pr__nfet_01v8 w=8 l=1 m=4
+ XM1 vbn vbn 0 0 sky130_fd_pr__nfet_01v8 w=8 l=1 m=1
```

The two edits are applied **in this order**, and step 2 was generated against the netlist step 1 had already changed, so the pair is a real sequence rather than two independent edits. Reversal replays them backwards.

## Why this breaks the circuit

**`XMo1`** is the times-one output copy of the reference current, and the device `iout1_A` is measured on. The device is gone from the netlist entirely, so that output copy of the reference current stops being delivered. The reference itself may still be running perfectly; what fails is the thing that was supposed to use it.

**`XM2`** is the four-times NMOS with the resistor string under its source — the other side of that ratio. The device is gone from the netlist entirely, so the ratio the reference is built on is gone. A beta multiplier settles where two unequal devices carrying equal current disagree by exactly the drop across the resistor; with one of those devices missing there is no such point, and the loop has nothing to settle to.

Those two edits are applied in order, and everything measured below is of the pair together. This page does not claim which of the two is responsible for which part of the shortfall — the dataset measured the combination, not the halves.

Measured on this instance: `iout1_A` came out 0 where it has to land between 5e-06 and 2e-05. It also produced no number at all for `mirror_ratio` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XM2, XMo1

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `iout1_A` | between 5e-06 and 2e-05 | 0 | **FAILS** |
| `mirror_ratio` | between 1.8 and 2.2 | — | **FAILS** |

Fails **2 of 2** visible specs at nominal: `iout1_A`, `mirror_ratio`.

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

Reference SHA-256 `130c9c50725c99f4…` → faulty `7c80c3306d0eaf07…`. `verify.py` at the top of this release re-applies the patch and checks both.
