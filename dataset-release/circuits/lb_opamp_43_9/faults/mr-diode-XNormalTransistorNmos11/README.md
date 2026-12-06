# mr-diode-XNormalTransistorNmos11

**Circuit** `lb_opamp_43_9` | **category** connectivity | **difficulty** medium | **made by** mirror | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `XNormalTransistorNmos11:gate outSourceVoltageBiasXXnXX2->own drain FirstStageYsourceGCC2 (diode-connected)` in `dut.spice`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- XNormalTransistorNmos11 FirstStageYsourceGCC2 outSourceVoltageBiasXXnXX2 sourceNmos sourceNmos sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos11} l={param_lNormalTransistorNmos11} m={param_mNormalTransistorNmos11} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XNormalTransistorNmos11 FirstStageYsourceGCC2 FirstStageYsourceGCC2 sourceNmos sourceNmos sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos11} l={param_lNormalTransistorNmos11} m={param_mNormalTransistorNmos11} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

## Why this breaks the circuit

**`XNormalTransistorNmos11`** is the current sink under `FirstStageYsourceGCC2`, the folded node on the `in2` side. The edit itself: gate moved from `outSourceVoltageBiasXXnXX2` to `FirstStageYsourceGCC2`. One terminal has been moved onto a different net, so the node it was pulling down floats up. In a folded stage that node carries the signal current from the input pair, so losing the sink does not merely shift a bias point — it removes the path the signal was taking.

Measured on this instance: `ugf_Hz` came out 4.50672e+06 where it needs to be above 1.47529e+07; `pm_deg` came out -1.58061 where it needs to be above 50.283.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XNormalTransistorNmos11

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 75.106 | 82.6122 | ok |
| `ugf_Hz` | > 1.47529e+07 | 4.50672e+06 | **FAILS** |
| `pm_deg` | > 50.283 | -1.58061 | **FAILS** |
| `swing_V` | > 0.734 | 1.40176 | ok |

Fails **2 of 4** visible specs at nominal: `ugf_Hz`, `pm_deg`.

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

Reference SHA-256 `c6dea04695a62629…` → faulty `564f4557ad726b31…`. `verify.py` at the top of this release re-applies the patch and checks both.
