# lb_opamp_8_7

**Family** two stage opamp | **split** development | **PDK** LOADBench continuous SKY130 (reduced_sky130_combined) | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | LOADBench |
| doi | 10.5281/zenodo.21759759 |
| licence | CC-BY-4.0 |
| design | SimpleTwoStageOpAmp_SimpleOpAmp8_7 |

## What it is

A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. The specs that matter are open-loop gain, unity-gain frequency, phase margin and output swing — gain and bandwidth trade against each other, and phase margin is what stops it ringing. This circuit instantiates `SimpleTwoStageOpAmp_SimpleOpAmp8_7` as a block; a fault inside that block is literally the same netlist as the standalone op-amp task, which is why the two are pinned to the same side of the development/held-out split.

## Topology

![topology](images/topology.svg)

Rendered from `reference/dut.spice`: **9 devices** across **9 nets**, with ports `ibias`, `in1`, `in2`, `out`, `sourceNmos`, `sourcePmos`.
Boxes are devices, ellipses are nets, edge labels are terminal roles. Supply nets are
pinned to the top of the drawing and ground to the bottom. This is a connectivity graph
drawn from the netlist, not a hand-drawn schematic — the project has no schematic source.

![SimpleTwoStageOpAmp_SimpleOpAmp8_7](images/subcircuit-SimpleTwoStageOpAmp_SimpleOpAmp8_7.svg)

`SimpleTwoStageOpAmp_SimpleOpAmp8_7` is instantiated inside this circuit; the block above is its contents.

## Devices

| device | kind | terminals | model / value |
|---|---|---|---|
| `Capacitor2` | cap | outFirstStage, out | `{param_cCapacitor2}` |
| `XDiodeTransistorNmos1` | nfet | D=ibias, G=ibias, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XDiodeTransistorPmos2` | pfet | D=FirstStageYout1, G=FirstStageYout1, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorNmos3` | nfet | D=out, G=ibias, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos4` | nfet | D=outFirstStage, G=in2, S=FirstStageYsourceTransconductance, B=FirstStageYsourceTransconductance | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos5` | nfet | D=FirstStageYout1, G=in1, S=FirstStageYsourceTransconductance, B=FirstStageYsourceTransconductance | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos6` | nfet | D=FirstStageYsourceTransconductance, G=ibias, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorPmos7` | pfet | D=out, G=outFirstStage, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos8` | pfet | D=outFirstStage, G=FirstStageYout1, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |

## What it has to achieve

| spec | requirement | analysis | where the limit comes from |
|---|---|---|---|
| `gain_dB` | > 39.822 | AC, open loop | verified worst case 45.822 dB, 6 dB margin |
| `ugf_Hz` | > 4.31129e+07 | AC, unity-gain frequency | verified worst case 68980566 Hz, 1.6x margin |
| `pm_deg` | > 45.152 | AC, phase margin | verified worst case 50.852 deg, 5.7 deg margin |
| `swing_V` | > 0.582 | DC sweep, output range | verified worst case 0.812 V, 0.23 V margin |

Verified at **all nine** points: supplies [1.8, 1.89, 1.98] V × temperatures [-40, 27, 125] °C, corner `tt`. The reference passes every spec at every one of them; that is the precondition for injecting any fault.

![reference response](images/response.png)

Reference frequency response at the nominal point, with spec limits drawn.

## Faults built on this circuit

**9 retained** out of 12 candidates generated.

| instance | category | made by | difficulty | faults | fails | of 9 points | target |
|---|---|---|---|---|---|---|---|
| [`cb1-combined`](faults/cb1-combined/) | combined | combined | easy | 2 | 4 | 9 | `XNormalTransistorPmos7:pfet->nfet; XNormalTransistorPmos8:removed` |
| [`cb2-combined`](faults/cb2-combined/) | combined | combined | medium | 2 | 2 | 9 | `param_lDiodeTransistorPmos2 x0.1; param_wNormalTransistorNmos6 x0.1` |
| [`fz1-parameter`](faults/fz1-parameter/) | parameter | fuzzed | hard | 1 | 1 | 9 | `param_wNormalTransistorNmos6 x0.1` |
| [`fz2-structural`](faults/fz2-structural/) | structural | fuzzed | easy | 1 | 4 | 9 | `XNormalTransistorPmos7:pfet->nfet` |
| [`fz3-structural`](faults/fz3-structural/) | structural | fuzzed | easy | 1 | 4 | 9 | `XNormalTransistorPmos8:removed` |
| [`fz4-parameter`](faults/fz4-parameter/) | parameter | fuzzed | hard | 1 | 1 | 8 | `param_lDiodeTransistorPmos2 x0.1` |
| [`fz5-connectivity`](faults/fz5-connectivity/) | connectivity | fuzzed | hard | 1 | 1 | 9 | `XNormalTransistorNmos6:gate<->bulk` |
| [`rb1-param-input-width`](faults/rb1-param-input-width/) | parameter | rule_based | medium | 1 | 2 | 6 | `param_wNormalTransistorNmos5 x0.05` |
| [`rb3-conn-output-gate-drain-swap`](faults/rb3-conn-output-gate-drain-swap/) | connectivity | rule_based | easy | 1 | 4 | 9 | `XNormalTransistorNmos3:drain<->gate` |

Each folder holds the patch, the exact diff, the broken file, and images of what changed
and what it did.
