# lb_opamp_47_9

**Family** two stage opamp | **split** development | **PDK** LOADBench continuous SKY130 (reduced_sky130_combined) | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | LOADBench |
| doi | 10.5281/zenodo.21759759 |
| licence | CC-BY-4.0 |
| design | SimpleTwoStageOpAmp_SimpleOpAmp47_9 |

## What it is

A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. The specs that matter are open-loop gain, unity-gain frequency, phase margin and output swing — gain and bandwidth trade against each other, and phase margin is what stops it ringing. This circuit instantiates `SimpleTwoStageOpAmp_SimpleOpAmp47_9` as a block; a fault inside that block is literally the same netlist as the standalone op-amp task, which is why the two are pinned to the same side of the development/held-out split.

## How it works

Folded-cascode first stage with a cascoded PMOS load as well; the deepest stack here.

**Bias.** `XDiodeTransistorPmos5` takes `ibias`. Three bias strings follow it:
`XNormalTransistorPmos15`/`XDiodeTransistorNmos2`/`XNormalTransistorNmos13` for
`inputVoltageBiasXXnXX1`, `XNormalTransistorPmos14`/`XDiodeTransistorNmos1`/
`XDiodeTransistorNmos4` for `inputVoltageBiasXXnXX2`, and `XDiodeTransistorPmos6` over
`XNormalTransistorNmos7` for `inputVoltageBiasXXpXX1`.

**First stage.** As in `lb_opamp_43_9`, the PMOS pair `XNormalTransistorPmos21` (`in1`)
and `XNormalTransistorPmos22` (`in2`) is folded into the cascodes
`XNormalTransistorNmos10` and `XNormalTransistorNmos9`, sitting over the sinks
`XNormalTransistorNmos11` and `XNormalTransistorNmos12`. The difference is the load:
instead of a simple diode and mirror, each side carries a PMOS cascode --
`XNormalTransistorPmos19` over `XNormalTransistorPmos18`, and `XNormalTransistorPmos20`
over `XNormalTransistorPmos17`.

**Second stage.** `XNormalTransistorPmos16` drives `out` against
`XNormalTransistorNmos8` over `XDiodeTransistorNmos3`.

**The trade.** This is the widest schematic of the five and the one with the highest
`ugf_Hz` limit. Almost every device sits in a stack, so almost every connectivity fault
has somewhere to break a bias chain rather than a signal path -- which makes the symptom
further from the cause.

All five op-amps here come from LOADBench, and they share one skeleton: a current into
`ibias` is turned into a gate voltage by a diode-connected device, that voltage biases a
tail current source, the tail feeds a differential pair, the pair drives a current-mirror
load that turns the differential signal into a single-ended one at `outFirstStage`, and a
common-source second stage drives `out`. `Capacitor2` runs from `outFirstStage` to `out`:
it is the Miller capacitor, and it is what makes the amplifier stable in feedback.

What differs between them is how much is stacked. A plain pair and a plain mirror give
moderate gain; cascoding the tail, the load, or both raises the gain and costs headroom.
That is why the gain limits in this dataset range from 38 dB to 75 dB across circuits
that look, at a glance, like the same amplifier.

## Schematic

![schematic](images/schematic.svg)

Standard symbols, supply rail at the top, ground at the bottom, signal left to right.
A rounded tag is a named net: two tags carrying the same name are the same wire, which
is how a drawing this size stays free of crossing lines. Device labels give W/L in
micrometres and the multiplier. Only the *placement* of the devices was chosen by hand —
every pin, net and wire is read from `reference/dut.spice` when the image is built, and a
checker reads the finished drawing back and refuses it unless it matches the netlist.

## Connectivity graph

![topology](images/topology.svg)

Rendered from `reference/dut.spice`: **24 devices** across **19 nets**, with ports `ibias`, `in1`, `in2`, `out`, `sourceNmos`, `sourcePmos`.
Boxes are devices, ellipses are nets, edge labels are terminal roles. Supply nets are
pinned to the top of the drawing and ground to the bottom.

This is the same circuit as the schematic above, drawn a different way: here every net is
a node of its own, so it shows the raw connectivity without any placement decision at all.

![SimpleTwoStageOpAmp_SimpleOpAmp47_9](images/subcircuit-SimpleTwoStageOpAmp_SimpleOpAmp47_9.svg)

`SimpleTwoStageOpAmp_SimpleOpAmp47_9` is instantiated inside this circuit; the block above is its contents.

## Devices

| device | kind | terminals | model / value |
|---|---|---|---|
| `Capacitor2` | cap | outFirstStage, out | `{param_cCapacitor2}` |
| `XDiodeTransistorNmos1` | nfet | D=inputVoltageBiasXXnXX2, G=inputVoltageBiasXXnXX2, S=outSourceVoltageBiasXXnXX2, B=outSourceVoltageBiasXXnXX2 | `sky130_fd_pr__nfet_01v8_lvt` |
| `XDiodeTransistorNmos2` | nfet | D=inputVoltageBiasXXnXX1, G=inputVoltageBiasXXnXX1, S=VoltageBiasXXnXX1Yinner, B=VoltageBiasXXnXX1Yinner | `sky130_fd_pr__nfet_01v8_lvt` |
| `XDiodeTransistorNmos3` | nfet | D=outSourceVoltageBiasXXnXX1, G=outSourceVoltageBiasXXnXX1, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XDiodeTransistorNmos4` | nfet | D=outSourceVoltageBiasXXnXX2, G=outSourceVoltageBiasXXnXX2, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XDiodeTransistorPmos5` | pfet | D=ibias, G=ibias, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XDiodeTransistorPmos6` | pfet | D=inputVoltageBiasXXpXX1, G=inputVoltageBiasXXpXX1, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorNmos10` | nfet | D=FirstStageYinnerSourceLoad2, G=inputVoltageBiasXXnXX2, S=FirstStageYsourceGCC1, B=FirstStageYsourceGCC1 | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos11` | nfet | D=FirstStageYsourceGCC1, G=outSourceVoltageBiasXXnXX2, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos12` | nfet | D=FirstStageYsourceGCC2, G=outSourceVoltageBiasXXnXX2, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos13` | nfet | D=VoltageBiasXXnXX1Yinner, G=outSourceVoltageBiasXXnXX1, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos7` | nfet | D=inputVoltageBiasXXpXX1, G=outSourceVoltageBiasXXnXX2, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos8` | nfet | D=out, G=inputVoltageBiasXXnXX1, S=outSourceVoltageBiasXXnXX1, B=outSourceVoltageBiasXXnXX1 | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos9` | nfet | D=outFirstStage, G=inputVoltageBiasXXnXX2, S=FirstStageYsourceGCC2, B=FirstStageYsourceGCC2 | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorPmos14` | pfet | D=inputVoltageBiasXXnXX2, G=ibias, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos15` | pfet | D=inputVoltageBiasXXnXX1, G=ibias, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos16` | pfet | D=out, G=outFirstStage, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos17` | pfet | D=outFirstStage, G=inputVoltageBiasXXpXX1, S=FirstStageYinnerTransistorStack2Load2, B=FirstStageYinnerTransistorStack2Load2 | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos18` | pfet | D=FirstStageYinnerSourceLoad2, G=inputVoltageBiasXXpXX1, S=FirstStageYinnerTransistorStack1Load2, B=FirstStageYinnerTransistorStack1Load2 | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos19` | pfet | D=FirstStageYinnerTransistorStack1Load2, G=FirstStageYinnerSourceLoad2, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos20` | pfet | D=FirstStageYinnerTransistorStack2Load2, G=FirstStageYinnerSourceLoad2, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos21` | pfet | D=FirstStageYsourceGCC1, G=in1, S=FirstStageYsourceTransconductance, B=FirstStageYsourceTransconductance | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos22` | pfet | D=FirstStageYsourceGCC2, G=in2, S=FirstStageYsourceTransconductance, B=FirstStageYsourceTransconductance | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos23` | pfet | D=FirstStageYsourceTransconductance, G=ibias, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |

## What it has to achieve

| spec | requirement | analysis | where the limit comes from |
|---|---|---|---|
| `gain_dB` | > 47.82 | AC, open loop | verified worst case 53.820 dB, 6 dB margin |
| `ugf_Hz` | > 2.90349e+08 | AC, unity-gain frequency | verified worst case 464559005 Hz, 1.6x margin |
| `pm_deg` | > 47.053 | AC, phase margin | verified worst case 52.753 deg, 5.7 deg margin |
| `swing_V` | > 0.375 | DC sweep, output range | verified worst case 0.605 V, 0.23 V margin |

Verified at **all nine** points: supplies [1.8, 1.89, 1.98] V × temperatures [-40, 27, 125] °C, corner `tt`. The reference passes every spec at every one of them; that is the precondition for injecting any fault.

![reference response](images/response.png)

Reference frequency response at the nominal point, with spec limits drawn.

## Faults built on this circuit

**11 retained** out of 12 candidates generated.

| instance | category | made by | difficulty | faults | fails | of 9 points | target |
|---|---|---|---|---|---|---|---|
| [`cb1-combined`](faults/cb1-combined/) | combined | combined | easy | 2 | 4 | 9 | `XDiodeTransistorNmos1:removed; XNormalTransistorPmos18:pfet->nfet` |
| [`cb2-combined`](faults/cb2-combined/) | combined | combined | easy | 2 | 4 | 9 | `XNormalTransistorPmos20:pfet->nfet; XDiodeTransistorNmos4:bulk->outSourceVoltageBiasXXnXX1` |
| [`cb3-combined`](faults/cb3-combined/) | combined | combined | easy | 2 | 4 | 9 | `XDiodeTransistorNmos4:bulk->outSourceVoltageBiasXXnXX1; XNormalTransistorPmos15:removed` |
| [`fz1-parameter`](faults/fz1-parameter/) | parameter | fuzzed | medium | 1 | 2 | 8 | `param_wNormalTransistorNmos11 x0.1` |
| [`fz2-structural`](faults/fz2-structural/) | structural | fuzzed | medium | 1 | 3 | 9 | `XNormalTransistorPmos20:pfet->nfet` |
| [`fz4-structural`](faults/fz4-structural/) | structural | fuzzed | easy | 1 | 4 | 9 | `XNormalTransistorPmos15:removed` |
| [`fz5-parameter`](faults/fz5-parameter/) | parameter | fuzzed | hard | 1 | 1 | 8 | `param_wNormalTransistorPmos20 x0.1` |
| [`fz6-connectivity`](faults/fz6-connectivity/) | connectivity | fuzzed | easy | 1 | 4 | 9 | `XDiodeTransistorNmos4:bulk->outSourceVoltageBiasXXnXX1` |
| [`rb1-param-input-width`](faults/rb1-param-input-width/) | parameter | rule_based | easy | 1 | 4 | 9 | `param_wNormalTransistorPmos21 x0.05` |
| [`rb3-conn-output-gate-drain-swap`](faults/rb3-conn-output-gate-drain-swap/) | connectivity | rule_based | easy | 1 | 4 | 9 | `XNormalTransistorNmos8:drain<->gate` |
| [`rb4-struct-remove-diode-load`](faults/rb4-struct-remove-diode-load/) | structural | rule_based | easy | 1 | 4 | 9 | `XDiodeTransistorNmos1:removed` |

Each folder holds the patch, the exact diff, the broken file, and images of what changed
and what it did.
