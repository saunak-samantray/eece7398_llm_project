# po-call-XA3-15

**Circuit** `filter_F2_tow_thomas` | **category** connectivity | **difficulty** easy | **made by** port_order | **faults in this instance** 1

## What is broken

**Parameter — continuation-block sizing scaled**

Target: `XA3:call ports 1<->5 (n3/vdd)` in `dut.spice`

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

```diff
- XA3 nib_A3 n3 vcm o3 0 vdd SimpleTwoStageOpAmp_SimpleOpAmp43_9
+ XA3 nib_A3 vdd vcm o3 0 n3 SimpleTwoStageOpAmp_SimpleOpAmp43_9
```

## Why this breaks the circuit

Measured on this instance: `peak_gain_dB` came out -87.3375 where it has to land between 5 and 7; `f0_Hz` came out 5.62341e+07 where it has to land between 47500 and 52500; `lp_dc_gain_dB` came out -63.3567 where it has to land between -9 and -7. It also produced no number at all for `q` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XA3

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `peak_gain_dB` | between 5 and 7 | -87.3375 | **FAILS** |
| `f0_Hz` | between 47500 and 52500 | 5.62341e+07 | **FAILS** |
| `q` | between 4 and 6 | — | **FAILS** |
| `lp_dc_gain_dB` | between -9 and -7 | -63.3567 | **FAILS** |

Fails **4 of 4** visible specs at nominal: `peak_gain_dB`, `f0_Hz`, `q`, `lp_dc_gain_dB`.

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

Reference SHA-256 `5e928e3af05118ab…` → faulty `e0a3be2b0b0905e9…`. `verify.py` at the top of this release re-applies the patch and checks both.
