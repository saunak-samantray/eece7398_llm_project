# wr-rail-src-XNormalTransistorNmos9-sourcePmos

**Circuit** `lb_opamp_43_9` | **category** connectivity | **difficulty** medium | **made by** rail | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `XNormalTransistorNmos9:source->sourcePmos` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- XNormalTransistorNmos9 FirstStageYout1 inputVoltageBiasXXnXX2 FirstStageYsourceGCC1 FirstStageYsourceGCC1 sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos9} l={param_lNormalTransistorNmos9} m={param_mNormalTransistorNmos9} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XNormalTransistorNmos9 FirstStageYout1 inputVoltageBiasXXnXX2 sourcePmos FirstStageYsourceGCC1 sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos9} l={param_lNormalTransistorNmos9} m={param_mNormalTransistorNmos9} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

## Why this breaks the circuit

Measured on this instance: `gain_dB` came out 47.2711 where it needs to be above 75.106; `ugf_Hz` came out 231.079 where it needs to be above 1.47529e+07.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XNormalTransistorNmos9 | nets involved: FirstStageYsourceGCC1, sourcePmos

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 75.106 | 47.2711 | **FAILS** |
| `ugf_Hz` | > 1.47529e+07 | 231.079 | **FAILS** |
| `pm_deg` | > 50.283 | 178.49 | ok |
| `swing_V` | > 0.734 | 1.02661 | ok |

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

Reference SHA-256 `c6dea04695a62629…` → faulty `1b1123a04dd8223e…`. `verify.py` at the top of this release re-applies the patch and checks both.
