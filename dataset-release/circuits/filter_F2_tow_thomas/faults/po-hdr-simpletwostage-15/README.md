# po-hdr-simpletwostage-15

**Circuit** `filter_F2_tow_thomas` | **category** connectivity | **difficulty** easy | **made by** port_order | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `simpletwostageopamp_simpleopamp43_9:header ports 1<->5 (in1/sourcePmos)` in `dut.spice`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- .subckt SimpleTwoStageOpAmp_SimpleOpAmp43_9 ibias in1 in2 out sourceNmos sourcePmos
+ .subckt SimpleTwoStageOpAmp_SimpleOpAmp43_9 ibias sourcePmos in2 out sourceNmos in1
```

## What it does to the circuit

Devices touched: (a sizing parameter, no topology change)

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `peak_gain_dB` | between 5 and 7 | -40.487 | **FAILS** |
| `f0_Hz` | between 47500 and 52500 | 764422 | **FAILS** |
| `q` | between 4 and 6 | 0.183737 | **FAILS** |
| `lp_dc_gain_dB` | between -9 and -7 | -95.6794 | **FAILS** |

Fails **4 of 4** visible specs at nominal: `peak_gain_dB`, `f0_Hz`, `q`, `lp_dc_gain_dB`.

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

Reference SHA-256 `5e928e3af05118ab…` → faulty `4ea2228c4cf8c091…`. `verify.py` at the top of this release re-applies the patch and checks both.
