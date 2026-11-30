# fz5-parameter

**Circuit** `lb_opamp_47_9` | **category** parameter | **difficulty** hard | **made by** fuzzed | **faults in this instance** 1

## What is broken

**Parameter — device sizing scaled**

Target: `param_wNormalTransistorPmos20 x0.1` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wNormalTransistorPmos20=484.45
+ .param param_wNormalTransistorPmos20=48.45
```

## Why this breaks the circuit

**`XNormalTransistorPmos20`** is the top device of the PMOS load stack on the `in2` side. The edit itself: param_wNormalTransistorPmos20 484.45 → 48.45. No connection changed; only a number did. The top of the load stack changes drive, moving the current the whole stack passes.

Measured on this instance: `pm_deg` came out 43.5263 where it needs to be above 47.053. It fails at **8 of the 9** supply/temperature points, so a check at the nominal point alone would sometimes be measuring a circuit that passes.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XNormalTransistorPmos20

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 47.82 | 57.459 | ok |
| `ugf_Hz` | > 2.90349e+08 | 5.55488e+08 | ok |
| `pm_deg` | > 47.053 | 43.5263 | **FAILS** |
| `swing_V` | > 0.375 | 0.596966 | ok |

Fails **1 of 4** visible specs at nominal: `pm_deg`.

Across the nine supply/temperature points it fails at **8 of 9** — so a check at nominal alone would not see it at every corner.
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

Reference SHA-256 `f7ffc6869165f76c…` → faulty `b98f6b0457a8dfd2…`. `verify.py` at the top of this release re-applies the patch and checks both.
