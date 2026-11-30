# rb1-param-input-width

**Circuit** `lb_opamp_1_1` | **category** parameter | **difficulty** hard | **made by** rule_based | **faults in this instance** 1

## What is broken

**Parameter — device sizing scaled**

Target: `param_wNormalTransistorPmos6 x0.05` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wNormalTransistorPmos6=125.69
+ .param param_wNormalTransistorPmos6=6.28
```

## Why this breaks the circuit

**`XNormalTransistorPmos6`** is the `in2` half of the PMOS differential pair. The edit itself: param_wNormalTransistorPmos6 125.69 → 6.28. No connection changed; only a number did. The pair's transconductance changes. In these netlists the two input devices are sized by the same parameter, so the pair usually stays matched and what moves is gain and bandwidth rather than offset — the circuit page lists which devices share a size.

**`XNormalTransistorPmos7`** is the `in1` half of the PMOS differential pair. The edit itself: param_wNormalTransistorPmos7 125.69 → 6.28. No connection changed; only a number did. The pair's transconductance changes. In these netlists the two input devices are sized by the same parameter, so the pair usually stays matched and what moves is gain and bandwidth rather than offset — the circuit page lists which devices share a size.

Those two edits are applied in order, and everything measured below is of the pair together. This page does not claim which of the two is responsible for which part of the shortfall — the dataset measured the combination, not the halves.

Measured on this instance: `ugf_Hz` came out 5.99214e+07 where it needs to be above 1.02776e+08. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XNormalTransistorPmos6

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 55.018 | 58.7139 | ok |
| `ugf_Hz` | > 1.02776e+08 | 5.99214e+07 | **FAILS** |
| `pm_deg` | > 54.982 | 83.3269 | ok |
| `swing_V` | > 0.999 | 1.42753 | ok |

Fails **1 of 4** visible specs at nominal: `ugf_Hz`.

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

Reference SHA-256 `316259d4b890e3ea…` → faulty `cc30e5e2469f9574…`. `verify.py` at the top of this release re-applies the patch and checks both.
