# wr-gate-xm23-VOUTN

**Circuit** `fan_smc` | **category** connectivity | **difficulty** medium | **made by** gate | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `xm23:gate->VOUTN` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- xm23 VOUT net049 GNDA GNDA sky130_fd_pr__nfet_01v8 l='MOSFET_23_1_L_gm3_NMOS' w='MOSFET_23_1_W_gm3_NMOS*1' m='MOSFET_23_1_M_gm3_NMOS'
+ xm23 VOUT VOUTN GNDA GNDA sky130_fd_pr__nfet_01v8 l='MOSFET_23_1_L_gm3_NMOS' w='MOSFET_23_1_W_gm3_NMOS*1' m='MOSFET_23_1_M_gm3_NMOS'
```

## Why this breaks the circuit

**`xm23`** is the output NMOS, driven from `net049`. The edit itself: gate moved from `net049` to `VOUTN`. One terminal has been moved onto a different net, so the second stage has no device driving the output. The first stage still works and its output node still moves, but nothing is turning that movement into output current.

Measured on this instance: `ugf_Hz` came out 130376 where it needs to be above 1.26298e+06; `pm_deg` came out 43.9251 where it needs to be above 68.315.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: xm23 | nets involved: VOUTN, net049

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 57.976 | 60.4656 | ok |
| `ugf_Hz` | > 1.26298e+06 | 130376 | **FAILS** |
| `pm_deg` | > 68.315 | 43.9251 | **FAILS** |

Fails **2 of 3** visible specs at nominal: `ugf_Hz`, `pm_deg`.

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

Reference SHA-256 `1d1558e1cbbc003d…` → faulty `2118bf34b2e49c21…`. `verify.py` at the top of this release re-applies the patch and checks both.
