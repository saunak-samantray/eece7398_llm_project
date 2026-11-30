# fz5-connectivity

**Circuit** `lb_opamp_8_7` | **category** connectivity | **difficulty** hard | **made by** fuzzed | **faults in this instance** 1

## What is broken

**Connectivity — two terminals of one device swapped**

Target: `XNormalTransistorNmos6:gate<->bulk` in `dut.spice`

Two pins of a single device are exchanged, for example drain with gate. The device is still present and still connected to the same set of nets, so a net-count check cannot see it, but the device is now doing a different job in the circuit.

```diff
- XNormalTransistorNmos6 FirstStageYsourceTransconductance ibias sourceNmos sourceNmos sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos6} l={param_lNormalTransistorNmos6} m={param_mNormalTransistorNmos6} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XNormalTransistorNmos6 FirstStageYsourceTransconductance sourceNmos sourceNmos ibias sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos6} l={param_lNormalTransistorNmos6} m={param_mNormalTransistorNmos6} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

## Why this breaks the circuit

**`XNormalTransistorNmos6`** is the tail current sink under the input pair. The edit itself: terminals swapped: bulk ↔ source. Two of its terminals have changed places: the device is still present and still touching the same nets, but the one that was carrying current is now setting the gate voltage, or the reverse. In effect no current reaches the differential pair. With no tail current the pair has no transconductance, so the first stage has no gain to give and everything downstream is amplifying nothing.

Measured on this instance: `ugf_Hz` came out 9221.77 where it needs to be above 4.31129e+07. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XNormalTransistorNmos6 | nets involved: ibias, sourceNmos

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 39.822 | 50.3521 | ok |
| `ugf_Hz` | > 4.31129e+07 | 9221.77 | **FAILS** |
| `pm_deg` | > 45.152 | 68.9822 | ok |
| `swing_V` | > 0.582 | 1.02753 | ok |

Fails **1 of 4** visible specs at nominal: `ugf_Hz`.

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

Reference SHA-256 `7d17a31d8b4b1791…` → faulty `f9b041c874e8794b…`. `verify.py` at the top of this release re-applies the patch and checks both.
