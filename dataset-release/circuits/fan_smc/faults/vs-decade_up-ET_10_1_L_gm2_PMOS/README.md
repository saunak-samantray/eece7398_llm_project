# vs-decade_up-ET_10_1_L_gm2_PMOS

**Circuit** `fan_smc` | **category** parameter | **difficulty** easy | **made by** value_shape | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `MOSFET_10_1_L_gm2_PMOS x10.0` in `params.cir`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- + MOSFET_10_1_L_gm2_PMOS=1 MOSFET_10_1_M_gm2_PMOS=8
+ + MOSFET_10_1_L_gm2_PMOS=10 MOSFET_10_1_M_gm2_PMOS=8
```

## Why this breaks the circuit

**`xm10`** is the PMOS that carries `net050` into the second stage at `net043`. The edit itself: MOSFET_10_1_L_gm2_PMOS 1 → 10. No connection changed; only a number did. The second stage's transconductance changes, which moves the stage gain and the output pole together — so gain and phase margin tend to move at the same time.

Measured on this instance: `gain_dB` came out -14.5257 where it needs to be above 57.976. It also produced no number at all for `ugf_Hz`, `pm_deg` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: (a sizing parameter, no topology change)

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 57.976 | -14.5257 | **FAILS** |
| `ugf_Hz` | > 1.26298e+06 | — | **FAILS** |
| `pm_deg` | > 68.315 | — | **FAILS** |

Fails **3 of 3** visible specs at nominal: `gain_dB`, `ugf_Hz`, `pm_deg`.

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
| `faulty_params.cir` | the broken file as the agent receives it |

Reference SHA-256 `7fd9ddc06c2de4aa…` → faulty `e727b0634050dc76…`. `verify.py` at the top of this release re-applies the patch and checks both.
