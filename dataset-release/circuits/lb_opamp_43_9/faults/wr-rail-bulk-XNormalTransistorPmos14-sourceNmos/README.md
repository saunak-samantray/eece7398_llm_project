# wr-rail-bulk-XNormalTransistorPmos14-sourceNmos

**Circuit** `lb_opamp_43_9` | **category** connectivity | **difficulty** medium | **made by** rail | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `XNormalTransistorPmos14:bulk->sourceNmos` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- XNormalTransistorPmos14 out outFirstStage sourcePmos sourcePmos sky130_fd_pr__pfet_01v8_lvt w={param_wNormalTransistorPmos14} l={param_lNormalTransistorPmos14} m={param_mNormalTransistorPmos14} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XNormalTransistorPmos14 out outFirstStage sourcePmos sourceNmos sky130_fd_pr__pfet_01v8_lvt w={param_wNormalTransistorPmos14} l={param_lNormalTransistorPmos14} m={param_mNormalTransistorPmos14} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

## Why this breaks the circuit

**`XNormalTransistorPmos14`** is the common-source PMOS that drives the output. The edit itself: bulk moved from `sourcePmos` to `sourceNmos`. Only the body terminal moved. Nothing in the signal path is disconnected, which is what makes this one hard to spot by reading the netlist: the device still conducts, but its threshold now follows whatever that net does, and if the net sits at the wrong potential the body junction can forward-bias. The effect is a shift rather than a break — the second stage's transconductance changes, which moves the stage gain and the output pole together — so gain and phase margin tend to move at the same time.

Measured on this instance: `gain_dB` came out 68.8848 where it needs to be above 75.106; `swing_V` came out 0.644986 where it needs to be above 0.734.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XNormalTransistorPmos14 | nets involved: sourceNmos, sourcePmos

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 75.106 | 68.8848 | **FAILS** |
| `ugf_Hz` | > 1.47529e+07 | 2.51851e+07 | ok |
| `pm_deg` | > 50.283 | 56.8507 | ok |
| `swing_V` | > 0.734 | 0.644986 | **FAILS** |

Fails **2 of 4** visible specs at nominal: `gain_dB`, `swing_V`.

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

Reference SHA-256 `c6dea04695a62629…` → faulty `a7010a5710da3c47…`. `verify.py` at the top of this release re-applies the patch and checks both.
