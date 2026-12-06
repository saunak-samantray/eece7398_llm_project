# mr-release-XDiodeTransistorPmos5-FirstStage-0049

**Circuit** `lb_opamp_47_9` | **category** connectivity | **difficulty** medium | **made by** mirror | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `XDiodeTransistorPmos5:diode tie broken, gate->FirstStageYinnerTransistorStack1Load2` in `dut.spice`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- XDiodeTransistorPmos5 ibias ibias sourcePmos sourcePmos sky130_fd_pr__pfet_01v8_lvt w={param_wDiodeTransistorPmos5} l={param_lDiodeTransistorPmos5} m={param_mDiodeTransistorPmos5} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XDiodeTransistorPmos5 ibias FirstStageYinnerTransistorStack1Load2 sourcePmos sourcePmos sky130_fd_pr__pfet_01v8_lvt w={param_wDiodeTransistorPmos5} l={param_lDiodeTransistorPmos5} m={param_mDiodeTransistorPmos5} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

## Why this breaks the circuit

Measured on this instance: `gain_dB` came out 28.2601 where it needs to be above 47.82; `swing_V` came out 0.180763 where it needs to be above 0.375.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XDiodeTransistorPmos5

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 47.82 | 28.2601 | **FAILS** |
| `ugf_Hz` | > 2.90349e+08 | 7.16446e+08 | ok |
| `pm_deg` | > 47.053 | 63.9179 | ok |
| `swing_V` | > 0.375 | 0.180763 | **FAILS** |

Fails **2 of 4** visible specs at nominal: `gain_dB`, `swing_V`.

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

Reference SHA-256 `81e12966315ef3f4…` → faulty `71564a265a9751d4…`. `verify.py` at the top of this release re-applies the patch and checks both.
