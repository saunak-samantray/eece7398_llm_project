# rb6-param-passive-res

**Circuit** `filter_F2_tow_thomas` | **category** parameter | **difficulty** medium | **made by** rule_based | **faults in this instance** 1

## What is broken

**Parameter — passive value scaled**

Target: `Rin value x0.25` in `dut.spice`

A resistor or capacitor value is multiplied by a factor. In a filter this moves the corner frequency or the Q directly, since the transfer function is built from these values; in a reference it changes a current-setting ratio.

```diff
- Rin in n1 795775.0
+ Rin in n1 198943.8
```

## What it does to the circuit

Devices touched: Rin

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `peak_gain_dB` | between 5 and 7 | 18.1661 | **FAILS** |
| `f0_Hz` | between 47500 and 52500 | 50118.7 | ok |
| `q` | between 4 and 6 | 5.09316 | ok |
| `lp_dc_gain_dB` | between -9 and -7 | 4.08317 | **FAILS** |

Fails **2 of 4** visible specs at nominal: `peak_gain_dB`, `lp_dc_gain_dB`.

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

Reference SHA-256 `5e928e3af05118ab…` → faulty `63a6d773bcb88265…`. `verify.py` at the top of this release re-applies the patch and checks both.
