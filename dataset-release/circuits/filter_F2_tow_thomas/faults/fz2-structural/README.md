# fz2-structural

**Circuit** `filter_F2_tow_thomas` | **category** structural | **difficulty** medium | **made by** fuzzed | **faults in this instance** 1

## What is broken

**Structural — passive deleted**

Target: `Rq1:removed` in `dut.spice`

A resistor or capacitor is commented out, removing a branch of the passive network.

```diff
- Rin in n1 795775.0
Rq1 n1 o1 1591550.0
+ Rin in n1 795775.0
```

## Why this breaks the circuit

**`Rq1`** is the loss resistor across the first integrator; it is the component that sets `q`. The device is gone from the netlist entirely, so a branch of the RC network is open. The transfer function is set directly by these components, so removing one does not degrade the response — it replaces it with a different circuit's response.

Measured on this instance: `peak_gain_dB` came out 35.1347 where it has to land between 5 and 7; `q` came out 90.1142 where it has to land between 4 and 6. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: Rq1

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `peak_gain_dB` | between 5 and 7 | 35.1347 | **FAILS** |
| `f0_Hz` | between 47500 and 52500 | 50118.7 | ok |
| `q` | between 4 and 6 | 90.1142 | **FAILS** |
| `lp_dc_gain_dB` | between -9 and -7 | -7.95795 | ok |

Fails **2 of 4** visible specs at nominal: `peak_gain_dB`, `q`.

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
| `faulty_dut.spice` | the broken file as the agent receives it |

Reference SHA-256 `5e928e3af05118ab…` → faulty `e9a685fcd45e199d…`. `verify.py` at the top of this release re-applies the patch and checks both.
