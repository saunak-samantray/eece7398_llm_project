# fl-xm6-hvt

**Circuit** `fan_smc` | **category** structural | **difficulty** easy | **made by** flavour | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `xm6:pfet_01v8->pfet_01v8_hvt` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- xm6 net050 VOUTN VDDA VDDA sky130_fd_pr__pfet_01v8 l='MOSFET_0_8_L_BIASCM_PMOS' w='MOSFET_0_8_W_BIASCM_PMOS*1' m='MOSFET_0_8_M_BIASCM_PMOS'
+ xm6 net050 VOUTN VDDA VDDA sky130_fd_pr__pfet_01v8_hvt l='MOSFET_0_8_L_BIASCM_PMOS' w='MOSFET_0_8_W_BIASCM_PMOS*1' m='MOSFET_0_8_M_BIASCM_PMOS'
```

## Why this breaks the circuit

**`xm6`** is the PMOS that mirrors `VOUTN` onto `net050`, making the first stage single-ended. The edit itself: pfet → pfet. The device keeps its name, its connections and its size, but it is now the opposite polarity, so it no longer conducts the way the circuit needs it to: the active load stops delivering current to the stage output node. The differential signal is no longer folded into a single-ended one, which costs roughly half the first-stage gain even when the rest of the stage is intact.

Measured on this instance: `gain_dB` came out -180.171 where it needs to be above 57.976. It also produced no number at all for `ugf_Hz`, `pm_deg` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: xm6 | nets involved: pfet_01v8_hvt

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 57.976 | -180.171 | **FAILS** |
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
| `faulty_dut.spice` | the broken file as the agent receives it |

Reference SHA-256 `1d1558e1cbbc003d…` → faulty `e76f2518c7e03698…`. `verify.py` at the top of this release re-applies the patch and checks both.
