# vs-transpose_0-odeTransistorNmos3

**Circuit** `lb_opamp_47_9` | **category** parameter | **difficulty** hard | **made by** value_shape | **faults in this instance** 1

## What is broken

**Parameter — device sizing scaled**

Target: `param_lDiodeTransistorNmos3 x7.000000000000001` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_lDiodeTransistorNmos3=0.15
+ .param param_lDiodeTransistorNmos3=1.05
```

## Why this breaks the circuit

Measured on this instance: `pm_deg` came out 42.3729 where it needs to be above 47.053.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XDiodeTransistorNmos3

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 47.82 | 58.2364 | ok |
| `ugf_Hz` | > 2.90349e+08 | 5.69023e+08 | ok |
| `pm_deg` | > 47.053 | 42.3729 | **FAILS** |
| `swing_V` | > 0.375 | 0.842815 | ok |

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

Reference SHA-256 `f7ffc6869165f76c…` → faulty `d8404bc7b0f10a27…`. `verify.py` at the top of this release re-applies the patch and checks both.
