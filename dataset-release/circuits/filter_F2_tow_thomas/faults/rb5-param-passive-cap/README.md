# rb5-param-passive-cap

**Circuit** `filter_F2_tow_thomas` | **category** parameter | **difficulty** medium | **made by** rule_based | **faults in this instance** 1

## What is broken

**Parameter — passive value scaled**

Target: `C1 value x4.0` in `dut.spice`

A resistor or capacitor value is multiplied by a factor. In a filter this moves the corner frequency or the Q directly, since the transfer function is built from these values; in a reference it changes a current-setting ratio.

```diff
- C1 n1 o1 1e-11
+ C1 n1 o1 4e-11
```

## Why this breaks the circuit

**`C1`** is the integrating capacitor of the first integrator. The edit itself: value 1e-11 → 4e-11. No connection changed; only a number did. The capacitor sets part of the transfer function directly, so its value moves the corner frequency, the Q, or both, with no feedback loop to absorb the error.

Measured on this instance: `f0_Hz` came out 25118.9 where it has to land between 47500 and 52500; `q` came out 10.0577 where it has to land between 4 and 6. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: C1

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `peak_gain_dB` | between 5 and 7 | 6.0773 | ok |
| `f0_Hz` | between 47500 and 52500 | 25118.9 | **FAILS** |
| `q` | between 4 and 6 | 10.0577 | **FAILS** |
| `lp_dc_gain_dB` | between -9 and -7 | -7.95793 | ok |

Fails **2 of 4** visible specs at nominal: `f0_Hz`, `q`.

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

Reference SHA-256 `5e928e3af05118ab…` → faulty `1b4321013afe2db6…`. `verify.py` at the top of this release re-applies the patch and checks both.
