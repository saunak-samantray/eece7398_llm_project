# fl-xm15-lvt

**Circuit** `fan_smc` | **category** structural | **difficulty** hard | **made by** flavour | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `xm15:nfet_01v8->nfet_01v8_lvt` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- xm15 VOUTN VB3 DM_2 GNDA sky130_fd_pr__nfet_01v8 l='MOSFET_17_7_L_BIASCM_NMOS' w='MOSFET_17_7_W_BIASCM_NMOS*1' m='MOSFET_17_7_M_BIASCM_NMOS*4'
+ xm15 VOUTN VB3 DM_2 GNDA sky130_fd_pr__nfet_01v8_lvt l='MOSFET_17_7_L_BIASCM_NMOS' w='MOSFET_17_7_W_BIASCM_NMOS*1' m='MOSFET_17_7_M_BIASCM_NMOS*4'
```

## Why this breaks the circuit

**`xm15`** is the NMOS cascode lifting the `in1` side of the input pair up to `VOUTN`. The edit itself: nfet → nfet. The device keeps its name, its connections and its size, but it is now the opposite polarity, so it no longer conducts the way the circuit needs it to: the stacked device no longer stands between the signal node and the one below it. The output resistance it was adding is gone, and so is the gain that resistance was buying.

Measured on this instance: `pm_deg` came out 63.0453 where it needs to be above 68.315.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: xm15 | nets involved: nfet_01v8_lvt

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 57.976 | 66.1746 | ok |
| `ugf_Hz` | > 1.26298e+06 | 4.62937e+06 | ok |
| `pm_deg` | > 68.315 | 63.0453 | **FAILS** |

Fails **1 of 3** visible specs at nominal: `pm_deg`.

Across the 9 supply/temperature points it fails at **8 of 9** — so a check at nominal alone would not see it at every corner.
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

Reference SHA-256 `1d1558e1cbbc003d…` → faulty `c5a8b0a91643f053…`. `verify.py` at the top of this release re-applies the patch and checks both.
