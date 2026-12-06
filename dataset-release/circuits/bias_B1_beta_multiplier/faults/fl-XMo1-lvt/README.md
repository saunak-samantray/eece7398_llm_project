# fl-XMo1-lvt

**Circuit** `bias_B1_beta_multiplier` | **category** structural | **difficulty** medium | **made by** flavour | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `XMo1:pfet_01v8->pfet_01v8_lvt` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- XMo1 o1 vbp vdd vdd sky130_fd_pr__pfet_01v8 w=16 l=1 m=1
+ XMo1 o1 vbp vdd vdd sky130_fd_pr__pfet_01v8_lvt w=16 l=1 m=1
```

## Why this breaks the circuit

**`XMo1`** is the times-one output copy of the reference current, and the device `iout1_A` is measured on. The edit itself: pfet → pfet. The device keeps its name, its connections and its size, but it is now the opposite polarity, so it no longer conducts the way the circuit needs it to: that output copy of the reference current stops being delivered. The reference itself may still be running perfectly; what fails is the thing that was supposed to use it.

Measured on this instance: `iout1_A` came out 0.000229496 where it has to land between 5e-06 and 2e-05; `mirror_ratio` came out 0.0859986 where it has to land between 1.8 and 2.2.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XMo1 | nets involved: pfet_01v8_lvt

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `iout1_A` | between 5e-06 and 2e-05 | 0.000229496 | **FAILS** |
| `mirror_ratio` | between 1.8 and 2.2 | 0.0859986 | **FAILS** |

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

Reference SHA-256 `130c9c50725c99f4…` → faulty `88b4f1d60d3292ab…`. `verify.py` at the top of this release re-applies the patch and checks both.
