# mr-release-XDiodeTransistorNmos2-FirstStage-0078

**Circuit** `filter_F2_tow_thomas` | **category** connectivity | **difficulty** easy | **made by** mirror | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `XDiodeTransistorNmos2:diode tie broken, gate->FirstStageYsourceGCC1` in `dut.spice`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- XDiodeTransistorNmos2 outInputVoltageBiasXXnXX1 outInputVoltageBiasXXnXX1 VoltageBiasXXnXX1Yinner VoltageBiasXXnXX1Yinner sky130_fd_pr__nfet_01v8_lvt w={param_wDiodeTransistorNmos2} l={param_lDiodeTransistorNmos2} m={param_mDiodeTransistorNmos2} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XDiodeTransistorNmos2 outInputVoltageBiasXXnXX1 FirstStageYsourceGCC1 VoltageBiasXXnXX1Yinner VoltageBiasXXnXX1Yinner sky130_fd_pr__nfet_01v8_lvt w={param_wDiodeTransistorNmos2} l={param_lDiodeTransistorNmos2} m={param_mDiodeTransistorNmos2} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

## Why this breaks the circuit

Measured on this instance: `peak_gain_dB` came out 4.41541 where it has to land between 5 and 7; `f0_Hz` came out 27122.7 where it has to land between 47500 and 52500; `q` came out 2.31593 where it has to land between 4 and 6; `lp_dc_gain_dB` came out 2.18114 where it has to land between -9 and -7.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: (a sizing parameter, no topology change)

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `peak_gain_dB` | between 5 and 7 | 4.41541 | **FAILS** |
| `f0_Hz` | between 47500 and 52500 | 27122.7 | **FAILS** |
| `q` | between 4 and 6 | 2.31593 | **FAILS** |
| `lp_dc_gain_dB` | between -9 and -7 | 2.18114 | **FAILS** |

Fails **4 of 4** visible specs at nominal: `peak_gain_dB`, `f0_Hz`, `q`, `lp_dc_gain_dB`.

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

Reference SHA-256 `5e928e3af05118ab…` → faulty `d4ef259537ab5a20…`. `verify.py` at the top of this release re-applies the patch and checks both.
