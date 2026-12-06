# wr-rail-bulk-XM2-vdd

**Circuit** `bias_B1_beta_multiplier` | **category** connectivity | **difficulty** hard | **made by** rail | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `XM2:bulk->vdd` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- XM2 vbp vbn sR 0 sky130_fd_pr__nfet_01v8 w=8 l=1 m=4
+ XM2 vbp vbn sR vdd sky130_fd_pr__nfet_01v8 w=8 l=1 m=4
```

## Why this breaks the circuit

**`XM2`** is the four-times NMOS with the resistor string under its source — the other side of that ratio. The edit itself: bulk moved from `0` to `vdd`. Only the body terminal moved. Nothing in the signal path is disconnected, which is what makes this one hard to spot by reading the netlist: the device still conducts, but its threshold now follows whatever that net does, and if the net sits at the wrong potential the body junction can forward-bias. The effect is a shift rather than a break — the device ratio the reference balances against the resistor string is wrong, so the reference settles at a different current. The circuit still works — it just works to the wrong number, which is why a check at one operating point can miss it.

Measured on this instance: `iout1_A` came out 1.21017e-12 where it has to land between 5e-06 and 2e-05.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XM2 | nets involved: 0, vdd

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `iout1_A` | between 5e-06 and 2e-05 | 1.21017e-12 | **FAILS** |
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

Reference SHA-256 `130c9c50725c99f4…` → faulty `4d8431c994a0437b…`. `verify.py` at the top of this release re-applies the patch and checks both.
