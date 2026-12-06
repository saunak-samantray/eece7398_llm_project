# sb2-subtle-1

**Circuit** `filter_F2_tow_thomas` | **category** parameter | **difficulty** medium | **made by** subtle_single | **faults in this instance** 1

## What is broken

**Parameter — passive value scaled**

Target: `Rq1 value x1.5` in `dut.spice`

A resistor or capacitor value is multiplied by a factor. In a filter this moves the corner frequency or the Q directly, since the transfer function is built from these values; in a reference it changes a current-setting ratio.

```diff
- Rq1 n1 o1 1591550.0
+ Rq1 n1 o1 2387325.0
```

## Why this breaks the circuit

**`Rq1`** is the loss resistor across the first integrator; it is the component that sets `q`. The edit itself: value 1.59155e+06 → 2.38732e+06. No connection changed; only a number did. The RC product that sets the response changes. In a filter the component values *are* the transfer function, so a wrong resistor moves a corner frequency by exactly its own ratio.

Measured on this instance: The faulty circuit produced no number at all for `peak_gain_dB`, `q` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: Rq1

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `peak_gain_dB` | between 5 and 7 | — | **FAILS** |
| `f0_Hz` | between 47500 and 52500 | — | ok |
| `q` | between 4 and 6 | — | **FAILS** |
| `lp_dc_gain_dB` | between -9 and -7 | — | ok |

Fails **2 of 4** visible specs at nominal: `peak_gain_dB`, `q`.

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

Reference SHA-256 `5e928e3af05118ab…` → faulty `6c318941e6ba4a20…`. `verify.py` at the top of this release re-applies the patch and checks both.
