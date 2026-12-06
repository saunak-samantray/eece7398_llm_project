# mr-release-XDiodeTransistorNmos1-FirstStage

**Circuit** `lb_opamp_1_1` | **category** connectivity | **difficulty** medium | **made by** mirror | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `XDiodeTransistorNmos1:diode tie broken, gate->FirstStageYsourceTransconductance` in `dut.spice`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- XDiodeTransistorNmos1 FirstStageYout1 FirstStageYout1 sourceNmos sourceNmos sky130_fd_pr__nfet_01v8_lvt w={param_wDiodeTransistorNmos1} l={param_lDiodeTransistorNmos1} m={param_mDiodeTransistorNmos1} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XDiodeTransistorNmos1 FirstStageYout1 FirstStageYsourceTransconductance sourceNmos sourceNmos sky130_fd_pr__nfet_01v8_lvt w={param_wDiodeTransistorNmos1} l={param_lDiodeTransistorNmos1} m={param_mDiodeTransistorNmos1} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

## Why this breaks the circuit

**`XDiodeTransistorNmos1`** is the diode side of the NMOS current mirror that loads the first stage. The edit itself: gate moved from `FirstStageYout1` to `FirstStageYsourceTransconductance`. One terminal has been moved onto a different net, so the active load has no reference side. The mirror cannot copy a current it is not being shown, so the first stage's load collapses and with it the stage gain.

Measured on this instance: `gain_dB` came out 49.0346 where it needs to be above 55.018; `ugf_Hz` came out 1272.48 where it needs to be above 1.02776e+08.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XDiodeTransistorNmos1

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 55.018 | 49.0346 | **FAILS** |
| `ugf_Hz` | > 1.02776e+08 | 1272.48 | **FAILS** |
| `pm_deg` | > 54.982 | 102.809 | ok |
| `swing_V` | > 0.999 | 1.49857 | ok |

Fails **2 of 4** visible specs at nominal: `gain_dB`, `ugf_Hz`.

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

Reference SHA-256 `133b4d9775f3a7d1…` → faulty `815325d38ab2216a…`. `verify.py` at the top of this release re-applies the patch and checks both.
