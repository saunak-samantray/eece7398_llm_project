# bm-ormalTransistorPmos8-x0.6

**Circuit** `lb_opamp_1_1` | **category** parameter | **difficulty** hard | **made by** mismatch | **faults in this instance** 1

## What is broken

**Parameter — matched pair broken**

Target: `param_lNormalTransistorPmos8 unmatched from param_lDiodeTransistorPmos2 (x0.6)` in `params.cir`

Two devices that must be identical are given different sizes: the alias that used to point at a shared master value is replaced by a literal that differs from it. This is the mismatch bug a layout or a schematic edit introduces in real work. It often moves no visible gain or bandwidth number at all while shifting input offset, which is exactly why the hidden test suite measures offset.

```diff
- .param param_lNormalTransistorPmos8=param_lDiodeTransistorPmos2
+ .param param_lNormalTransistorPmos8=0.70
```

## Why this breaks the circuit

**`XNormalTransistorPmos8`** is the tail current source feeding the input pair. The edit itself: param_lNormalTransistorPmos8 1.17 → 0.7. No connection changed; only a number did. The tail current changes, and with it the input pair's transconductance. Gain and unity-gain frequency both follow it, and the compensation that was matched to the old transconductance is no longer matched to the new one.

Measured on this instance: `pm_deg` came out 53.5844 where it needs to be above 54.982.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XNormalTransistorPmos8

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 55.018 | 62.1347 | ok |
| `ugf_Hz` | > 1.02776e+08 | 3.00024e+08 | ok |
| `pm_deg` | > 54.982 | 53.5844 | **FAILS** |
| `swing_V` | > 0.999 | 1.4752 | ok |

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

Reference SHA-256 `316259d4b890e3ea…` → faulty `e48e99b819a88e11…`. `verify.py` at the top of this release re-applies the patch and checks both.
