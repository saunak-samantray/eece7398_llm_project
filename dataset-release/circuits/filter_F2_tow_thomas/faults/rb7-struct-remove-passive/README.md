# rb7-struct-remove-passive

**Circuit** `filter_F2_tow_thomas` | **category** structural | **difficulty** easy | **made by** rule_based | **faults in this instance** 1

## What is broken

**Structural — passive deleted**

Target: `R4:removed` in `dut.spice`

A resistor or capacitor is commented out, removing a branch of the passive network.

```diff
- R4 n3 o3 318310.0
+ * removed R4
```

## What it does to the circuit

Devices touched: R4

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `peak_gain_dB` | between 5 and 7 | -32.7498 | **FAILS** |
| `f0_Hz` | between 47500 and 52500 | 630957 | **FAILS** |
| `q` | between 4 and 6 | 0.83951 | **FAILS** |
| `lp_dc_gain_dB` | between -9 and -7 | -94.6658 | **FAILS** |

Fails **4 of 4** visible specs at nominal: `peak_gain_dB`, `f0_Hz`, `q`, `lp_dc_gain_dB`.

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

Reference SHA-256 `5e928e3af05118ab…` → faulty `b61d3228fb2e001e…`. `verify.py` at the top of this release re-applies the patch and checks both.
