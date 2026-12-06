# wr-gate-XDiodeTransistorPmos2-out

**Circuit** `lb_opamp_8_7` | **category** connectivity | **difficulty** medium | **made by** gate | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `XDiodeTransistorPmos2:gate->out` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- XDiodeTransistorPmos2 FirstStageYout1 FirstStageYout1 sourcePmos sourcePmos sky130_fd_pr__pfet_01v8_lvt w={param_wDiodeTransistorPmos2} l={param_lDiodeTransistorPmos2} m={param_mDiodeTransistorPmos2} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XDiodeTransistorPmos2 FirstStageYout1 out sourcePmos sourcePmos sky130_fd_pr__pfet_01v8_lvt w={param_wDiodeTransistorPmos2} l={param_lDiodeTransistorPmos2} m={param_mDiodeTransistorPmos2} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

## Why this breaks the circuit

**`XDiodeTransistorPmos2`** is the diode side of the PMOS mirror that loads the first stage. The edit itself: gate moved from `FirstStageYout1` to `out`. One terminal has been moved onto a different net, so the active load has no reference side. The mirror cannot copy a current it is not being shown, so the first stage's load collapses and with it the stage gain.

Measured on this instance: `gain_dB` came out 6.32984 where it needs to be above 39.822; `ugf_Hz` came out 1.38027e+07 where it needs to be above 4.31129e+07; `swing_V` came out 0.285458 where it needs to be above 0.582.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XDiodeTransistorPmos2 | nets involved: FirstStageYout1, out

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 39.822 | 6.32984 | **FAILS** |
| `ugf_Hz` | > 4.31129e+07 | 1.38027e+07 | **FAILS** |
| `pm_deg` | > 45.152 | 114.089 | ok |
| `swing_V` | > 0.582 | 0.285458 | **FAILS** |

Fails **3 of 4** visible specs at nominal: `gain_dB`, `ugf_Hz`, `swing_V`.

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

Reference SHA-256 `7d17a31d8b4b1791…` → faulty `3718d1c06e0dc069…`. `verify.py` at the top of this release re-applies the patch and checks both.
