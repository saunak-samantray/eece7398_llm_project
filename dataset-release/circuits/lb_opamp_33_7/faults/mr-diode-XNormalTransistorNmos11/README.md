# mr-diode-XNormalTransistorNmos11

**Circuit** `lb_opamp_33_7` | **category** connectivity | **difficulty** medium | **made by** mirror | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `XNormalTransistorNmos11:gate ibias->own drain FirstStageYinnerStageBias (diode-connected)` in `dut.spice`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- XNormalTransistorNmos11 FirstStageYinnerStageBias ibias sourceNmos sourceNmos sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos11} l={param_lNormalTransistorNmos11} m={param_mNormalTransistorNmos11} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XNormalTransistorNmos11 FirstStageYinnerStageBias FirstStageYinnerStageBias sourceNmos sourceNmos sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos11} l={param_lNormalTransistorNmos11} m={param_mNormalTransistorNmos11} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

## Why this breaks the circuit

**`XNormalTransistorNmos11`** is the bottom device of the two-deep tail current sink. The edit itself: gate moved from `ibias` to `FirstStageYinnerStageBias`. One terminal has been moved onto a different net, so no current reaches the differential pair. With no tail current the pair has no transconductance, so the first stage has no gain to give and everything downstream is amplifying nothing.

Measured on this instance: `gain_dB` came out 26.7938 where it needs to be above 38.232; `ugf_Hz` came out 939427 where it needs to be above 2.11223e+07.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XNormalTransistorNmos11

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 38.232 | 26.7938 | **FAILS** |
| `ugf_Hz` | > 2.11223e+07 | 939427 | **FAILS** |
| `pm_deg` | > 54.007 | 55.6802 | ok |
| `swing_V` | > 0.723 | 0.890612 | ok |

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

Reference SHA-256 `bd32e20cff8a2679…` → faulty `97f445415df581cd…`. `verify.py` at the top of this release re-applies the patch and checks both.
