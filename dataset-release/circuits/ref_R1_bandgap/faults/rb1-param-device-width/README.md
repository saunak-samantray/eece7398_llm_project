# rb1-param-device-width

**Circuit** `ref_R1_bandgap` | **category** parameter | **difficulty** medium | **made by** rule_based | **faults in this instance** 1

## What is broken

**Parameter — device card sizing scaled**

Target: `xmp1.w` in `dut.spice`

Same idea as a `.param` scale, but the circuit writes its sizing inline on the device card (`w=8 l=1 m=1`), so the number is edited on the device itself.

```diff
- xmp1 net1 net2 vdd vdd sky130_fd_pr__pfet_01v8_lvt l=16 w=40 m=4
+ xmp1 net1 net2 vdd vdd sky130_fd_pr__pfet_01v8_lvt l=16 w=4 m=4
```

## What it does to the circuit

Devices touched: xmp1

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `vref_V` | between 1.1 and 1.22 | 0.671573 | **FAILS** |
| `iq_A` | between 2e-05 and 8e-05 | 9.89617e-07 | **FAILS** |

Fails **2 of 2** visible specs at nominal: `vref_V`, `iq_A`.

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

Reference SHA-256 `33c32bf49e430d49…` → faulty `b96e8719efdb7489…`. `verify.py` at the top of this release re-applies the patch and checks both.
