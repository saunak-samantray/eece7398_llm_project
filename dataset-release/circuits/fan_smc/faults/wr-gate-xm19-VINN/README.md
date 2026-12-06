# wr-gate-xm19-VINN

**Circuit** `fan_smc` | **category** connectivity | **difficulty** hard | **made by** gate | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `xm19:gate->VINN` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- xm19 DM_2 VB4 GNDA GNDA sky130_fd_pr__nfet_01v8 l='MOSFET_17_7_L_BIASCM_NMOS' w='MOSFET_17_7_W_BIASCM_NMOS*1' m='MOSFET_17_7_M_BIASCM_NMOS*8'
+ xm19 DM_2 VINN GNDA GNDA sky130_fd_pr__nfet_01v8 l='MOSFET_17_7_L_BIASCM_NMOS' w='MOSFET_17_7_W_BIASCM_NMOS*1' m='MOSFET_17_7_M_BIASCM_NMOS*8'
```

## Why this breaks the circuit

**`xm19`** is the current sink under `DM_2`, the folded node on the `in1` side. The edit itself: gate moved from `VB4` to `VINN`. One terminal has been moved onto a different net, so the node it was pulling down floats up. In a folded stage that node carries the signal current from the input pair, so losing the sink does not merely shift a bias point — it removes the path the signal was taking.

Measured on this instance: `pm_deg` came out -40.9014 where it needs to be above 68.315.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: xm19 | nets involved: VB4, VINN

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 57.976 | 104.049 | ok |
| `ugf_Hz` | > 1.26298e+06 | 1.56256e+07 | ok |
| `pm_deg` | > 68.315 | -40.9014 | **FAILS** |

Fails **1 of 3** visible specs at nominal: `pm_deg`.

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

Reference SHA-256 `1d1558e1cbbc003d…` → faulty `38c41bad29011430…`. `verify.py` at the top of this release re-applies the patch and checks both.
