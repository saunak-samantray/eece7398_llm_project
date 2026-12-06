# cb1-combined

**Circuit** `lb_opamp_47_9` | **category** combined | **difficulty** easy | **made by** combined | **faults in this instance** 2

## What is broken

**Step 1: Structural — device deleted**

Target: `XDiodeTransistorNmos1:removed` in `dut.spice`

A device card is commented out. The device is gone: its bias path, its load, or its compensation disappears with it. Commenting rather than deleting keeps the change a single-line edit, which is what makes it exactly reversible.

```diff
- .subckt SimpleTwoStageOpAmp_SimpleOpAmp47_9 ibias in1 in2 out sourceNmos sourcePmos
XDiodeTransistorNmos1 inputVoltageBiasXXnXX2 inputVoltageBiasXXnXX2 outSourceVoltageBiasXXnXX2 outSourceVoltageBiasXXnXX2 sky130_fd_pr__nfet_01v8_lvt w={param_wDiodeTransistorNmos1} l={param_lDiodeTransistorNmos1} m={param_mDiodeTransistorNmos1} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ .subckt SimpleTwoStageOpAmp_SimpleOpAmp47_9 ibias in1 in2 out sourceNmos sourcePmos
```

**Step 2: Structural — device type replaced by its complement**

Target: `XNormalTransistorPmos18:pfet->nfet` in `dut.spice`

An nfet becomes a pfet or the reverse. The connections are unchanged, so the netlist still reads plausibly, but the device now conducts under the opposite gate condition and the stage usually stops working altogether.

```diff
- XNormalTransistorPmos18 FirstStageYinnerSourceLoad2 inputVoltageBiasXXpXX1 FirstStageYinnerTransistorStack1Load2 FirstStageYinnerTransistorStack1Load2 sky130_fd_pr__pfet_01v8_lvt w={param_wNormalTransistorPmos18} l={param_lNormalTransistorPmos18} m={param_mNormalTransistorPmos18} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XNormalTransistorPmos18 FirstStageYinnerSourceLoad2 inputVoltageBiasXXpXX1 FirstStageYinnerTransistorStack1Load2 FirstStageYinnerTransistorStack1Load2 sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorPmos18} l={param_lNormalTransistorPmos18} m={param_mNormalTransistorPmos18} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

The two edits are applied **in this order**, and step 2 was generated against the netlist step 1 had already changed, so the pair is a real sequence rather than two independent edits. Reversal replays them backwards.

## Why this breaks the circuit

**`XDiodeTransistorNmos1`** is the diode-connected NMOS generating `inputVoltageBiasXXnXX2`, the cascode gate voltage for the first stage. The device is gone from the netlist entirely, so nothing converts the reference current into a gate voltage any more, so every branch that was biased from it loses its operating point. This is the failure that travels furthest from its cause: the symptom appears in the gain or the bandwidth, several stages away from the device that actually broke.

**`XNormalTransistorPmos18`** is the cascode in the first stage's PMOS load stack on the `in1` side. The edit itself: pfet → nfet. The device keeps its name, its connections and its size, but it is now the opposite polarity, so it no longer conducts the way the circuit needs it to: the load stack loses its upper device, so the load's output resistance drops to whatever the single remaining device provides. In a circuit whose gain comes from stacking, that is most of the gain.

Those two edits are applied in order, and everything measured below is of the pair together. This page does not claim which of the two is responsible for which part of the shortfall — the dataset measured the combination, not the halves.

Measured on this instance: `gain_dB` came out -167.001 where it needs to be above 47.82; `swing_V` came out 0 where it needs to be above 0.375. It also produced no number at all for `ugf_Hz`, `pm_deg` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XDiodeTransistorNmos1, XNormalTransistorPmos18

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 47.82 | -167.001 | **FAILS** |
| `ugf_Hz` | > 2.90349e+08 | — | **FAILS** |
| `pm_deg` | > 47.053 | — | **FAILS** |
| `swing_V` | > 0.375 | 0 | **FAILS** |

Fails **4 of 4** visible specs at nominal: `gain_dB`, `ugf_Hz`, `pm_deg`, `swing_V`.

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

Reference SHA-256 `81e12966315ef3f4…` → faulty `01404c6bccae27b6…`. `verify.py` at the top of this release re-applies the patch and checks both.
