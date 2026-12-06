# cb3x2-same_type

**Circuit** `lb_opamp_47_9` | **category** combined | **difficulty** medium | **made by** combined_3 | **faults in this instance** 3

## What is broken

**Step 1: Parameter — device sizing scaled**

Target: `param_wNormalTransistorPmos21 x0.05` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wNormalTransistorPmos21=165.58
+ .param param_wNormalTransistorPmos21=8.28
```

**Step 2: Parameter — device sizing scaled**

Target: `param_wNormalTransistorNmos11 x0.1` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wNormalTransistorNmos11=290.68
+ .param param_wNormalTransistorNmos11=29.07
```

**Step 3: Parameter — device sizing scaled**

Target: `param_wNormalTransistorPmos20 x0.1` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wNormalTransistorPmos20=484.45
+ .param param_wNormalTransistorPmos20=48.45
```

The two edits are applied **in this order**, and step 2 was generated against the netlist step 1 had already changed, so the pair is a real sequence rather than two independent edits. Reversal replays them backwards.

## Why this breaks the circuit

**`XNormalTransistorNmos11`** is the current sink under `FirstStageYsourceGCC1`, the folded node on the `in1` side. The edit itself: param_wNormalTransistorNmos11 290.68 → 29.07. No connection changed; only a number did. The current pulled out of the folded node changes, so the balance between what the input pair delivers and what the sink removes is off, and the stage's quiescent point moves.

**`XNormalTransistorPmos20`** is the top device of the PMOS load stack on the `in2` side. The edit itself: param_wNormalTransistorPmos20 484.45 → 48.45. No connection changed; only a number did. The top of the load stack changes drive, moving the current the whole stack passes.

**`XNormalTransistorPmos21`** is the `in1` half of the PMOS differential pair. The edit itself: param_wNormalTransistorPmos21 165.58 → 8.28. No connection changed; only a number did. The pair's transconductance changes. In these netlists the two input devices are sized by the same parameter, so the pair usually stays matched and what moves is gain and bandwidth rather than offset — the circuit page lists which devices share a size.

Those two edits are applied in order, and everything measured below is of the pair together. This page does not claim which of the two is responsible for which part of the shortfall — the dataset measured the combination, not the halves.

Measured on this instance: The faulty circuit produced no number at all for `gain_dB`, `ugf_Hz`, `swing_V` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XNormalTransistorNmos11, XNormalTransistorPmos20, XNormalTransistorPmos21

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 47.82 | — | **FAILS** |
| `ugf_Hz` | > 2.90349e+08 | — | **FAILS** |
| `pm_deg` | > 47.053 | — | ok |
| `swing_V` | > 0.375 | — | **FAILS** |

Fails **3 of 4** visible specs at nominal: `gain_dB`, `ugf_Hz`, `swing_V`.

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

Reference SHA-256 `f7ffc6869165f76c…` → faulty `a6cf99cf02e55f45…`. `verify.py` at the top of this release re-applies the patch and checks both.
