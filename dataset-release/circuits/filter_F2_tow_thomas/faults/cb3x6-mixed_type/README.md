# cb3x6-mixed_type

**Circuit** `filter_F2_tow_thomas` | **category** combined | **difficulty** medium | **made by** combined_3 | **faults in this instance** 3

## What is broken

**Step 1: Connectivity — two terminals of one device swapped**

Target: `XNormalTransistorNmos7:drain<->gate` in `dut.spice`

Two pins of a single device are exchanged, for example drain with gate. The device is still present and still connected to the same set of nets, so a net-count check cannot see it, but the device is now doing a different job in the circuit.

```diff
- XNormalTransistorNmos7 out outInputVoltageBiasXXnXX1 outSourceVoltageBiasXXnXX1 outSourceVoltageBiasXXnXX1 sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos7} l={param_lNormalTransistorNmos7} m={param_mNormalTransistorNmos7} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XNormalTransistorNmos7 outInputVoltageBiasXXnXX1 out outSourceVoltageBiasXXnXX1 outSourceVoltageBiasXXnXX1 sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos7} l={param_lNormalTransistorNmos7} m={param_mNormalTransistorNmos7} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

**Step 2: Structural — passive deleted**

Target: `Rq1:removed` in `dut.spice`

A resistor or capacitor is commented out, removing a branch of the passive network.

```diff
- Rin in n1 795775.0
Rq1 n1 o1 1591550.0
+ Rin in n1 795775.0
```

**Step 3: Structural — passive deleted**

Target: `C2:removed` in `dut.spice`

A resistor or capacitor is commented out, removing a branch of the passive network.

```diff
- R2 o1 n2 318310.0
C2 n2 o2 1e-11
+ R2 o1 n2 318310.0
```

The two edits are applied **in this order**, and step 2 was generated against the netlist step 1 had already changed, so the pair is a real sequence rather than two independent edits. Reversal replays them backwards.

## Why this breaks the circuit

**`Rq1`** is the loss resistor across the first integrator; it is the component that sets `q`. The device is gone from the netlist entirely, so a branch of the RC network is open. The transfer function is set directly by these components, so removing one does not degrade the response — it replaces it with a different circuit's response.

**`C2`** is the integrating capacitor of the second integrator. The device is gone from the netlist entirely, so the capacitor that set part of the response is no longer there. The filter order or the section's Q changes outright, which moves the corner and the stopband together.

Those two edits are applied in order, and everything measured below is of the pair together. This page does not claim which of the two is responsible for which part of the shortfall — the dataset measured the combination, not the halves.

Measured on this instance: The faulty circuit produced no number at all for `peak_gain_dB`, `q`, `lp_dc_gain_dB` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: C2, Rq1

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `peak_gain_dB` | between 5 and 7 | — | **FAILS** |
| `f0_Hz` | between 47500 and 52500 | — | ok |
| `q` | between 4 and 6 | — | **FAILS** |
| `lp_dc_gain_dB` | between -9 and -7 | — | **FAILS** |

Fails **3 of 4** visible specs at nominal: `peak_gain_dB`, `q`, `lp_dc_gain_dB`.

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

Reference SHA-256 `5e928e3af05118ab…` → faulty `741dd36a0d87301c…`. `verify.py` at the top of this release re-applies the patch and checks both.
