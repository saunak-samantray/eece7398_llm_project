# lb_opamp_47_9

**Family** two stage opamp | **PDK** LOADBench continuous SKY130 (reduced_sky130_combined) | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | LOADBench |
| doi | 10.5281/zenodo.21759759 |
| licence | CC-BY-4.0 |
| design | SimpleTwoStageOpAmp_SimpleOpAmp47_9 |

## What it is

A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. The specs that matter are open-loop gain, unity-gain frequency, phase margin and output swing — gain and bandwidth trade against each other, and phase margin is what stops it ringing. This circuit instantiates `SimpleTwoStageOpAmp_SimpleOpAmp47_9` as a block, so a fault inside that block is literally the same netlist as the standalone op-amp task; the two are not independent designs.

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

**88 retained** out of 134 candidates generated.

| instance | category | made by | difficulty | faults | fails | of 9 points | target |
|---|---|---|---|---|---|---|---|
| [`cb1-combined`](faults/cb1-combined/) | combined | combined | easy | 2 | 4 | 9 | `XDiodeTransistorNmos1:removed; XNormalTransistorPmos18:pfet->nfet` |
| [`cb2-combined`](faults/cb2-combined/) | combined | combined | easy | 2 | 4 | 9 | `XNormalTransistorPmos20:pfet->nfet; XDiodeTransistorNmos4:bulk->outSourceVoltageBiasXXnXX1` |
| [`cb3-combined`](faults/cb3-combined/) | combined | combined | easy | 2 | 4 | 9 | `XDiodeTransistorNmos4:bulk->outSourceVoltageBiasXXnXX1; XNormalTransistorPmos15:removed` |
| [`cb3x1-same_type`](faults/cb3x1-same_type/) | combined | combined_3 | easy | 3 | 4 | — | `XDiodeTransistorNmos1:removed; XNormalTransistorPmos20:pfet->nfet; XNormalTransistorPmos15:removed` |
| [`cb3x2-same_type`](faults/cb3x2-same_type/) | combined | combined_3 | medium | 3 | 3 | — | `param_wNormalTransistorPmos21 x0.05; param_wNormalTransistorNmos11 x0.1; param_wNormalTransistorPmos20 x0.1` |
| [`cb3x3-mixed_type`](faults/cb3x3-mixed_type/) | combined | combined_3 | easy | 3 | 4 | — | `XDiodeTransistorNmos1:removed; XNormalTransistorPmos15:removed; XDiodeTransistorNmos4:bulk->outSourceVoltageBiasXXnXX1` |
| [`cb3x4-mixed_type`](faults/cb3x4-mixed_type/) | combined | combined_3 | easy | 3 | 4 | — | `XDiodeTransistorNmos1:removed; XNormalTransistorPmos20:pfet->nfet; XDiodeTransistorNmos4:bulk->outSourceVoltageBiasXXnXX1` |
| [`cb3x5-mixed_type`](faults/cb3x5-mixed_type/) | combined | combined_3 | easy | 3 | 4 | — | `XNormalTransistorNmos8:drain<->gate; XNormalTransistorPmos20:pfet->nfet; XDiodeTransistorNmos4:bulk->outSourceVoltageBiasXXnXX1` |
| [`fz1-parameter`](faults/fz1-parameter/) | parameter | fuzzed | medium | 1 | 2 | 8 | `param_wNormalTransistorNmos11 x0.1` |
| [`fz2-structural`](faults/fz2-structural/) | structural | fuzzed | medium | 1 | 3 | 9 | `XNormalTransistorPmos20:pfet->nfet` |
| [`fz4-structural`](faults/fz4-structural/) | structural | fuzzed | easy | 1 | 4 | 9 | `XNormalTransistorPmos15:removed` |
| [`fz5-parameter`](faults/fz5-parameter/) | parameter | fuzzed | hard | 1 | 1 | 8 | `param_wNormalTransistorPmos20 x0.1` |
| [`fz6-connectivity`](faults/fz6-connectivity/) | connectivity | fuzzed | easy | 1 | 4 | 9 | `XDiodeTransistorNmos4:bulk->outSourceVoltageBiasXXnXX1` |
| [`mr-diode-XNormalTransistorNmos12`](faults/mr-diode-XNormalTransistorNmos12/) | connectivity | mirror | medium | 1 | 2 | — | `XNormalTransistorNmos12:gate outSourceVoltageBiasXXnXX2->own drain FirstStageYsourceGCC2 (diode-connected)` |
| [`mr-diode-XNormalTransistorNmos8`](faults/mr-diode-XNormalTransistorNmos8/) | connectivity | mirror | medium | 1 | 3 | — | `XNormalTransistorNmos8:gate inputVoltageBiasXXnXX1->own drain out (diode-connected)` |
| [`mr-diode-XNormalTransistorNmos9`](faults/mr-diode-XNormalTransistorNmos9/) | connectivity | mirror | hard | 1 | 1 | — | `XNormalTransistorNmos9:gate inputVoltageBiasXXnXX2->own drain outFirstStage (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos14`](faults/mr-diode-XNormalTransistorPmos14/) | connectivity | mirror | medium | 1 | 3 | — | `XNormalTransistorPmos14:gate ibias->own drain inputVoltageBiasXXnXX2 (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos16`](faults/mr-diode-XNormalTransistorPmos16/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorPmos16:gate outFirstStage->own drain out (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos17`](faults/mr-diode-XNormalTransistorPmos17/) | connectivity | mirror | medium | 1 | 2 | — | `XNormalTransistorPmos17:gate inputVoltageBiasXXpXX1->own drain outFirstStage (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos20`](faults/mr-diode-XNormalTransistorPmos20/) | connectivity | mirror | medium | 1 | 2 | — | `XNormalTransistorPmos20:gate FirstStageYinnerSourceLoad2->own drain FirstStageYinnerTransistorStack2Load2 (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos21`](faults/mr-diode-XNormalTransistorPmos21/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorPmos21:gate in1->own drain FirstStageYsourceGCC1 (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos22`](faults/mr-diode-XNormalTransistorPmos22/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorPmos22:gate in2->own drain FirstStageYsourceGCC2 (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos23`](faults/mr-diode-XNormalTransistorPmos23/) | connectivity | mirror | hard | 1 | 1 | — | `XNormalTransistorPmos23:gate ibias->own drain FirstStageYsourceTransconductance (diode-connected)` |
| [`mr-release-XDiodeTransistorNmos1-FirstStage-0032`](faults/mr-release-XDiodeTransistorNmos1-FirstStage-0032/) | connectivity | mirror | hard | 1 | 1 | — | `XDiodeTransistorNmos1:diode tie broken, gate->FirstStageYinnerSourceLoad2` |
| [`mr-release-XDiodeTransistorNmos1-FirstStage-0033`](faults/mr-release-XDiodeTransistorNmos1-FirstStage-0033/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorNmos1:diode tie broken, gate->FirstStageYinnerTransistorStack1Load2` |
| [`mr-release-XDiodeTransistorNmos1-FirstStage-0034`](faults/mr-release-XDiodeTransistorNmos1-FirstStage-0034/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos1:diode tie broken, gate->FirstStageYinnerTransistorStack2Load2` |
| [`mr-release-XDiodeTransistorNmos1-FirstStage-0035`](faults/mr-release-XDiodeTransistorNmos1-FirstStage-0035/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorNmos1:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`mr-release-XDiodeTransistorNmos2-FirstStage`](faults/mr-release-XDiodeTransistorNmos2-FirstStage/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorNmos2:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`mr-release-XDiodeTransistorNmos3-FirstStage-0040`](faults/mr-release-XDiodeTransistorNmos3-FirstStage-0040/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos3:diode tie broken, gate->FirstStageYinnerSourceLoad2` |
| [`mr-release-XDiodeTransistorNmos3-FirstStage-0041`](faults/mr-release-XDiodeTransistorNmos3-FirstStage-0041/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos3:diode tie broken, gate->FirstStageYinnerTransistorStack1Load2` |
| [`mr-release-XDiodeTransistorNmos3-FirstStage-0042`](faults/mr-release-XDiodeTransistorNmos3-FirstStage-0042/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorNmos3:diode tie broken, gate->FirstStageYinnerTransistorStack2Load2` |
| [`mr-release-XDiodeTransistorNmos3-FirstStage-0043`](faults/mr-release-XDiodeTransistorNmos3-FirstStage-0043/) | connectivity | mirror | easy | 1 | 3 | — | `XDiodeTransistorNmos3:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`mr-release-XDiodeTransistorNmos4-FirstStage-0044`](faults/mr-release-XDiodeTransistorNmos4-FirstStage-0044/) | connectivity | mirror | easy | 1 | 3 | — | `XDiodeTransistorNmos4:diode tie broken, gate->FirstStageYinnerSourceLoad2` |
| [`mr-release-XDiodeTransistorNmos4-FirstStage-0045`](faults/mr-release-XDiodeTransistorNmos4-FirstStage-0045/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos4:diode tie broken, gate->FirstStageYinnerTransistorStack1Load2` |
| [`mr-release-XDiodeTransistorNmos4-FirstStage-0046`](faults/mr-release-XDiodeTransistorNmos4-FirstStage-0046/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos4:diode tie broken, gate->FirstStageYinnerTransistorStack2Load2` |
| [`mr-release-XDiodeTransistorNmos4-FirstStage-0047`](faults/mr-release-XDiodeTransistorNmos4-FirstStage-0047/) | connectivity | mirror | easy | 1 | 3 | — | `XDiodeTransistorNmos4:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`mr-release-XDiodeTransistorPmos5-FirstStage-0048`](faults/mr-release-XDiodeTransistorPmos5-FirstStage-0048/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorPmos5:diode tie broken, gate->FirstStageYinnerSourceLoad2` |
| [`mr-release-XDiodeTransistorPmos5-FirstStage-0049`](faults/mr-release-XDiodeTransistorPmos5-FirstStage-0049/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorPmos5:diode tie broken, gate->FirstStageYinnerTransistorStack1Load2` |
| [`mr-release-XDiodeTransistorPmos5-FirstStage-0050`](faults/mr-release-XDiodeTransistorPmos5-FirstStage-0050/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorPmos5:diode tie broken, gate->FirstStageYinnerTransistorStack2Load2` |
| [`mr-release-XDiodeTransistorPmos5-FirstStage-0051`](faults/mr-release-XDiodeTransistorPmos5-FirstStage-0051/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorPmos5:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`mr-release-XDiodeTransistorPmos6-FirstStage-0052`](faults/mr-release-XDiodeTransistorPmos6-FirstStage-0052/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorPmos6:diode tie broken, gate->FirstStageYinnerSourceLoad2` |
| [`mr-release-XDiodeTransistorPmos6-FirstStage-0055`](faults/mr-release-XDiodeTransistorPmos6-FirstStage-0055/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorPmos6:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`po-hdr-simpletwostage-03`](faults/po-hdr-simpletwostage-03/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp47_9:header ports 0<->3 (ibias/out)` |
| [`po-hdr-simpletwostage-04`](faults/po-hdr-simpletwostage-04/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp47_9:header ports 0<->4 (ibias/sourceNmos)` |
| [`po-hdr-simpletwostage-05`](faults/po-hdr-simpletwostage-05/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp47_9:header ports 0<->5 (ibias/sourcePmos)` |
| [`po-hdr-simpletwostage-12`](faults/po-hdr-simpletwostage-12/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp47_9:header ports 1<->2 (in1/in2)` |
| [`po-hdr-simpletwostage-14`](faults/po-hdr-simpletwostage-14/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp47_9:header ports 1<->4 (in1/sourceNmos)` |
| [`po-hdr-simpletwostage-15`](faults/po-hdr-simpletwostage-15/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp47_9:header ports 1<->5 (in1/sourcePmos)` |
| [`po-hdr-simpletwostage-24`](faults/po-hdr-simpletwostage-24/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp47_9:header ports 2<->4 (in2/sourceNmos)` |
| [`po-hdr-simpletwostage-25`](faults/po-hdr-simpletwostage-25/) | connectivity | port_order | easy | 1 | 3 | — | `simpletwostageopamp_simpleopamp47_9:header ports 2<->5 (in2/sourcePmos)` |
| [`po-hdr-simpletwostage-34`](faults/po-hdr-simpletwostage-34/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp47_9:header ports 3<->4 (out/sourceNmos)` |
| [`po-hdr-simpletwostage-35`](faults/po-hdr-simpletwostage-35/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp47_9:header ports 3<->5 (out/sourcePmos)` |
| [`po-hdr-simpletwostage-45`](faults/po-hdr-simpletwostage-45/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp47_9:header ports 4<->5 (sourceNmos/sourcePmos)` |
| [`rb1-param-input-width`](faults/rb1-param-input-width/) | parameter | rule_based | easy | 1 | 4 | 9 | `param_wNormalTransistorPmos21 x0.05` |
| [`rb3-conn-output-gate-drain-swap`](faults/rb3-conn-output-gate-drain-swap/) | connectivity | rule_based | easy | 1 | 4 | 9 | `XNormalTransistorNmos8:drain<->gate` |
| [`rb4-struct-remove-diode-load`](faults/rb4-struct-remove-diode-load/) | structural | rule_based | easy | 1 | 4 | 9 | `XDiodeTransistorNmos1:removed` |
| [`sb1-subtle-1`](faults/sb1-subtle-1/) | parameter | subtle_single | hard | 1 | 1 | — | `param_wDiodeTransistorNmos4 x1.5` |
| [`sb10-subtle-3`](faults/sb10-subtle-3/) | combined | subtle_chain | medium | 3 | 2 | — | `param_wDiodeTransistorNmos3 x1.5; param_wNormalTransistorPmos16 x0.6666666666666666; param_lDiodeTransistorNmos4 x1.5` |
| [`sb2-subtle-1`](faults/sb2-subtle-1/) | parameter | subtle_single | hard | 1 | 1 | — | `param_wNormalTransistorPmos14 x0.6666666666666666` |
| [`sb3-subtle-1`](faults/sb3-subtle-1/) | parameter | subtle_single | medium | 1 | 2 | — | `param_lDiodeTransistorPmos5 x1.5` |
| [`sb4-subtle-2`](faults/sb4-subtle-2/) | combined | subtle_chain | hard | 2 | 1 | — | `param_lDiodeTransistorNmos4 x0.6666666666666666; param_wNormalTransistorNmos8 x1.5` |
| [`sb5-subtle-3`](faults/sb5-subtle-3/) | combined | subtle_chain | hard | 3 | 1 | — | `param_wNormalTransistorPmos16 x0.6666666666666666; param_lDiodeTransistorNmos4 x0.6666666666666666; param_wNormalTransistorNmos8 x1.5` |
| [`sb6-subtle-2`](faults/sb6-subtle-2/) | combined | subtle_chain | hard | 2 | 1 | — | `param_lDiodeTransistorNmos4 x1.5; param_wNormalTransistorPmos23 x0.6666666666666666` |
| [`sb7-subtle-3`](faults/sb7-subtle-3/) | combined | subtle_chain | hard | 3 | 1 | — | `param_wNormalTransistorNmos13 x0.6666666666666666; param_lDiodeTransistorNmos4 x1.5; param_wNormalTransistorPmos23 x0.6666666666666666` |
| [`sb8-subtle-3`](faults/sb8-subtle-3/) | combined | subtle_chain | medium | 3 | 2 | — | `param_wNormalTransistorPmos16 x0.6666666666666666; param_wNormalTransistorNmos13 x0.6666666666666666; param_wDiodeTransistorNmos3 x1.5` |
| [`sb9-subtle-3`](faults/sb9-subtle-3/) | combined | subtle_chain | medium | 3 | 2 | — | `param_wNormalTransistorNmos13 x0.6666666666666666; param_wDiodeTransistorNmos3 x1.5; param_lDiodeTransistorNmos4 x1.5` |
| [`vs-decade_up-odeTransistorNmos3`](faults/vs-decade_up-odeTransistorNmos3/) | parameter | value_shape | hard | 1 | 1 | — | `param_lDiodeTransistorNmos3 x10.0` |
| [`vs-transpose_0-odeTransistorNmos3`](faults/vs-transpose_0-odeTransistorNmos3/) | parameter | value_shape | hard | 1 | 1 | — | `param_lDiodeTransistorNmos3 x7.000000000000001` |
| [`vs-transpose_0-odeTransistorPmos5`](faults/vs-transpose_0-odeTransistorPmos5/) | parameter | value_shape | hard | 1 | 1 | — | `param_wDiodeTransistorPmos5 x4.5` |
| [`wr-gate-XDiodeTransistorNmos4-in1`](faults/wr-gate-XDiodeTransistorNmos4-in1/) | connectivity | gate | medium | 1 | 2 | — | `XDiodeTransistorNmos4:gate->in1` |
| [`wr-gate-XNormalTransistorNmos10-VoltageBiasX`](faults/wr-gate-XNormalTransistorNmos10-VoltageBiasX/) | connectivity | gate | medium | 1 | 2 | — | `XNormalTransistorNmos10:gate->VoltageBiasXXnXX1Yinner` |
| [`wr-gate-XNormalTransistorNmos9-inputVoltage`](faults/wr-gate-XNormalTransistorNmos9-inputVoltage/) | connectivity | gate | hard | 1 | 1 | — | `XNormalTransistorNmos9:gate->inputVoltageBiasXXnXX1` |
| [`wr-gate-XNormalTransistorPmos16-in1`](faults/wr-gate-XNormalTransistorPmos16-in1/) | connectivity | gate | easy | 1 | 4 | — | `XNormalTransistorPmos16:gate->in1` |
| [`wr-gate-XNormalTransistorPmos21-FirstStageYi`](faults/wr-gate-XNormalTransistorPmos21-FirstStageYi/) | connectivity | gate | easy | 1 | 4 | — | `XNormalTransistorPmos21:gate->FirstStageYinnerTransistorStack1Load2` |
| [`wr-gate-XNormalTransistorPmos22-inputVoltage`](faults/wr-gate-XNormalTransistorPmos22-inputVoltage/) | connectivity | gate | easy | 1 | 4 | — | `XNormalTransistorPmos22:gate->inputVoltageBiasXXpXX1` |
| [`wr-rail-bulk-XNormalTransistorNmos9-sourcePmos`](faults/wr-rail-bulk-XNormalTransistorNmos9-sourcePmos/) | connectivity | rail | easy | 1 | 3 | — | `XNormalTransistorNmos9:bulk->sourcePmos` |
| [`wr-rail-src-XDiodeTransistorNmos4-sourcePmos`](faults/wr-rail-src-XDiodeTransistorNmos4-sourcePmos/) | connectivity | rail | easy | 1 | 4 | — | `XDiodeTransistorNmos4:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorNmos13-sourcePmos`](faults/wr-rail-src-XNormalTransistorNmos13-sourcePmos/) | connectivity | rail | medium | 1 | 2 | — | `XNormalTransistorNmos13:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorNmos7-sourcePmos`](faults/wr-rail-src-XNormalTransistorNmos7-sourcePmos/) | connectivity | rail | medium | 1 | 3 | — | `XNormalTransistorNmos7:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorNmos9-sourceNmos`](faults/wr-rail-src-XNormalTransistorNmos9-sourceNmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorNmos9:source->sourceNmos` |
| [`wr-rail-src-XNormalTransistorNmos9-sourcePmos`](faults/wr-rail-src-XNormalTransistorNmos9-sourcePmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorNmos9:source->sourcePmos` |
| [`wr-short-XDiodeTransistorNmos1-FirstStageYi`](faults/wr-short-XDiodeTransistorNmos1-FirstStageYi/) | connectivity | short | easy | 1 | 4 | — | `XDiodeTransistorNmos1:drain->FirstStageYinnerTransistorStack1Load2` |
| [`wr-short-XNormalTransistorNmos11-FirstStageYi`](faults/wr-short-XNormalTransistorNmos11-FirstStageYi/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos11:drain->FirstStageYinnerTransistorStack1Load2` |
| [`wr-short-XNormalTransistorNmos13-FirstStageYi`](faults/wr-short-XNormalTransistorNmos13-FirstStageYi/) | connectivity | short | medium | 1 | 3 | — | `XNormalTransistorNmos13:drain->FirstStageYinnerTransistorStack1Load2` |
| [`wr-short-XNormalTransistorNmos8-FirstStageYi`](faults/wr-short-XNormalTransistorNmos8-FirstStageYi/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos8:drain->FirstStageYinnerTransistorStack1Load2` |
| [`wr-short-XNormalTransistorPmos15-FirstStageYi`](faults/wr-short-XNormalTransistorPmos15-FirstStageYi/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorPmos15:drain->FirstStageYinnerTransistorStack1Load2` |
| [`wr-short-XNormalTransistorPmos22-FirstStageYi`](faults/wr-short-XNormalTransistorPmos22-FirstStageYi/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorPmos22:drain->FirstStageYinnerSourceLoad2` |
| [`wr-short-XNormalTransistorPmos23-FirstStageYi`](faults/wr-short-XNormalTransistorPmos23-FirstStageYi/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorPmos23:drain->FirstStageYinnerSourceLoad2` |

Each folder holds the patch, the exact diff, the broken file, and images of what changed
and what it did.
