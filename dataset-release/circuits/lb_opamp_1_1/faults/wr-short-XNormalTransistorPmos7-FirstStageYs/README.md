# wr-short-XNormalTransistorPmos7-FirstStageYs

**Circuit** `lb_opamp_1_1` | **category** connectivity | **difficulty** easy | **made by** short | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `XNormalTransistorPmos7:drain->FirstStageYsourceTransconductance` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- XNormalTransistorPmos7 FirstStageYout1 in1 FirstStageYsourceTransconductance FirstStageYsourceTransconductance sky130_fd_pr__pfet_01v8_lvt w={param_wNormalTransistorPmos7} l={param_lNormalTransistorPmos7} m={param_mNormalTransistorPmos7} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XNormalTransistorPmos7 FirstStageYsourceTransconductance in1 FirstStageYsourceTransconductance FirstStageYsourceTransconductance sky130_fd_pr__pfet_01v8_lvt w={param_wNormalTransistorPmos7} l={param_lNormalTransistorPmos7} m={param_mNormalTransistorPmos7} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

## Why this breaks the circuit

**`XNormalTransistorPmos7`** is the `in1` half of the PMOS differential pair. The edit itself: source moved from `FirstStageYout1` to `FirstStageYsourceTransconductance`. One terminal has been moved onto a different net, so one half of the differential pair stops responding. The pair is no longer a pair: the stage still passes a signal through the other half, but it has lost the balance that makes it reject common-mode input and hold its offset.

Measured on this instance: `gain_dB` came out -197.578 where it needs to be above 55.018. It also produced no number at all for `ugf_Hz`, `pm_deg`, `swing_V` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XNormalTransistorPmos7 | nets involved: FirstStageYout1, FirstStageYsourceTransconductance

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 55.018 | -197.578 | **FAILS** |
| `ugf_Hz` | > 1.02776e+08 | — | **FAILS** |
| `pm_deg` | > 54.982 | — | **FAILS** |
| `swing_V` | > 0.999 | — | **FAILS** |

Fails **4 of 4** visible specs at nominal: `gain_dB`, `ugf_Hz`, `pm_deg`, `swing_V`.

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

Reference SHA-256 `133b4d9775f3a7d1…` → faulty `27f6383679b80cfc…`. `verify.py` at the top of this release re-applies the patch and checks both.
