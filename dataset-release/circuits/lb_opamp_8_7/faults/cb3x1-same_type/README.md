# cb3x1-same_type

**Circuit** `lb_opamp_8_7` | **category** combined | **difficulty** medium | **made by** combined_3 | **faults in this instance** 3

## What is broken

**Step 1: Parameter — device sizing scaled**

Target: `param_wNormalTransistorNmos5 x0.05` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wNormalTransistorNmos5=344.32
+ .param param_wNormalTransistorNmos5=17.22
```

**Step 2: Parameter — device sizing scaled**

Target: `param_wNormalTransistorNmos6 x0.1` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wNormalTransistorNmos6=148.81
+ .param param_wNormalTransistorNmos6=14.88
```

**Step 3: Parameter — device sizing scaled**

Target: `param_lDiodeTransistorPmos2 x0.1` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_lDiodeTransistorPmos2=7.16
+ .param param_lDiodeTransistorPmos2=0.72
```

The two edits are applied **in this order**, and step 2 was generated against the netlist step 1 had already changed, so the pair is a real sequence rather than two independent edits. Reversal replays them backwards.

## Why this breaks the circuit

**`XDiodeTransistorPmos2`** is the diode side of the PMOS mirror that loads the first stage. The edit itself: param_lDiodeTransistorPmos2 7.16 → 0.72. No connection changed; only a number did. The load's reference device is mis-sized, so the mirror ratio is wrong and the stage carries a different current than the design intended.

**`XNormalTransistorNmos5`** is the `in1` half of the NMOS differential pair. The edit itself: param_wNormalTransistorNmos5 344.32 → 17.22. No connection changed; only a number did. The pair's transconductance changes. In these netlists the two input devices are sized by the same parameter, so the pair usually stays matched and what moves is gain and bandwidth rather than offset — the circuit page lists which devices share a size.

**`XNormalTransistorNmos6`** is the tail current sink under the input pair. The edit itself: param_wNormalTransistorNmos6 148.81 → 14.88. No connection changed; only a number did. The tail current changes, and with it the input pair's transconductance. Gain and unity-gain frequency both follow it, and the compensation that was matched to the old transconductance is no longer matched to the new one.

Those two edits are applied in order, and everything measured below is of the pair together. This page does not claim which of the two is responsible for which part of the shortfall — the dataset measured the combination, not the halves.

Measured on this instance: The faulty circuit produced no number at all for `gain_dB`, `ugf_Hz` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XDiodeTransistorPmos2, XNormalTransistorNmos5, XNormalTransistorNmos6

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 39.822 | — | **FAILS** |
| `ugf_Hz` | > 4.31129e+07 | — | **FAILS** |
| `pm_deg` | > 45.152 | — | ok |
| `swing_V` | > 0.582 | — | ok |

Fails **2 of 4** visible specs at nominal: `gain_dB`, `ugf_Hz`.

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

Reference SHA-256 `98ee724ad1cc6e43…` → faulty `dc9613eaa80c7be5…`. `verify.py` at the top of this release re-applies the patch and checks both.
