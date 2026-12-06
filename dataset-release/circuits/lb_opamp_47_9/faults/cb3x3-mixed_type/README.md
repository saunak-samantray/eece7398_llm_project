# cb3x3-mixed_type

**Circuit** `lb_opamp_47_9` | **category** combined | **difficulty** easy | **made by** combined_3 | **faults in this instance** 3

## What is broken

**Step 1: Structural — device deleted**

Target: `XDiodeTransistorNmos1:removed` in `dut.spice`

A device card is commented out. The device is gone: its bias path, its load, or its compensation disappears with it. Commenting rather than deleting keeps the change a single-line edit, which is what makes it exactly reversible.

```diff
- .subckt SimpleTwoStageOpAmp_SimpleOpAmp47_9 ibias in1 in2 out sourceNmos sourcePmos
XDiodeTransistorNmos1 inputVoltageBiasXXnXX2 inputVoltageBiasXXnXX2 outSourceVoltageBiasXXnXX2 outSourceVoltageBiasXXnXX2 sky130_fd_pr__nfet_01v8_lvt w={param_wDiodeTransistorNmos1} l={param_lDiodeTransistorNmos1} m={param_mDiodeTransistorNmos1} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ .subckt SimpleTwoStageOpAmp_SimpleOpAmp47_9 ibias in1 in2 out sourceNmos sourcePmos
```

**Step 2: Structural — device deleted**

Target: `XNormalTransistorPmos15:removed` in `dut.spice`

A device card is commented out. The device is gone: its bias path, its load, or its compensation disappears with it. Commenting rather than deleting keeps the change a single-line edit, which is what makes it exactly reversible.

```diff
- XNormalTransistorPmos14 inputVoltageBiasXXnXX2 ibias sourcePmos sourcePmos sky130_fd_pr__pfet_01v8_lvt w={param_wNormalTransistorPmos14} l={param_lNormalTransistorPmos14} m={param_mNormalTransistorPmos14} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
XNormalTransistorPmos15 inputVoltageBiasXXnXX1 ibias sourcePmos sourcePmos sky130_fd_pr__pfet_01v8_lvt w={param_wNormalTransistorPmos15} l={param_lNormalTransistorPmos15} m={param_mNormalTransistorPmos15} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XNormalTransistorPmos14 inputVoltageBiasXXnXX2 ibias sourcePmos sourcePmos sky130_fd_pr__pfet_01v8_lvt w={param_wNormalTransistorPmos14} l={param_lNormalTransistorPmos14} m={param_mNormalTransistorPmos14} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

**Step 3: Connectivity — one terminal moved to a different net**

Target: `XDiodeTransistorNmos4:bulk->outSourceVoltageBiasXXnXX1` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- XDiodeTransistorNmos4 outSourceVoltageBiasXXnXX2 outSourceVoltageBiasXXnXX2 sourceNmos sourceNmos sky130_fd_pr__nfet_01v8_lvt w={param_wDiodeTransistorNmos4} l={param_lDiodeTransistorNmos4} m={param_mDiodeTransistorNmos4} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XDiodeTransistorNmos4 outSourceVoltageBiasXXnXX2 outSourceVoltageBiasXXnXX2 sourceNmos outSourceVoltageBiasXXnXX1 sky130_fd_pr__nfet_01v8_lvt w={param_wDiodeTransistorNmos4} l={param_lDiodeTransistorNmos4} m={param_mDiodeTransistorNmos4} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

The two edits are applied **in this order**, and step 2 was generated against the netlist step 1 had already changed, so the pair is a real sequence rather than two independent edits. Reversal replays them backwards.

## Why this breaks the circuit

**`XDiodeTransistorNmos1`** is the diode-connected NMOS generating `inputVoltageBiasXXnXX2`, the cascode gate voltage for the first stage. The device is gone from the netlist entirely, so nothing converts the reference current into a gate voltage any more, so every branch that was biased from it loses its operating point. This is the failure that travels furthest from its cause: the symptom appears in the gain or the bandwidth, several stages away from the device that actually broke.

**`XNormalTransistorPmos15`** is the PMOS that feeds the `inputVoltageBiasXXnXX1` bias string. The device is gone from the netlist entirely, so the branch it fed loses its current. Whatever that branch was biasing — a cascode gate, a load, a second stage — is left sitting at whatever voltage leakage decides.

**`XDiodeTransistorNmos4`** is the diode-connected NMOS generating `outSourceVoltageBiasXXnXX2`, the gate voltage for the folded-node current sinks. The edit itself: bulk moved from `sourceNmos` to `outSourceVoltageBiasXXnXX1`. Only the body terminal moved. Nothing in the signal path is disconnected, which is what makes this one hard to spot by reading the netlist: the device still conducts, but its threshold now follows whatever that net does, and if the net sits at the wrong potential the body junction can forward-bias. The effect is a shift rather than a break — every current in the amplifier is derived from the voltage this device develops, so mis-sizing it scales the whole bias plan at once rather than changing one stage.

Those two edits are applied in order, and everything measured below is of the pair together. This page does not claim which of the two is responsible for which part of the shortfall — the dataset measured the combination, not the halves.

Measured on this instance: The faulty circuit produced no number at all for `gain_dB`, `ugf_Hz`, `pm_deg`, `swing_V` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XDiodeTransistorNmos1, XDiodeTransistorNmos4, XNormalTransistorPmos15 | nets involved: outSourceVoltageBiasXXnXX1, sourceNmos

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 47.82 | — | **FAILS** |
| `ugf_Hz` | > 2.90349e+08 | — | **FAILS** |
| `pm_deg` | > 47.053 | — | **FAILS** |
| `swing_V` | > 0.375 | — | **FAILS** |

Fails **4 of 4** visible specs at nominal: `gain_dB`, `ugf_Hz`, `pm_deg`, `swing_V`.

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

Reference SHA-256 `81e12966315ef3f4…` → faulty `af959ae27788aad3…`. `verify.py` at the top of this release re-applies the patch and checks both.
