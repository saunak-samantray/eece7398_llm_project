# mr-release-XDiodeTransistorPmos2-FirstStage-0054

**Circuit** `filter_F1_sallen_key_lp4` | **category** connectivity | **difficulty** medium | **made by** mirror | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `XDiodeTransistorPmos2:diode tie broken, gate->FirstStageYsourceTransconductance` in `dut.spice`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- XDiodeTransistorPmos2 ibias ibias sourcePmos sourcePmos sky130_fd_pr__pfet_01v8_lvt w={param_wDiodeTransistorPmos2} l={param_lDiodeTransistorPmos2} m={param_mDiodeTransistorPmos2} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XDiodeTransistorPmos2 ibias FirstStageYsourceTransconductance sourcePmos sourcePmos sky130_fd_pr__pfet_01v8_lvt w={param_wDiodeTransistorPmos2} l={param_lDiodeTransistorPmos2} m={param_mDiodeTransistorPmos2} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

## Why this breaks the circuit

**`XDiodeTransistorPmos2`** is the diode-connected PMOS that turns the `ibias` current into the gate voltage the tail and the output load are both biased from. The edit itself: gate moved from `ibias` to `FirstStageYsourceTransconductance`. One terminal has been moved onto a different net, so nothing converts the reference current into a gate voltage any more, so every branch that was biased from it loses its operating point. This is the failure that travels furthest from its cause: the symptom appears in the gain or the bandwidth, several stages away from the device that actually broke.

Measured on this instance: `gain_10k_dB` came out 5.42886 where it has to land between -0.3 and 0.3; `att_5M_dB` came out -40.0348 where it needs to be below -45. It also produced no number at all for `f3dB_Hz` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: (a sizing parameter, no topology change)

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_10k_dB` | between -0.3 and 0.3 | 5.42886 | **FAILS** |
| `f3dB_Hz` | between 950000 and 1.05e+06 | — | **FAILS** |
| `att_5M_dB` | < -45 | -40.0348 | **FAILS** |

Fails **3 of 3** visible specs at nominal: `gain_10k_dB`, `f3dB_Hz`, `att_5M_dB`.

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

Reference SHA-256 `5afcf9619162e56a…` → faulty `c2963be61cb8375a…`. `verify.py` at the top of this release re-applies the patch and checks both.
