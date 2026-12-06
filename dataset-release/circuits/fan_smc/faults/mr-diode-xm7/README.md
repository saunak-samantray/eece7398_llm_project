# mr-diode-xm7

**Circuit** `fan_smc` | **category** connectivity | **difficulty** medium | **made by** mirror | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `xm7:gate net013->own drain net049 (diode-connected)` in `dut.spice`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- xm7 net049 net013 VDDA VDDA sky130_fd_pr__pfet_01v8 l='MOSFET_0_8_L_BIASCM_PMOS' w='MOSFET_0_8_W_BIASCM_PMOS*1' m='MOSFET_0_8_M_BIASCM_PMOS'
+ xm7 net049 net049 VDDA VDDA sky130_fd_pr__pfet_01v8 l='MOSFET_0_8_L_BIASCM_PMOS' w='MOSFET_0_8_W_BIASCM_PMOS*1' m='MOSFET_0_8_M_BIASCM_PMOS'
```

## Why this breaks the circuit

**`xm7`** is the current-source load on `net049`, the node that drives the output NMOS. The edit itself: gate moved from `net013` to `net049`. One terminal has been moved onto a different net, so the second stage loses the current source it works against. The driving device is left pulling against nothing, so the output sits at a rail instead of amplifying.

Measured on this instance: `ugf_Hz` came out 787441 where it needs to be above 1.26298e+06; `pm_deg` came out 28.7801 where it needs to be above 68.315.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: xm7

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 57.976 | 62.8207 | ok |
| `ugf_Hz` | > 1.26298e+06 | 787441 | **FAILS** |
| `pm_deg` | > 68.315 | 28.7801 | **FAILS** |

Fails **2 of 3** visible specs at nominal: `ugf_Hz`, `pm_deg`.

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

Reference SHA-256 `1d1558e1cbbc003d…` → faulty `589612586585049b…`. `verify.py` at the top of this release re-applies the patch and checks both.
