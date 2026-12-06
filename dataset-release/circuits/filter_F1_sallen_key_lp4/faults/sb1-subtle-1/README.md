# sb1-subtle-1

**Circuit** `filter_F1_sallen_key_lp4` | **category** parameter | **difficulty** hard | **made by** subtle_single | **faults in this instance** 1

## What is broken

**Parameter — passive value scaled**

Target: `C2f value x0.6666666666666666` in `dut.spice`

A resistor or capacitor value is multiplied by a factor. In a filter this moves the corner frequency or the Q directly, since the transfer function is built from these values; in a reference it changes a current-setting ratio.

```diff
- C2f s2a o2 4.159037e-11
+ C2f s2a o2 2.772691e-11
```

## Why this breaks the circuit

**`C2f`** is the feedback capacitor of section two. The edit itself: value 4.15904e-11 → 2.77269e-11. No connection changed; only a number did. The capacitor sets part of the transfer function directly, so its value moves the corner frequency, the Q, or both, with no feedback loop to absorb the error.

Measured on this instance: The faulty circuit produced no number at all for `f3dB_Hz` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: C2f

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_10k_dB` | between -0.3 and 0.3 | — | ok |
| `f3dB_Hz` | between 950000 and 1.05e+06 | — | **FAILS** |
| `att_5M_dB` | < -45 | — | ok |

Fails **1 of 3** visible specs at nominal: `f3dB_Hz`.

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

Reference SHA-256 `5afcf9619162e56a…` → faulty `c16652ad43e583c2…`. `verify.py` at the top of this release re-applies the patch and checks both.
