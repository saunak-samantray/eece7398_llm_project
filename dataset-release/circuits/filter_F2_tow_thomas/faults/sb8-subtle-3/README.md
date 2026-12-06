# sb8-subtle-3

**Circuit** `filter_F2_tow_thomas` | **category** combined | **difficulty** hard | **made by** subtle_chain | **faults in this instance** 3

## What is broken

**Step 1: Parameter — device sizing scaled**

Target: `param_wNormalTransistorPmos19 x1.5` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wNormalTransistorPmos19=406.24
+ .param param_wNormalTransistorPmos19=609.36
```

**Step 2: Parameter — device sizing scaled**

Target: `param_lNormalTransistorPmos15 x1.5` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_lNormalTransistorPmos15=7.87
+ .param param_lNormalTransistorPmos15=11.80
```

**Step 3: Parameter — device sizing scaled**

Target: `param_wNormalTransistorPmos15 x0.6666666666666666` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wNormalTransistorPmos15=65.16
+ .param param_wNormalTransistorPmos15=43.44
```

The two edits are applied **in this order**, and step 2 was generated against the netlist step 1 had already changed, so the pair is a real sequence rather than two independent edits. Reversal replays them backwards.

## Why this breaks the circuit

**`XNormalTransistorPmos15`** is the output side of the first stage's PMOS mirror load, delivering current into `outFirstStage`. The edit itself: param_lNormalTransistorPmos15 7.87 → 11.8; param_wNormalTransistorPmos15 65.16 → 43.44. No connection changed; only a number did. The output side of the mirror no longer matches the reference side, so the load delivers the wrong current and the stage's operating point moves off centre.

Those two edits are applied in order, and everything measured below is of the pair together. This page does not claim which of the two is responsible for which part of the shortfall — the dataset measured the combination, not the halves.

Measured on this instance: The faulty circuit produced no number at all for `peak_gain_dB` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: (a sizing parameter, no topology change)

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `peak_gain_dB` | between 5 and 7 | — | **FAILS** |
| `f0_Hz` | between 47500 and 52500 | — | ok |
| `q` | between 4 and 6 | — | ok |
| `lp_dc_gain_dB` | between -9 and -7 | — | ok |

Fails **1 of 4** visible specs at nominal: `peak_gain_dB`.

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
| `faulty_params.cir` | the broken file as the agent receives it |

Reference SHA-256 `1e95320eb897f246…` → faulty `16787da678b5f00e…`. `verify.py` at the top of this release re-applies the patch and checks both.
