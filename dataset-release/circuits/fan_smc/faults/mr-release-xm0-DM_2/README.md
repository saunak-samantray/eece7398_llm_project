# mr-release-xm0-DM_2

**Circuit** `fan_smc` | **category** connectivity | **difficulty** medium | **made by** mirror | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `xm0:diode tie broken, gate->DM_2` in `dut.spice`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- xm0 net013 net013 VDDA VDDA sky130_fd_pr__pfet_01v8 l='MOSFET_0_8_L_BIASCM_PMOS' w='MOSFET_0_8_W_BIASCM_PMOS*1' m='MOSFET_0_8_M_BIASCM_PMOS'
+ xm0 net013 DM_2 VDDA VDDA sky130_fd_pr__pfet_01v8 l='MOSFET_0_8_L_BIASCM_PMOS' w='MOSFET_0_8_W_BIASCM_PMOS*1' m='MOSFET_0_8_M_BIASCM_PMOS'
```

## Why this breaks the circuit

**`xm0`** is the diode-connected PMOS that turns `I0` into `net013`, the gate voltage five branches are biased from. The edit itself: gate moved from `net013` to `DM_2`. One terminal has been moved onto a different net, so nothing converts the reference current into a gate voltage any more, so every branch that was biased from it loses its operating point. This is the failure that travels furthest from its cause: the symptom appears in the gain or the bandwidth, several stages away from the device that actually broke.

Measured on this instance: `gain_dB` came out 43.266 where it needs to be above 57.976; `ugf_Hz` came out 10.8678 where it needs to be above 1.26298e+06.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: xm0

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 57.976 | 43.266 | **FAILS** |
| `ugf_Hz` | > 1.26298e+06 | 10.8678 | **FAILS** |
| `pm_deg` | > 68.315 | 132.118 | ok |

Fails **2 of 3** visible specs at nominal: `gain_dB`, `ugf_Hz`.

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

Reference SHA-256 `1d1558e1cbbc003d…` → faulty `01571cb042f83536…`. `verify.py` at the top of this release re-applies the patch and checks both.
