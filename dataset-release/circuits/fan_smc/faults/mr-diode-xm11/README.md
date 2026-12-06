# mr-diode-xm11

**Circuit** `fan_smc` | **category** connectivity | **difficulty** hard | **made by** mirror | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `xm11:gate net050->own drain VOUT (diode-connected)` in `dut.spice`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- xm11 VOUT net050 VDDA VDDA sky130_fd_pr__pfet_01v8 l='MOSFET_11_1_L_gmf2_PMOS' w='MOSFET_11_1_W_gmf2_PMOS*1' m='MOSFET_11_1_M_gmf2_PMOS'
+ xm11 VOUT VOUT VDDA VDDA sky130_fd_pr__pfet_01v8 l='MOSFET_11_1_L_gmf2_PMOS' w='MOSFET_11_1_W_gmf2_PMOS*1' m='MOSFET_11_1_M_gmf2_PMOS'
```

## Why this breaks the circuit

**`xm11`** is the output PMOS, driven straight from `net050`. The edit itself: gate moved from `net050` to `VOUT`. One terminal has been moved onto a different net, so the second stage has no device driving the output. The first stage still works and its output node still moves, but nothing is turning that movement into output current.

Measured on this instance: `gain_dB` came out 53.5327 where it needs to be above 57.976.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: xm11

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 57.976 | 53.5327 | **FAILS** |
| `ugf_Hz` | > 1.26298e+06 | 2.38942e+06 | ok |
| `pm_deg` | > 68.315 | 80.4708 | ok |

Fails **1 of 3** visible specs at nominal: `gain_dB`.

Across the 9 supply/temperature points it fails at **7 of 9** — so a check at nominal alone would not see it at every corner.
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

Reference SHA-256 `1d1558e1cbbc003d…` → faulty `a0ebaf6c28dd4c98…`. `verify.py` at the top of this release re-applies the patch and checks both.
