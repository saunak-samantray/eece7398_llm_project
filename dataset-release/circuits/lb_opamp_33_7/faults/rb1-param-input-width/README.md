# rb1-param-input-width

**Circuit** `lb_opamp_33_7` | **category** parameter | **difficulty** medium | **made by** rule_based | **faults in this instance** 1

## What is broken

**Parameter — device sizing scaled**

Target: `param_wNormalTransistorNmos10 x0.05` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wNormalTransistorNmos10=738.24
+ .param param_wNormalTransistorNmos10=36.91
```

## Why this breaks the circuit

**`XNormalTransistorNmos10`** is the `in1` half of the NMOS differential pair. The edit itself: param_wNormalTransistorNmos10 738.24 → 36.91. No connection changed; only a number did. The pair's transconductance changes. In these netlists the two input devices are sized by the same parameter, so the pair usually stays matched and what moves is gain and bandwidth rather than offset — the circuit page lists which devices share a size.

Measured on this instance: `gain_dB` came out 33.1406 where it needs to be above 38.232; `pm_deg` came out 44.3976 where it needs to be above 54.007. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XNormalTransistorNmos10

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 38.232 | 33.1406 | **FAILS** |
| `ugf_Hz` | > 2.11223e+07 | 2.1914e+07 | ok |
| `pm_deg` | > 54.007 | 44.3976 | **FAILS** |
| `swing_V` | > 0.723 | 1.11855 | ok |

Fails **2 of 4** visible specs at nominal: `gain_dB`, `pm_deg`.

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

Reference SHA-256 `339188714a959a53…` → faulty `4f0bb6bcae73a3e6…`. `verify.py` at the top of this release re-applies the patch and checks both.
