# wr-short-XNormalTransistorNmos9-FirstStageYs

**Circuit** `filter_F2_tow_thomas` | **category** connectivity | **difficulty** easy | **made by** short | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `XNormalTransistorNmos9:drain->FirstStageYsourceGCC1` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- XNormalTransistorNmos9 FirstStageYout1 inputVoltageBiasXXnXX2 FirstStageYsourceGCC1 FirstStageYsourceGCC1 sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos9} l={param_lNormalTransistorNmos9} m={param_mNormalTransistorNmos9} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XNormalTransistorNmos9 FirstStageYsourceGCC1 inputVoltageBiasXXnXX2 FirstStageYsourceGCC1 FirstStageYsourceGCC1 sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos9} l={param_lNormalTransistorNmos9} m={param_mNormalTransistorNmos9} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

## Why this breaks the circuit

Measured on this instance: `peak_gain_dB` came out -4.53528 where it has to land between 5 and 7; `f0_Hz` came out 121.153 where it has to land between 47500 and 52500; `lp_dc_gain_dB` came out -0.443773 where it has to land between -9 and -7. It also produced no number at all for `q` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: (a sizing parameter, no topology change) | nets involved: FirstStageYsourceGCC1

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `peak_gain_dB` | between 5 and 7 | -4.53528 | **FAILS** |
| `f0_Hz` | between 47500 and 52500 | 121.153 | **FAILS** |
| `q` | between 4 and 6 | — | **FAILS** |
| `lp_dc_gain_dB` | between -9 and -7 | -0.443773 | **FAILS** |

Fails **4 of 4** visible specs at nominal: `peak_gain_dB`, `f0_Hz`, `q`, `lp_dc_gain_dB`.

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

Reference SHA-256 `5e928e3af05118ab…` → faulty `c62179b766d7fb42…`. `verify.py` at the top of this release re-applies the patch and checks both.
