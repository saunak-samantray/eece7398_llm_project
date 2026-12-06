# bmlit-DiodeTransistorNmos1-x1.6

**Circuit** `lb_opamp_8_7` | **category** parameter | **difficulty** hard | **made by** mismatch | **faults in this instance** 1

## What is broken

**Parameter — device sizing scaled**

Target: `param_lDiodeTransistorNmos1 x1.6` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_lDiodeTransistorNmos1=0.73
+ .param param_lDiodeTransistorNmos1=1.17
```

## Why this breaks the circuit

**`XDiodeTransistorNmos1`** is the diode-connected NMOS that turns the `ibias` current into the gate voltage for the tail and the output load. The edit itself: param_lDiodeTransistorNmos1 0.73 → 1.17. No connection changed; only a number did. Every current in the amplifier is derived from the voltage this device develops, so mis-sizing it scales the whole bias plan at once rather than changing one stage.

Measured on this instance: `gain_dB` came out 33.6074 where it needs to be above 39.822.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XDiodeTransistorNmos1

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 39.822 | 33.6074 | **FAILS** |
| `ugf_Hz` | > 4.31129e+07 | 9.15508e+07 | ok |
| `pm_deg` | > 45.152 | 51.1493 | ok |
| `swing_V` | > 0.582 | 0.807487 | ok |

Fails **1 of 4** visible specs at nominal: `gain_dB`.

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

Reference SHA-256 `98ee724ad1cc6e43…` → faulty `5a17470d727fddb5…`. `verify.py` at the top of this release re-applies the patch and checks both.
