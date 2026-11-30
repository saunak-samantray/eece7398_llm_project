# rb6-param-passive-res

**Circuit** `filter_F1_sallen_key_lp4` | **category** parameter | **difficulty** hard | **made by** rule_based | **faults in this instance** 1

## What is broken

**Parameter — passive value scaled**

Target: `R1a value x0.25` in `dut.spice`

A resistor or capacitor value is multiplied by a factor. In a filter this moves the corner frequency or the Q directly, since the transfer function is built from these values; in a reference it changes a current-setting ratio.

```diff
- R1a in s1a 10000.0
+ R1a in s1a 2500.0
```

## Why this breaks the circuit

**`R1a`** is the first series resistor of section one. The edit itself: value 10000 → 2500. No connection changed; only a number did. The RC product that sets the response changes. In a filter the component values *are* the transfer function, so a wrong resistor moves a corner frequency by exactly its own ratio.

Measured on this instance: `f3dB_Hz` came out 1.15147e+06 where it has to land between 950000 and 1.05e+06. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: R1a

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_10k_dB` | between -0.3 and 0.3 | -0.00550892 | ok |
| `f3dB_Hz` | between 950000 and 1.05e+06 | 1.15147e+06 | **FAILS** |
| `att_5M_dB` | < -45 | -45.6571 | ok |

Fails **1 of 3** visible specs at nominal: `f3dB_Hz`.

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
| `faulty_dut.spice` | the broken file as the agent receives it |

Reference SHA-256 `5afcf9619162e56a…` → faulty `5fc59fe6c00fa8ea…`. `verify.py` at the top of this release re-applies the patch and checks both.
