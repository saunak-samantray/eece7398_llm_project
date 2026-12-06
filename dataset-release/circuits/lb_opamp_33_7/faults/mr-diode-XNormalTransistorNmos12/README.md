# mr-diode-XNormalTransistorNmos12

**Circuit** `lb_opamp_33_7` | **category** connectivity | **difficulty** hard | **made by** mirror | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `XNormalTransistorNmos12:gate outVoltageBiasXXnXX1->own drain FirstStageYsourceTransconductance (diode-connected)` in `dut.spice`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- XNormalTransistorNmos12 FirstStageYsourceTransconductance outVoltageBiasXXnXX1 FirstStageYinnerStageBias FirstStageYinnerStageBias sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos12} l={param_lNormalTransistorNmos12} m={param_mNormalTransistorNmos12} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XNormalTransistorNmos12 FirstStageYsourceTransconductance FirstStageYsourceTransconductance FirstStageYinnerStageBias FirstStageYinnerStageBias sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos12} l={param_lNormalTransistorNmos12} m={param_mNormalTransistorNmos12} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

## Why this breaks the circuit

**`XNormalTransistorNmos12`** is the cascode sitting on top of the tail sink. The edit itself: gate moved from `outVoltageBiasXXnXX1` to `FirstStageYsourceTransconductance`. One terminal has been moved onto a different net, so the stacked device no longer stands between the signal node and the one below it. The output resistance it was adding is gone, and so is the gain that resistance was buying.

Measured on this instance: `ugf_Hz` came out 1.1598e+07 where it needs to be above 2.11223e+07.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XNormalTransistorNmos12

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 38.232 | 43.2184 | ok |
| `ugf_Hz` | > 2.11223e+07 | 1.1598e+07 | **FAILS** |
| `pm_deg` | > 54.007 | 60.0979 | ok |
| `swing_V` | > 0.723 | 0.922256 | ok |

Fails **1 of 4** visible specs at nominal: `ugf_Hz`.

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

Reference SHA-256 `bd32e20cff8a2679…` → faulty `2837030733daafbb…`. `verify.py` at the top of this release re-applies the patch and checks both.
