# fz2-structural

**Circuit** `fan_smc` | **category** structural | **difficulty** easy | **made by** fuzzed | **faults in this instance** 1

## What is broken

**Structural — device deleted**

Target: `xm19:removed` in `dut.spice`

A device card is commented out. The device is gone: its bias path, its load, or its compensation disappears with it. Commenting rather than deleting keeps the change a single-line edit, which is what makes it exactly reversible.

```diff
- xm21 net043 net043 GNDA GNDA sky130_fd_pr__nfet_01v8 l='MOSFET_21_2_L_LOAD2_NMOS' w='MOSFET_21_2_W_LOAD2_NMOS*1' m='MOSFET_21_2_M_LOAD2_NMOS'
xm19 DM_2 VB4 GNDA GNDA sky130_fd_pr__nfet_01v8 l='MOSFET_17_7_L_BIASCM_NMOS' w='MOSFET_17_7_W_BIASCM_NMOS*1' m='MOSFET_17_7_M_BIASCM_NMOS*8'
+ xm21 net043 net043 GNDA GNDA sky130_fd_pr__nfet_01v8 l='MOSFET_21_2_L_LOAD2_NMOS' w='MOSFET_21_2_W_LOAD2_NMOS*1' m='MOSFET_21_2_M_LOAD2_NMOS'
```

## Why this breaks the circuit

**`xm19`** is the current sink under `DM_2`, the folded node on the `in1` side. The device is gone from the netlist entirely, so the node it was pulling down floats up. In a folded stage that node carries the signal current from the input pair, so losing the sink does not merely shift a bias point — it removes the path the signal was taking.

Measured on this instance: `gain_dB` came out -181.968 where it needs to be above 57.976. It also produced no number at all for `ugf_Hz`, `pm_deg` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: xm19

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 57.976 | -181.968 | **FAILS** |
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

Reference SHA-256 `1d1558e1cbbc003d…` → faulty `3ce3193ef6352eae…`. `verify.py` at the top of this release re-applies the patch and checks both.
