# wr-short-XNormalTransistorNmos13-FirstStageYi

**Circuit** `lb_opamp_47_9` | **category** connectivity | **difficulty** medium | **made by** short | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `XNormalTransistorNmos13:drain->FirstStageYinnerTransistorStack1Load2` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- XNormalTransistorNmos13 VoltageBiasXXnXX1Yinner outSourceVoltageBiasXXnXX1 sourceNmos sourceNmos sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos13} l={param_lNormalTransistorNmos13} m={param_mNormalTransistorNmos13} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XNormalTransistorNmos13 FirstStageYinnerTransistorStack1Load2 outSourceVoltageBiasXXnXX1 sourceNmos sourceNmos sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos13} l={param_lNormalTransistorNmos13} m={param_mNormalTransistorNmos13} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

## Why this breaks the circuit

Measured on this instance: `gain_dB` came out 14.9132 where it needs to be above 47.82; `ugf_Hz` came out 8.50643e+07 where it needs to be above 2.90349e+08; `swing_V` came out 0.0528335 where it needs to be above 0.375.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XNormalTransistorNmos13 | nets involved: FirstStageYinnerTransistorStack1Load2, VoltageBiasXXnXX1Yinner

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 47.82 | 14.9132 | **FAILS** |
| `ugf_Hz` | > 2.90349e+08 | 8.50643e+07 | **FAILS** |
| `pm_deg` | > 47.053 | 91.0988 | ok |
| `swing_V` | > 0.375 | 0.0528335 | **FAILS** |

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

Reference SHA-256 `81e12966315ef3f4…` → faulty `f278a038b29efb71…`. `verify.py` at the top of this release re-applies the patch and checks both.
