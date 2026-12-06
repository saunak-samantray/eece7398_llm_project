# sb7-subtle-3

**Circuit** `lb_opamp_8_7` | **category** combined | **difficulty** hard | **made by** subtle_chain | **faults in this instance** 3

## What is broken

**Step 1: Parameter — device sizing scaled**

Target: `param_wNormalTransistorNmos3 x0.6666666666666666` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wNormalTransistorNmos3=829.99
+ .param param_wNormalTransistorNmos3=553.33
```

**Step 2: Parameter — device sizing scaled**

Target: `param_lNormalTransistorPmos8 x0.6666666666666666` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_lNormalTransistorPmos8=7.16
+ .param param_lNormalTransistorPmos8=4.77
```

**Step 3: Parameter — device sizing scaled**

Target: `param_lDiodeTransistorPmos2 x0.6666666666666666` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_lDiodeTransistorPmos2=7.16
+ .param param_lDiodeTransistorPmos2=4.77
```

The two edits are applied **in this order**, and step 2 was generated against the netlist step 1 had already changed, so the pair is a real sequence rather than two independent edits. Reversal replays them backwards.

## Why this breaks the circuit

**`XDiodeTransistorPmos2`** is the diode side of the PMOS mirror that loads the first stage. The edit itself: param_lDiodeTransistorPmos2 7.16 → 4.77. No connection changed; only a number did. The load's reference device is mis-sized, so the mirror ratio is wrong and the stage carries a different current than the design intended.

**`XNormalTransistorNmos3`** is the current-source load of the second stage. The edit itself: param_wNormalTransistorNmos3 829.99 → 553.33. No connection changed; only a number did. The current the second stage works against changes, shifting the output operating point and the swing available before the device leaves saturation.

**`XNormalTransistorPmos8`** is the output side of the first stage's PMOS mirror load. The edit itself: param_lNormalTransistorPmos8 7.16 → 4.77. No connection changed; only a number did. The output side of the mirror no longer matches the reference side, so the load delivers the wrong current and the stage's operating point moves off centre.

Those two edits are applied in order, and everything measured below is of the pair together. This page does not claim which of the two is responsible for which part of the shortfall — the dataset measured the combination, not the halves.

Measured on this instance: The faulty circuit produced no number at all for `pm_deg` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XDiodeTransistorPmos2, XNormalTransistorNmos3, XNormalTransistorPmos8

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 39.822 | — | ok |
| `ugf_Hz` | > 4.31129e+07 | — | ok |
| `pm_deg` | > 45.152 | — | **FAILS** |
| `swing_V` | > 0.582 | — | ok |

Fails **1 of 4** visible specs at nominal: `pm_deg`.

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

Reference SHA-256 `98ee724ad1cc6e43…` → faulty `4530b5613f2cf1b2…`. `verify.py` at the top of this release re-applies the patch and checks both.
