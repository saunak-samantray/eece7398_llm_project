# wr-gate-xmp6-qp1

**Circuit** `ref_R1_bandgap` | **category** connectivity | **difficulty** hard | **made by** gate | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `xmp6:gate->qp1` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- xmp6 net7 net6 net2 vdd sky130_fd_pr__pfet_01v8_lvt l=2 w=5 m=8
+ xmp6 net7 qp1 net2 vdd sky130_fd_pr__pfet_01v8_lvt l=2 w=5 m=8
```

## Why this breaks the circuit

Measured on this instance: `vref_V` came out 1.06947 where it has to land between 1.1 and 1.22.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: xmp6 | nets involved: net6, qp1

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `vref_V` | between 1.1 and 1.22 | 1.06947 | **FAILS** |
| `iq_A` | between 2e-05 and 8e-05 | 3.25961e-05 | ok |

Fails **1 of 2** visible specs at nominal: `vref_V`.

Across the 9 supply/temperature points it fails at **6 of 9** — so a check at nominal alone would not see it at every corner.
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

Reference SHA-256 `33c32bf49e430d49…` → faulty `4350b496e1c3da1a…`. `verify.py` at the top of this release re-applies the patch and checks both.
