# wr-short-XMo2-o1

**Circuit** `bias_B1_beta_multiplier` | **category** connectivity | **difficulty** medium | **made by** short | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `XMo2:drain->o1` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- XMo2 o2 vbp vdd vdd sky130_fd_pr__pfet_01v8 w=16 l=1 m=2
+ XMo2 o1 vbp vdd vdd sky130_fd_pr__pfet_01v8 w=16 l=1 m=2
```

## Why this breaks the circuit

**`XMo2`** is the times-two output copy, whose ratio against `XMo1` is what `mirror_ratio` checks. The edit itself: drain moved from `o2` to `o1`. One terminal has been moved onto a different net, so that output copy of the reference current stops being delivered. The reference itself may still be running perfectly; what fails is the thing that was supposed to use it.

Measured on this instance: `iout1_A` came out 2.96045e-05 where it has to land between 5e-06 and 2e-05. It also produced no number at all for `mirror_ratio` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XMo2 | nets involved: o1, o2

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `iout1_A` | between 5e-06 and 2e-05 | 2.96045e-05 | **FAILS** |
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

Reference SHA-256 `130c9c50725c99f4…` → faulty `b6681bba2ab12ae6…`. `verify.py` at the top of this release re-applies the patch and checks both.
