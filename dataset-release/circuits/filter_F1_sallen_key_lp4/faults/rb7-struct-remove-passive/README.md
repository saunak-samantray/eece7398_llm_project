# rb7-struct-remove-passive

**Circuit** `filter_F1_sallen_key_lp4` | **category** structural | **difficulty** medium | **made by** rule_based | **faults in this instance** 1

## What is broken

**Structural — passive deleted**

Target: `C2g:removed` in `dut.spice`

A resistor or capacitor is commented out, removing a branch of the passive network.

```diff
- C2f s2a o2 4.159037e-11
C2g s2b 0 6.090423e-12
+ C2f s2a o2 4.159037e-11
```

## Why this breaks the circuit

**`C2g`** is the grounded capacitor of section two. The device is gone from the netlist entirely, so the capacitor that set part of the response is no longer there. The filter order or the section's Q changes outright, which moves the corner and the stopband together.

Measured on this instance: `f3dB_Hz` came out 718544 where it has to land between 950000 and 1.05e+06; `att_5M_dB` came out -27.2976 where it needs to be below -45. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: C2g

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_10k_dB` | between -0.3 and 0.3 | -0.00637508 | ok |
| `f3dB_Hz` | between 950000 and 1.05e+06 | 718544 | **FAILS** |
| `att_5M_dB` | < -45 | -27.2976 | **FAILS** |

Fails **2 of 3** visible specs at nominal: `f3dB_Hz`, `att_5M_dB`.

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

Reference SHA-256 `5afcf9619162e56a…` → faulty `49b6409ccb82f738…`. `verify.py` at the top of this release re-applies the patch and checks both.
