# mr-release-XM1-o1

**Circuit** `bias_B1_beta_multiplier` | **category** connectivity | **difficulty** hard | **made by** mirror | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `XM1:diode tie broken, gate->o1` in `dut.spice`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- XM1 vbn vbn 0 0 sky130_fd_pr__nfet_01v8 w=8 l=1 m=1
+ XM1 vbn o1 0 0 sky130_fd_pr__nfet_01v8 w=8 l=1 m=1
```

## Why this breaks the circuit

**`XM1`** is the one-times diode-connected NMOS — the reference side of the ratio the whole loop balances. The edit itself: gate moved from `vbn` to `o1`. One terminal has been moved onto a different net, so the ratio the reference is built on is gone. A beta multiplier settles where two unequal devices carrying equal current disagree by exactly the drop across the resistor; with one of those devices missing there is no such point, and the loop has nothing to settle to.

Measured on this instance: `iout1_A` came out 9.52062e-12 where it has to land between 5e-06 and 2e-05.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XM1

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `iout1_A` | between 5e-06 and 2e-05 | 9.52062e-12 | **FAILS** |
| `mirror_ratio` | between 1.8 and 2.2 | 2 | ok |

Fails **1 of 2** visible specs at nominal: `iout1_A`.

Across the 9 supply/temperature points it fails at **8 of 9** — so a check at nominal alone would not see it at every corner.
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

Reference SHA-256 `130c9c50725c99f4…` → faulty `21909a1f48442cb7…`. `verify.py` at the top of this release re-applies the patch and checks both.
