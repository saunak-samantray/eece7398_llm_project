# fz5-parameter

**Circuit** `fan_smc` | **category** parameter | **difficulty** easy | **made by** fuzzed | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `MOSFET_0_8_L_BIASCM_PMOS x10.0` in `params.cir`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- + MOSFET_0_8_L_BIASCM_PMOS=1 MOSFET_0_8_M_BIASCM_PMOS=16
+ + MOSFET_0_8_L_BIASCM_PMOS=10 MOSFET_0_8_M_BIASCM_PMOS=16
```

## Why this breaks the circuit

**`xm0`** is the diode-connected PMOS that turns `I0` into `net013`, the gate voltage five branches are biased from. The edit itself: MOSFET_0_8_L_BIASCM_PMOS 1 → 10. No connection changed; only a number did. Every current in the amplifier is derived from the voltage this device develops, so mis-sizing it scales the whole bias plan at once rather than changing one stage.

**`xm1`** is the PMOS feeding the `VB4` cascode-bias string. The edit itself: MOSFET_0_8_L_BIASCM_PMOS 1 → 10. No connection changed; only a number did. The current delivered to that branch is scaled, moving the operating point of whatever it biases without disturbing any connection.

**`xm2`** is the PMOS feeding the `DM_1` branch. The edit itself: MOSFET_0_8_L_BIASCM_PMOS 1 → 10. No connection changed; only a number did. The current delivered to that branch is scaled, moving the operating point of whatever it biases without disturbing any connection.

**`xm3`** is the PMOS feeding the `VB3` cascode-bias string. The edit itself: MOSFET_0_8_L_BIASCM_PMOS 1 → 10. No connection changed; only a number did. The current delivered to that branch is scaled, moving the operating point of whatever it biases without disturbing any connection.

**`xm4`** is the tail current source for the input pair, four times the unit device. The edit itself: MOSFET_0_8_L_BIASCM_PMOS 1 → 10. No connection changed; only a number did. The tail current changes, and with it the input pair's transconductance. Gain and unity-gain frequency both follow it, and the compensation that was matched to the old transconductance is no longer matched to the new one.

**`xm5`** is the diode-connected PMOS on `VOUTN`, the reference side of the first stage's load. The edit itself: MOSFET_0_8_L_BIASCM_PMOS 1 → 10. No connection changed; only a number did. The load's reference device is mis-sized, so the mirror ratio is wrong and the stage carries a different current than the design intended.

**`xm6`** is the PMOS that mirrors `VOUTN` onto `net050`, making the first stage single-ended. The edit itself: MOSFET_0_8_L_BIASCM_PMOS 1 → 10. No connection changed; only a number did. The output side of the mirror no longer matches the reference side, so the load delivers the wrong current and the stage's operating point moves off centre.

**`xm7`** is the current-source load on `net049`, the node that drives the output NMOS. The edit itself: MOSFET_0_8_L_BIASCM_PMOS 1 → 10. No connection changed; only a number did. The current the second stage works against changes, shifting the output operating point and the swing available before the device leaves saturation.

Those two edits are applied in order, and everything measured below is of the pair together. This page does not claim which of the two is responsible for which part of the shortfall — the dataset measured the combination, not the halves.

Measured on this instance: `gain_dB` came out -181.338 where it needs to be above 57.976. It also produced no number at all for `ugf_Hz`, `pm_deg` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: (a sizing parameter, no topology change)

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 57.976 | -181.338 | **FAILS** |
| `ugf_Hz` | > 1.26298e+06 | — | **FAILS** |
| `pm_deg` | > 68.315 | — | **FAILS** |

Fails **3 of 3** visible specs at nominal: `gain_dB`, `ugf_Hz`, `pm_deg`.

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
| `faulty_params.cir` | the broken file as the agent receives it |

Reference SHA-256 `7fd9ddc06c2de4aa…` → faulty `cd62c73f6ad40953…`. `verify.py` at the top of this release re-applies the patch and checks both.
