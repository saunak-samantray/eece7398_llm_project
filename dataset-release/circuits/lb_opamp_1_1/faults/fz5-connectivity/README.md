# fz5-connectivity

**Circuit** `lb_opamp_1_1` | **category** connectivity | **difficulty** medium | **made by** fuzzed | **faults in this instance** 1

## What is broken

**Connectivity — two terminals of one device swapped**

Target: `XNormalTransistorPmos6:gate<->bulk` in `dut.spice`

Two pins of a single device are exchanged, for example drain with gate. The device is still present and still connected to the same set of nets, so a net-count check cannot see it, but the device is now doing a different job in the circuit.

```diff
- XNormalTransistorPmos6 outFirstStage in2 FirstStageYsourceTransconductance FirstStageYsourceTransconductance sky130_fd_pr__pfet_01v8_lvt w={param_wNormalTransistorPmos6} l={param_lNormalTransistorPmos6} m={param_mNormalTransistorPmos6} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XNormalTransistorPmos6 outFirstStage FirstStageYsourceTransconductance FirstStageYsourceTransconductance in2 sky130_fd_pr__pfet_01v8_lvt w={param_wNormalTransistorPmos6} l={param_lNormalTransistorPmos6} m={param_mNormalTransistorPmos6} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

## Why this breaks the circuit

**`XNormalTransistorPmos6`** is the `in2` half of the PMOS differential pair. The edit itself: terminals swapped: bulk ↔ source. Two of its terminals have changed places: the device is still present and still touching the same nets, but the one that was carrying current is now setting the gate voltage, or the reverse. In effect one half of the differential pair stops responding. The pair is no longer a pair: the stage still passes a signal through the other half, but it has lost the balance that makes it reject common-mode input and hold its offset. On top of that, the net it now sits on, `in2`, is touched by no other device in the faulty netlist — in SPICE that is a new node with nothing else on it, so the terminal is left dangling.

Measured on this instance: `ugf_Hz` came out 2.97598e+06 where it needs to be above 1.02776e+08; `pm_deg` came out -17.0618 where it needs to be above 54.982. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XNormalTransistorPmos6 | nets involved: FirstStageYsourceTransconductance, in2

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 55.018 | 56.173 | ok |
| `ugf_Hz` | > 1.02776e+08 | 2.97598e+06 | **FAILS** |
| `pm_deg` | > 54.982 | -17.0618 | **FAILS** |
| `swing_V` | > 0.999 | 1.50338 | ok |

Fails **2 of 4** visible specs at nominal: `ugf_Hz`, `pm_deg`.

Across the nine supply/temperature points it fails at **9 of 9** — it fails everywhere.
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

Reference SHA-256 `133b4d9775f3a7d1…` → faulty `ac6ca42c1e20d656…`. `verify.py` at the top of this release re-applies the patch and checks both.
