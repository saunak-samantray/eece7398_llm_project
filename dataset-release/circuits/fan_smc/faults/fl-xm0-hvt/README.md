# fl-xm0-hvt

**Circuit** `fan_smc` | **category** structural | **difficulty** hard | **made by** flavour | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `xm0:pfet_01v8->pfet_01v8_hvt` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- xm0 net013 net013 VDDA VDDA sky130_fd_pr__pfet_01v8 l='MOSFET_0_8_L_BIASCM_PMOS' w='MOSFET_0_8_W_BIASCM_PMOS*1' m='MOSFET_0_8_M_BIASCM_PMOS'
+ xm0 net013 net013 VDDA VDDA sky130_fd_pr__pfet_01v8_hvt l='MOSFET_0_8_L_BIASCM_PMOS' w='MOSFET_0_8_W_BIASCM_PMOS*1' m='MOSFET_0_8_M_BIASCM_PMOS'
```

## Why this breaks the circuit

**`xm0`** is the diode-connected PMOS that turns `I0` into `net013`, the gate voltage five branches are biased from. The edit itself: pfet → pfet. The device keeps its name, its connections and its size, but it is now the opposite polarity, so it no longer conducts the way the circuit needs it to: nothing converts the reference current into a gate voltage any more, so every branch that was biased from it loses its operating point. This is the failure that travels furthest from its cause: the symptom appears in the gain or the bandwidth, several stages away from the device that actually broke.

Measured on this instance: `gain_dB` came out 50.1646 where it needs to be above 57.976.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: xm0 | nets involved: pfet_01v8_hvt

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 57.976 | 50.1646 | **FAILS** |
| `ugf_Hz` | > 1.26298e+06 | 2.21092e+06 | ok |
| `pm_deg` | > 68.315 | 79.9289 | ok |

Fails **1 of 3** visible specs at nominal: `gain_dB`.

Across the 9 supply/temperature points it fails at **7 of 9** — so a check at nominal alone would not see it at every corner.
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

Reference SHA-256 `1d1558e1cbbc003d…` → faulty `7d56ad468fd831cd…`. `verify.py` at the top of this release re-applies the patch and checks both.
