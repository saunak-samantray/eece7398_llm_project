# vs-decade_up-odeTransistorPmos2-0040

**Circuit** `lb_opamp_1_1` | **category** parameter | **difficulty** hard | **made by** value_shape | **faults in this instance** 1

## What is broken

**Parameter — device sizing scaled**

Target: `param_wDiodeTransistorPmos2 x10.0` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wDiodeTransistorPmos2=6.22
+ .param param_wDiodeTransistorPmos2=62.20
```

## Why this breaks the circuit

**`XDiodeTransistorPmos2`** is the diode-connected PMOS that turns the `ibias` current into the gate voltage the tail and the output load are both biased from. The edit itself: param_wDiodeTransistorPmos2 6.22 → 62.2. No connection changed; only a number did. Every current in the amplifier is derived from the voltage this device develops, so mis-sizing it scales the whole bias plan at once rather than changing one stage.

Measured on this instance: `ugf_Hz` came out 3.0757e+07 where it needs to be above 1.02776e+08.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XDiodeTransistorPmos2

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 55.018 | 59.181 | ok |
| `ugf_Hz` | > 1.02776e+08 | 3.0757e+07 | **FAILS** |
| `pm_deg` | > 54.982 | 63.4781 | ok |
| `swing_V` | > 0.999 | 1.57379 | ok |

Fails **1 of 4** visible specs at nominal: `ugf_Hz`.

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

Reference SHA-256 `316259d4b890e3ea…` → faulty `3d8ffd3d87f3cfd0…`. `verify.py` at the top of this release re-applies the patch and checks both.
