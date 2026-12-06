# cb3-combined

**Circuit** `filter_F2_tow_thomas` | **category** combined | **difficulty** easy | **made by** combined | **faults in this instance** 2

## What is broken

**Step 1: Structural — device deleted**

Target: `XDiodeTransistorNmos1:removed` in `dut.spice`

A device card is commented out. The device is gone: its bias path, its load, or its compensation disappears with it. Commenting rather than deleting keeps the change a single-line edit, which is what makes it exactly reversible.

```diff
- .subckt SimpleTwoStageOpAmp_SimpleOpAmp43_9 ibias in1 in2 out sourceNmos sourcePmos
XDiodeTransistorNmos1 inputVoltageBiasXXnXX2 inputVoltageBiasXXnXX2 outSourceVoltageBiasXXnXX2 outSourceVoltageBiasXXnXX2 sky130_fd_pr__nfet_01v8_lvt w={param_wDiodeTransistorNmos1} l={param_lDiodeTransistorNmos1} m={param_mDiodeTransistorNmos1} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ .subckt SimpleTwoStageOpAmp_SimpleOpAmp43_9 ibias in1 in2 out sourceNmos sourcePmos
```

**Step 2: Structural — device deleted**

Target: `XNormalTransistorPmos16:removed` in `dut.spice`

A device card is commented out. The device is gone: its bias path, its load, or its compensation disappears with it. Commenting rather than deleting keeps the change a single-line edit, which is what makes it exactly reversible.

```diff
- XNormalTransistorPmos15 outFirstStage FirstStageYout1 sourcePmos sourcePmos sky130_fd_pr__pfet_01v8_lvt w={param_wNormalTransistorPmos15} l={param_lNormalTransistorPmos15} m={param_mNormalTransistorPmos15} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
XNormalTransistorPmos16 outInputVoltageBiasXXnXX1 ibias sourcePmos sourcePmos sky130_fd_pr__pfet_01v8_lvt w={param_wNormalTransistorPmos16} l={param_lNormalTransistorPmos16} m={param_mNormalTransistorPmos16} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XNormalTransistorPmos15 outFirstStage FirstStageYout1 sourcePmos sourcePmos sky130_fd_pr__pfet_01v8_lvt w={param_wNormalTransistorPmos15} l={param_lNormalTransistorPmos15} m={param_mNormalTransistorPmos15} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

The two edits are applied **in this order**, and step 2 was generated against the netlist step 1 had already changed, so the pair is a real sequence rather than two independent edits. Reversal replays them backwards.

## Why this breaks the circuit

**`XDiodeTransistorNmos1`** is the diode-connected NMOS generating `inputVoltageBiasXXnXX2`, the gate voltage for the first stage's NMOS cascodes. The device is gone from the netlist entirely, so nothing converts the reference current into a gate voltage any more, so every branch that was biased from it loses its operating point. This is the failure that travels furthest from its cause: the symptom appears in the gain or the bandwidth, several stages away from the device that actually broke.

**`XNormalTransistorPmos16`** is the PMOS that feeds the `outInputVoltageBiasXXnXX1` bias string. The device is gone from the netlist entirely, so the branch it fed loses its current. Whatever that branch was biasing — a cascode gate, a load, a second stage — is left sitting at whatever voltage leakage decides.

Those two edits are applied in order, and everything measured below is of the pair together. This page does not claim which of the two is responsible for which part of the shortfall — the dataset measured the combination, not the halves.

Measured on this instance: `peak_gain_dB` came out -1.02558 where it has to land between 5 and 7; `f0_Hz` came out 100 where it has to land between 47500 and 52500; `lp_dc_gain_dB` came out -0.942155 where it has to land between -9 and -7. It also produced no number at all for `q` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: (a sizing parameter, no topology change)

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `peak_gain_dB` | between 5 and 7 | -1.02558 | **FAILS** |
| `f0_Hz` | between 47500 and 52500 | 100 | **FAILS** |
| `q` | between 4 and 6 | — | **FAILS** |
| `lp_dc_gain_dB` | between -9 and -7 | -0.942155 | **FAILS** |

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

Reference SHA-256 `5e928e3af05118ab…` → faulty `b3f9484e9503d2ea…`. `verify.py` at the top of this release re-applies the patch and checks both.
