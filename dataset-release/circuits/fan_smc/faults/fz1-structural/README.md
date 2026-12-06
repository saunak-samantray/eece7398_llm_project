# fz1-structural

**Circuit** `fan_smc` | **category** structural | **difficulty** hard | **made by** fuzzed | **faults in this instance** 1

## What is broken

**Structural — passive deleted**

Target: `C0:removed` in `dut.spice`

A resistor or capacitor is commented out, removing a branch of the passive network.

```diff
- I0 net013 GNDA 'CURRENT_0_BIAS'
C0 net050 VOUT 'CAPACITOR_0'
+ I0 net013 GNDA 'CURRENT_0_BIAS'
```

## Why this breaks the circuit

**`C0`** is the single Miller capacitor, from `net050` to `VOUT`. The device is gone from the netlist entirely, so the compensation is gone. The amplifier usually keeps most of its gain — that is what makes this fault deceptive — but the poles are no longer split, so the phase margin collapses and the unity-gain frequency jumps to wherever the uncompensated poles put it.

Measured on this instance: `pm_deg` came out -52.4224 where it needs to be above 68.315. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: C0

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 57.976 | 78.9604 | ok |
| `ugf_Hz` | > 1.26298e+06 | 1.81108e+07 | ok |
| `pm_deg` | > 68.315 | -52.4224 | **FAILS** |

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

Reference SHA-256 `1d1558e1cbbc003d…` → faulty `df52cdde00b72a11…`. `verify.py` at the top of this release re-applies the patch and checks both.
