# rb3-conn-output-gate-drain-swap

**Circuit** `filter_F1_sallen_key_lp4` | **category** connectivity | **difficulty** medium | **made by** rule_based | **faults in this instance** 1

## What is broken

**Connectivity — two terminals of one device swapped**

Target: `XNormalTransistorNmos3:drain<->gate` in `dut.spice`

Two pins of a single device are exchanged, for example drain with gate. The device is still present and still connected to the same set of nets, so a net-count check cannot see it, but the device is now doing a different job in the circuit.

```diff
- XNormalTransistorNmos3 out outFirstStage sourceNmos sourceNmos sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos3} l={param_lNormalTransistorNmos3} m={param_mNormalTransistorNmos3} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
+ XNormalTransistorNmos3 outFirstStage out sourceNmos sourceNmos sky130_fd_pr__nfet_01v8_lvt w={param_wNormalTransistorNmos3} l={param_lNormalTransistorNmos3} m={param_mNormalTransistorNmos3} nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29' pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1
```

## Why this breaks the circuit

**`XNormalTransistorNmos3`** is the common-source NMOS that drives the output. The edit itself: terminals swapped: drain ↔ gate. Two of its terminals have changed places: the device is still present and still touching the same nets, but the one that was carrying current is now setting the gate voltage, or the reverse. In effect the second stage has no device driving the output. The first stage still works and its output node still moves, but nothing is turning that movement into output current.

Measured on this instance: `gain_10k_dB` came out -152.406 where it has to land between -0.3 and 0.3; `att_5M_dB` came out 69.3715 where it needs to be below -45. It also produced no number at all for `f3dB_Hz` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: (a sizing parameter, no topology change)

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_10k_dB` | between -0.3 and 0.3 | -152.406 | **FAILS** |
| `f3dB_Hz` | between 950000 and 1.05e+06 | — | **FAILS** |
| `att_5M_dB` | < -45 | 69.3715 | **FAILS** |

Fails **3 of 3** visible specs at nominal: `gain_10k_dB`, `f3dB_Hz`, `att_5M_dB`.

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

Reference SHA-256 `5afcf9619162e56a…` → faulty `ca58bb9f0ea7cbf1…`. `verify.py` at the top of this release re-applies the patch and checks both.
