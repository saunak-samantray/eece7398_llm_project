# vs-transpose_0-odeTransistorNmos1

**Circuit** `lb_opamp_1_1` | **category** parameter | **difficulty** hard | **made by** value_shape | **faults in this instance** 1

## What is broken

**Parameter — device sizing scaled**

Target: `param_wDiodeTransistorNmos1 x0.10458155769645314` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wDiodeTransistorNmos1=603.07
+ .param param_wDiodeTransistorNmos1=63.07
```

## Why this breaks the circuit

**`XDiodeTransistorNmos1`** is the diode side of the NMOS current mirror that loads the first stage. The edit itself: param_wDiodeTransistorNmos1 603.07 → 63.07. No connection changed; only a number did. The load's reference device is mis-sized, so the mirror ratio is wrong and the stage carries a different current than the design intended.

**`XNormalTransistorNmos4`** is the output side of the first stage's NMOS mirror load. The edit itself: param_wNormalTransistorNmos4 603.07 → 63.07. No connection changed; only a number did. The output side of the mirror no longer matches the reference side, so the load delivers the wrong current and the stage's operating point moves off centre.

Those two edits are applied in order, and everything measured below is of the pair together. This page does not claim which of the two is responsible for which part of the shortfall — the dataset measured the combination, not the halves.

Measured on this instance: `pm_deg` came out 51.1756 where it needs to be above 54.982.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XDiodeTransistorNmos1

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 55.018 | 63.3046 | ok |
| `ugf_Hz` | > 1.02776e+08 | 2.35324e+08 | ok |
| `pm_deg` | > 54.982 | 51.1756 | **FAILS** |
| `swing_V` | > 0.999 | 1.49348 | ok |

Fails **1 of 4** visible specs at nominal: `pm_deg`.

Across the 9 supply/temperature points it fails at **8 of 9** — so a check at nominal alone would not see it at every corner.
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

Reference SHA-256 `316259d4b890e3ea…` → faulty `3d34505fb06f32db…`. `verify.py` at the top of this release re-applies the patch and checks both.
