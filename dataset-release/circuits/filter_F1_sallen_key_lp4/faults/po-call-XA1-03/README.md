# po-call-XA1-03

**Circuit** `filter_F1_sallen_key_lp4` | **category** connectivity | **difficulty** medium | **made by** port_order | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `XA1:call ports 0<->3 (nib_A1/o1)` in `dut.spice`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- XA1 nib_A1 o1 s1b o1 0 vdd SimpleTwoStageOpAmp_SimpleOpAmp1_1
+ XA1 o1 o1 s1b nib_A1 0 vdd SimpleTwoStageOpAmp_SimpleOpAmp1_1
```

## Why this breaks the circuit

Measured on this instance: `gain_10k_dB` came out -84.5966 where it has to land between -0.3 and 0.3; `att_5M_dB` came out 32.4517 where it needs to be below -45. It also produced no number at all for `f3dB_Hz` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XA1

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_10k_dB` | between -0.3 and 0.3 | -84.5966 | **FAILS** |
| `f3dB_Hz` | between 950000 and 1.05e+06 | — | **FAILS** |
| `att_5M_dB` | < -45 | 32.4517 | **FAILS** |

Fails **3 of 3** visible specs at nominal: `gain_10k_dB`, `f3dB_Hz`, `att_5M_dB`.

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

Reference SHA-256 `5afcf9619162e56a…` → faulty `1bfddb242b69423a…`. `verify.py` at the top of this release re-applies the patch and checks both.
