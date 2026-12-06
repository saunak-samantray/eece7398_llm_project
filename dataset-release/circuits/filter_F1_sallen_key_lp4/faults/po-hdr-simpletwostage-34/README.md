# po-hdr-simpletwostage-34

**Circuit** `filter_F1_sallen_key_lp4` | **category** connectivity | **difficulty** medium | **made by** port_order | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `simpletwostageopamp_simpleopamp1_1:header ports 3<->4 (out/sourceNmos)` in `dut.spice`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- .subckt SimpleTwoStageOpAmp_SimpleOpAmp1_1 ibias in1 in2 out sourceNmos sourcePmos
+ .subckt SimpleTwoStageOpAmp_SimpleOpAmp1_1 ibias in1 in2 sourceNmos out sourcePmos
```

## What it does to the circuit

Devices touched: (a sizing parameter, no topology change)

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_10k_dB` | between -0.3 and 0.3 | -55.6972 | **FAILS** |
| `f3dB_Hz` | between 950000 and 1.05e+06 | 1.34849e+06 | **FAILS** |
| `att_5M_dB` | < -45 | -21.2214 | **FAILS** |

Fails **3 of 3** visible specs at nominal: `gain_10k_dB`, `f3dB_Hz`, `att_5M_dB`.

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

Reference SHA-256 `5afcf9619162e56a…` → faulty `2ed51c927cbb0b24…`. `verify.py` at the top of this release re-applies the patch and checks both.
