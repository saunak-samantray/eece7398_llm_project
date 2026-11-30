# cb1-combined

**Circuit** `lb_opamp_43_9` | **category** combined | **difficulty** easy | **made by** combined | **faults in this instance** 2

## What is broken

**Step 1: Parameter — device sizing scaled**

Target: `param_wNormalTransistorNmos11 x0.1` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wNormalTransistorNmos11=203.46
+ .param param_wNormalTransistorNmos11=20.35
```

**Step 2: Parameter — device sizing scaled**

Target: `param_wNormalTransistorPmos17 x0.05` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wNormalTransistorPmos17=194.96
+ .param param_wNormalTransistorPmos17=9.75
```

The two edits are applied **in this order**, and step 2 was generated against the netlist step 1 had already changed, so the pair is a real sequence rather than two independent edits. Reversal replays them backwards.

## Why this breaks the circuit

**`XNormalTransistorNmos11`** is the current sink under `FirstStageYsourceGCC2`, the folded node on the `in2` side. The edit itself: param_wNormalTransistorNmos11 203.46 → 20.35. No connection changed; only a number did. The current pulled out of the folded node changes, so the balance between what the input pair delivers and what the sink removes is off, and the stage's quiescent point moves.

**`XNormalTransistorPmos17`** is the `in1` half of the PMOS differential pair. The edit itself: param_wNormalTransistorPmos17 194.96 → 9.75. No connection changed; only a number did. The pair's transconductance changes. In these netlists the two input devices are sized by the same parameter, so the pair usually stays matched and what moves is gain and bandwidth rather than offset — the circuit page lists which devices share a size.

Those two edits are applied in order, and everything measured below is of the pair together. This page does not claim which of the two is responsible for which part of the shortfall — the dataset measured the combination, not the halves.

Measured on this instance: `gain_dB` came out -67.2948 where it needs to be above 75.106; `swing_V` came out 0.00030846 where it needs to be above 0.734. It also produced no number at all for `ugf_Hz`, `pm_deg` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XNormalTransistorNmos11, XNormalTransistorPmos17

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 75.106 | -67.2948 | **FAILS** |
| `ugf_Hz` | > 1.47529e+07 | — | **FAILS** |
| `pm_deg` | > 50.283 | — | **FAILS** |
| `swing_V` | > 0.734 | 0.00030846 | **FAILS** |

Fails **4 of 4** visible specs at nominal: `gain_dB`, `ugf_Hz`, `pm_deg`, `swing_V`.

Across the nine supply/temperature points it fails at **9 of 9** — it fails everywhere.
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
| `faulty_params.cir` | the broken file as the agent receives it |

Reference SHA-256 `1e95320eb897f246…` → faulty `31dbe365edaa2ae6…`. `verify.py` at the top of this release re-applies the patch and checks both.
