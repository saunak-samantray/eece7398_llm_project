# sb3-subtle-1

**Circuit** `filter_F2_tow_thomas` | **category** parameter | **difficulty** medium | **made by** subtle_single | **faults in this instance** 1

## What is broken

**Parameter — passive value scaled**

Target: `Rin value x0.6666666666666666` in `dut.spice`

A resistor or capacitor value is multiplied by a factor. In a filter this moves the corner frequency or the Q directly, since the transfer function is built from these values; in a reference it changes a current-setting ratio.

```diff
- Rin in n1 795775.0
+ Rin in n1 530516.7
```

## Why this breaks the circuit

**`Rin`** is the input resistor into the first integrator's summing node — with `Rf` it sets the passband gain. The edit itself: value 795775 → 530517. No connection changed; only a number did. The RC product that sets the response changes. In a filter the component values *are* the transfer function, so a wrong resistor moves a corner frequency by exactly its own ratio.

Measured on this instance: The faulty circuit produced no number at all for `peak_gain_dB`, `lp_dc_gain_dB` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: Rin

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `peak_gain_dB` | between 5 and 7 | — | **FAILS** |
| `f0_Hz` | between 47500 and 52500 | — | ok |
| `q` | between 4 and 6 | — | ok |
| `lp_dc_gain_dB` | between -9 and -7 | — | **FAILS** |

Fails **2 of 4** visible specs at nominal: `peak_gain_dB`, `lp_dc_gain_dB`.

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

Reference SHA-256 `5e928e3af05118ab…` → faulty `eac9551c3dd8e596…`. `verify.py` at the top of this release re-applies the patch and checks both.
