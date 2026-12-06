# cb3x2-mixed_type

**Circuit** `filter_F1_sallen_key_lp4` | **category** combined | **difficulty** medium | **made by** combined_3 | **faults in this instance** 3

## What is broken

**Step 1: Connectivity — two terminals of one device swapped**

Target: `XNormalTransistorNmos3:drain<->gate` in `dut.spice`

Two pins of a single device are exchanged, for example drain with gate. The device is still present and still connected to the same set of nets, so a net-count check cannot see it, but the device is now doing a different job in the circuit.

```diff
- XNormalTransistorNmos3 out outFirstStage sourceNmos sourceNmos sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos3} l={param_lNormalTransistorNmos3} m={param_mNormalTransistorNmos3} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XNormalTransistorNmos3 outFirstStage out sourceNmos sourceNmos sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos3} l={param_lNormalTransistorNmos3} m={param_mNormalTransistorNmos3} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

**Step 2: Parameter — passive value scaled**

Target: `C1f value x4.0` in `dut.spice`

A resistor or capacitor value is multiplied by a factor. In a filter this moves the corner frequency or the Q directly, since the transfer function is built from these values; in a reference it changes a current-setting ratio.

```diff
- C1f s1a o1 1.722693e-11
+ C1f s1a o1 6.890772e-11
```

**Step 3: Parameter — passive value scaled**

Target: `R1a value x0.25` in `dut.spice`

A resistor or capacitor value is multiplied by a factor. In a filter this moves the corner frequency or the Q directly, since the transfer function is built from these values; in a reference it changes a current-setting ratio.

```diff
- R1a in s1a 10000.0
+ R1a in s1a 2500.0
```

The two edits are applied **in this order**, and step 2 was generated against the netlist step 1 had already changed, so the pair is a real sequence rather than two independent edits. Reversal replays them backwards.

## Why this breaks the circuit

**`C1f`** is the feedback capacitor of section one — the component that makes the section second-order and sets its Q. The edit itself: value 1.72269e-11 → 6.89077e-11. No connection changed; only a number did. The capacitor sets part of the transfer function directly, so its value moves the corner frequency, the Q, or both, with no feedback loop to absorb the error.

**`R1a`** is the first series resistor of section one. The edit itself: value 10000 → 2500. No connection changed; only a number did. The RC product that sets the response changes. In a filter the component values *are* the transfer function, so a wrong resistor moves a corner frequency by exactly its own ratio.

Those two edits are applied in order, and everything measured below is of the pair together. This page does not claim which of the two is responsible for which part of the shortfall — the dataset measured the combination, not the halves.

Measured on this instance: The faulty circuit produced no number at all for `gain_10k_dB`, `f3dB_Hz`, `att_5M_dB` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: C1f, R1a

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_10k_dB` | between -0.3 and 0.3 | — | **FAILS** |
| `f3dB_Hz` | between 950000 and 1.05e+06 | — | **FAILS** |
| `att_5M_dB` | < -45 | — | **FAILS** |

Fails **3 of 3** visible specs at nominal: `gain_10k_dB`, `f3dB_Hz`, `att_5M_dB`.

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

Reference SHA-256 `5afcf9619162e56a…` → faulty `b14518a8a3ba85ad…`. `verify.py` at the top of this release re-applies the patch and checks both.
