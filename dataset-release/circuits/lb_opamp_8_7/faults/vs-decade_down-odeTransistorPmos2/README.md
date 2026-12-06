# vs-decade_down-odeTransistorPmos2

**Circuit** `lb_opamp_8_7` | **category** parameter | **difficulty** hard | **made by** value_shape | **faults in this instance** 1

## What is broken

**Parameter — device sizing scaled**

Target: `param_wDiodeTransistorPmos2 x0.1` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wDiodeTransistorPmos2=155.71
+ .param param_wDiodeTransistorPmos2=15.57
```

## Why this breaks the circuit

**`XDiodeTransistorPmos2`** is the diode side of the PMOS mirror that loads the first stage. The edit itself: param_wDiodeTransistorPmos2 155.71 → 15.57. No connection changed; only a number did. The load's reference device is mis-sized, so the mirror ratio is wrong and the stage carries a different current than the design intended.

Measured on this instance: The faulty circuit produced no number at all for `swing_V` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XDiodeTransistorPmos2

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 39.822 | 51.1468 | ok |
| `ugf_Hz` | > 4.31129e+07 | 7.56191e+07 | ok |
| `pm_deg` | > 45.152 | 430.725 | ok |
| `swing_V` | > 0.582 | — | **FAILS** |

Fails **1 of 4** visible specs at nominal: `swing_V`.

Across the 9 supply/temperature points it fails at **4 of 9** — so a check at nominal alone would not see it at every corner.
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

Reference SHA-256 `98ee724ad1cc6e43…` → faulty `d9dbe22ac72ea471…`. `verify.py` at the top of this release re-applies the patch and checks both.
