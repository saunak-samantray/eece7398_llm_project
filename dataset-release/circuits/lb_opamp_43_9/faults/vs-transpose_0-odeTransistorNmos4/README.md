# vs-transpose_0-odeTransistorNmos4

**Circuit** `lb_opamp_43_9` | **category** parameter | **difficulty** medium | **made by** value_shape | **faults in this instance** 1

## What is broken

**Parameter — device sizing scaled**

Target: `param_wDiodeTransistorNmos4 x0.2089650626235992` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wDiodeTransistorNmos4=91.02
+ .param param_wDiodeTransistorNmos4=19.02
```

## Why this breaks the circuit

Measured on this instance: `gain_dB` came out 42.7415 where it needs to be above 75.106; `ugf_Hz` came out 5.84863e+06 where it needs to be above 1.47529e+07; `swing_V` came out 0.691686 where it needs to be above 0.734.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XDiodeTransistorNmos4

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 75.106 | 42.7415 | **FAILS** |
| `ugf_Hz` | > 1.47529e+07 | 5.84863e+06 | **FAILS** |
| `pm_deg` | > 50.283 | 78.0353 | ok |
| `swing_V` | > 0.734 | 0.691686 | **FAILS** |

Fails **3 of 4** visible specs at nominal: `gain_dB`, `ugf_Hz`, `swing_V`.

Across the 9 supply/temperature points it fails at **9 of 9** — it fails everywhere.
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

Reference SHA-256 `1e95320eb897f246…` → faulty `38711f7afac4743e…`. `verify.py` at the top of this release re-applies the patch and checks both.
