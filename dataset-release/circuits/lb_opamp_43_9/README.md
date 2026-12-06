# lb_opamp_43_9

**Family** two stage opamp | **PDK** LOADBench continuous SKY130 (reduced_sky130_combined) | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | LOADBench |
| doi | 10.5281/zenodo.21759759 |
| licence | CC-BY-4.0 |
| design | SimpleTwoStageOpAmp_SimpleOpAmp43_9 |

## What it is

A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. The specs that matter are open-loop gain, unity-gain frequency, phase margin and output swing — gain and bandwidth trade against each other, and phase margin is what stops it ringing. This circuit instantiates `SimpleTwoStageOpAmp_SimpleOpAmp43_9` as a block, so a fault inside that block is literally the same netlist as the standalone op-amp task; the two are not independent designs.

## How it works

Two-stage op-amp whose first stage is a folded cascode; the highest-gain circuit here.

**Bias.** `XDiodeTransistorPmos5` receives `ibias`. Two bias branches follow:
`XNormalTransistorPmos16` over `XDiodeTransistorNmos2` over `XNormalTransistorNmos12`
generates `outInputVoltageBiasXXnXX1`, and `XNormalTransistorPmos13` over
`XDiodeTransistorNmos1` over `XDiodeTransistorNmos4` generates `inputVoltageBiasXXnXX2`
and `outSourceVoltageBiasXXnXX2`.

**First stage.** `XNormalTransistorPmos19` is the tail. The PMOS pair
`XNormalTransistorPmos17` (`in1`) and `XNormalTransistorPmos18` (`in2`) drops its drain
current into `FirstStageYsourceGCC1` and `FirstStageYsourceGCC2`. Those two nodes are
not the stage output: each one is also the drain of a current sink
(`XNormalTransistorNmos10`, `XNormalTransistorNmos11`) and the source of an NMOS cascode
(`XNormalTransistorNmos9`, `XNormalTransistorNmos8`). The signal current is folded up
through those cascodes into `FirstStageYout1` and `outFirstStage`, where
`XDiodeTransistorPmos6` and `XNormalTransistorPmos15` act as the mirror load.

**Second stage.** `XNormalTransistorPmos14` drives `out`, loaded by
`XNormalTransistorNmos7` stacked on `XDiodeTransistorNmos3`.

**Why the gain is 75 dB.** Folding puts a cascode in series with the signal path without
spending the input pair's headroom, so the first-stage output resistance -- and with it
the gain -- is much higher than in a plain mirror-loaded stage.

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

Rendered from `reference/dut.spice`: **20 devices** across **16 nets**, with ports `ibias`, `in1`, `in2`, `out`, `sourceNmos`, `sourcePmos`.
Boxes are devices, ellipses are nets, edge labels are terminal roles. Supply nets are
pinned to the top of the drawing and ground to the bottom.

This is the same circuit as the schematic above, drawn a different way: here every net is
a node of its own, so it shows the raw connectivity without any placement decision at all.

![SimpleTwoStageOpAmp_SimpleOpAmp43_9](images/subcircuit-SimpleTwoStageOpAmp_SimpleOpAmp43_9.svg)

`SimpleTwoStageOpAmp_SimpleOpAmp43_9` is instantiated inside this circuit; the block above is its contents.

## Devices

| device | kind | terminals | model / value |
|---|---|---|---|
| `Capacitor2` | cap | outFirstStage, out | `{param_cCapacitor2}` |
| `XDiodeTransistorNmos1` | nfet | D=inputVoltageBiasXXnXX2, G=inputVoltageBiasXXnXX2, S=outSourceVoltageBiasXXnXX2, B=outSourceVoltageBiasXXnXX2 | `sky130_fd_pr__nfet_01v8_lvt` |
| `XDiodeTransistorNmos2` | nfet | D=outInputVoltageBiasXXnXX1, G=outInputVoltageBiasXXnXX1, S=VoltageBiasXXnXX1Yinner, B=VoltageBiasXXnXX1Yinner | `sky130_fd_pr__nfet_01v8_lvt` |
| `XDiodeTransistorNmos3` | nfet | D=outSourceVoltageBiasXXnXX1, G=outSourceVoltageBiasXXnXX1, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XDiodeTransistorNmos4` | nfet | D=outSourceVoltageBiasXXnXX2, G=outSourceVoltageBiasXXnXX2, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XDiodeTransistorPmos5` | pfet | D=ibias, G=ibias, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XDiodeTransistorPmos6` | pfet | D=FirstStageYout1, G=FirstStageYout1, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorNmos10` | nfet | D=FirstStageYsourceGCC1, G=outSourceVoltageBiasXXnXX2, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos11` | nfet | D=FirstStageYsourceGCC2, G=outSourceVoltageBiasXXnXX2, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos12` | nfet | D=VoltageBiasXXnXX1Yinner, G=outSourceVoltageBiasXXnXX1, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos7` | nfet | D=out, G=outInputVoltageBiasXXnXX1, S=outSourceVoltageBiasXXnXX1, B=outSourceVoltageBiasXXnXX1 | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos8` | nfet | D=outFirstStage, G=inputVoltageBiasXXnXX2, S=FirstStageYsourceGCC2, B=FirstStageYsourceGCC2 | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos9` | nfet | D=FirstStageYout1, G=inputVoltageBiasXXnXX2, S=FirstStageYsourceGCC1, B=FirstStageYsourceGCC1 | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorPmos13` | pfet | D=inputVoltageBiasXXnXX2, G=ibias, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos14` | pfet | D=out, G=outFirstStage, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos15` | pfet | D=outFirstStage, G=FirstStageYout1, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos16` | pfet | D=outInputVoltageBiasXXnXX1, G=ibias, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos17` | pfet | D=FirstStageYsourceGCC1, G=in1, S=FirstStageYsourceTransconductance, B=FirstStageYsourceTransconductance | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos18` | pfet | D=FirstStageYsourceGCC2, G=in2, S=FirstStageYsourceTransconductance, B=FirstStageYsourceTransconductance | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos19` | pfet | D=FirstStageYsourceTransconductance, G=ibias, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |

## What it has to achieve

| spec | requirement | analysis | where the limit comes from |
|---|---|---|---|
| `gain_dB` | > 75.106 | AC, open loop | verified worst case 81.106 dB, 6 dB margin |
| `ugf_Hz` | > 1.47529e+07 | AC, unity-gain frequency | verified worst case 23604683 Hz, 1.6x margin |
| `pm_deg` | > 50.283 | AC, phase margin | verified worst case 55.983 deg, 5.7 deg margin |
| `swing_V` | > 0.734 | DC sweep, output range | verified worst case 0.964 V, 0.23 V margin |

Verified at **all nine** points: supplies [1.62, 1.8, 1.98] V × temperatures [-40, 27, 125] °C, corner `tt`. The reference passes every spec at every one of them; that is the precondition for injecting any fault.

![reference response](images/response.png)

Reference frequency response at the nominal point, with spec limits drawn.

## Faults built on this circuit

**92 retained** out of 131 candidates generated.

| instance | category | made by | difficulty | faults | fails | of 9 points | target |
|---|---|---|---|---|---|---|---|
| [`cb1-combined`](faults/cb1-combined/) | combined | combined | easy | 2 | 4 | 9 | `param_wNormalTransistorNmos11 x0.1; param_wNormalTransistorPmos17 x0.05` |
| [`cb2-combined`](faults/cb2-combined/) | combined | combined | easy | 2 | 4 | 9 | `XNormalTransistorPmos15:removed; XNormalTransistorNmos7:drain<->gate` |
| [`cb3-combined`](faults/cb3-combined/) | combined | combined | easy | 2 | 4 | 9 | `XNormalTransistorNmos11:gate<->bulk; XNormalTransistorPmos15:gate->out` |
| [`cb3x1-same_type`](faults/cb3x1-same_type/) | combined | combined_3 | easy | 3 | 4 | — | `XDiodeTransistorNmos1:removed; XNormalTransistorPmos18:pfet->nfet; XNormalTransistorPmos15:removed` |
| [`cb3x2-same_type`](faults/cb3x2-same_type/) | combined | combined_3 | easy | 3 | 4 | — | `XNormalTransistorNmos7:drain<->gate; XNormalTransistorNmos11:gate<->bulk; XNormalTransistorPmos15:gate->out` |
| [`cb3x3-mixed_type`](faults/cb3x3-mixed_type/) | combined | combined_3 | easy | 3 | 4 | — | `XNormalTransistorNmos7:drain<->gate; XNormalTransistorPmos18:pfet->nfet; XNormalTransistorPmos15:removed` |
| [`cb3x4-mixed_type`](faults/cb3x4-mixed_type/) | combined | combined_3 | easy | 3 | 4 | — | `XNormalTransistorNmos7:drain<->gate; XDiodeTransistorNmos1:removed; XNormalTransistorPmos15:gate->out` |
| [`cb3x5-mixed_type`](faults/cb3x5-mixed_type/) | combined | combined_3 | easy | 3 | 4 | — | `XDiodeTransistorNmos1:removed; XNormalTransistorNmos11:gate<->bulk; XNormalTransistorPmos15:gate->out` |
| [`fz1-parameter`](faults/fz1-parameter/) | parameter | fuzzed | easy | 1 | 4 | 9 | `param_wNormalTransistorNmos11 x0.1` |
| [`fz2-structural`](faults/fz2-structural/) | structural | fuzzed | easy | 1 | 4 | 9 | `XNormalTransistorPmos18:pfet->nfet` |
| [`fz3-structural`](faults/fz3-structural/) | structural | fuzzed | medium | 1 | 2 | 9 | `XNormalTransistorPmos15:removed` |
| [`fz4-connectivity`](faults/fz4-connectivity/) | connectivity | fuzzed | easy | 1 | 4 | 9 | `XNormalTransistorNmos11:gate<->bulk` |
| [`fz6-connectivity`](faults/fz6-connectivity/) | connectivity | fuzzed | easy | 1 | 3 | 9 | `XNormalTransistorPmos15:gate->out` |
| [`mr-diode-XNormalTransistorNmos10`](faults/mr-diode-XNormalTransistorNmos10/) | connectivity | mirror | hard | 1 | 1 | — | `XNormalTransistorNmos10:gate outSourceVoltageBiasXXnXX2->own drain FirstStageYsourceGCC1 (diode-connected)` |
| [`mr-diode-XNormalTransistorNmos11`](faults/mr-diode-XNormalTransistorNmos11/) | connectivity | mirror | medium | 1 | 2 | — | `XNormalTransistorNmos11:gate outSourceVoltageBiasXXnXX2->own drain FirstStageYsourceGCC2 (diode-connected)` |
| [`mr-diode-XNormalTransistorNmos7`](faults/mr-diode-XNormalTransistorNmos7/) | connectivity | mirror | medium | 1 | 3 | — | `XNormalTransistorNmos7:gate outInputVoltageBiasXXnXX1->own drain out (diode-connected)` |
| [`mr-diode-XNormalTransistorNmos8`](faults/mr-diode-XNormalTransistorNmos8/) | connectivity | mirror | hard | 1 | 1 | — | `XNormalTransistorNmos8:gate inputVoltageBiasXXnXX2->own drain outFirstStage (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos13`](faults/mr-diode-XNormalTransistorPmos13/) | connectivity | mirror | hard | 1 | 1 | — | `XNormalTransistorPmos13:gate ibias->own drain inputVoltageBiasXXnXX2 (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos14`](faults/mr-diode-XNormalTransistorPmos14/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorPmos14:gate outFirstStage->own drain out (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos15`](faults/mr-diode-XNormalTransistorPmos15/) | connectivity | mirror | medium | 1 | 2 | — | `XNormalTransistorPmos15:gate FirstStageYout1->own drain outFirstStage (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos17`](faults/mr-diode-XNormalTransistorPmos17/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorPmos17:gate in1->own drain FirstStageYsourceGCC1 (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos18`](faults/mr-diode-XNormalTransistorPmos18/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorPmos18:gate in2->own drain FirstStageYsourceGCC2 (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos19`](faults/mr-diode-XNormalTransistorPmos19/) | connectivity | mirror | hard | 1 | 1 | — | `XNormalTransistorPmos19:gate ibias->own drain FirstStageYsourceTransconductance (diode-connected)` |
| [`mr-release-XDiodeTransistorNmos1-FirstStage-0028`](faults/mr-release-XDiodeTransistorNmos1-FirstStage-0028/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorNmos1:diode tie broken, gate->FirstStageYout1` |
| [`mr-release-XDiodeTransistorNmos1-FirstStage-0029`](faults/mr-release-XDiodeTransistorNmos1-FirstStage-0029/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorNmos1:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`mr-release-XDiodeTransistorNmos1-FirstStage-0030`](faults/mr-release-XDiodeTransistorNmos1-FirstStage-0030/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorNmos1:diode tie broken, gate->FirstStageYsourceGCC2` |
| [`mr-release-XDiodeTransistorNmos1-FirstStage-0031`](faults/mr-release-XDiodeTransistorNmos1-FirstStage-0031/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorNmos1:diode tie broken, gate->FirstStageYsourceTransconductance` |
| [`mr-release-XDiodeTransistorNmos2-FirstStage-0033`](faults/mr-release-XDiodeTransistorNmos2-FirstStage-0033/) | connectivity | mirror | hard | 1 | 1 | — | `XDiodeTransistorNmos2:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`mr-release-XDiodeTransistorNmos2-FirstStage-0034`](faults/mr-release-XDiodeTransistorNmos2-FirstStage-0034/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos2:diode tie broken, gate->FirstStageYsourceGCC2` |
| [`mr-release-XDiodeTransistorNmos3-FirstStage-0036`](faults/mr-release-XDiodeTransistorNmos3-FirstStage-0036/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos3:diode tie broken, gate->FirstStageYout1` |
| [`mr-release-XDiodeTransistorNmos3-FirstStage-0037`](faults/mr-release-XDiodeTransistorNmos3-FirstStage-0037/) | connectivity | mirror | easy | 1 | 3 | — | `XDiodeTransistorNmos3:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`mr-release-XDiodeTransistorNmos3-FirstStage-0038`](faults/mr-release-XDiodeTransistorNmos3-FirstStage-0038/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorNmos3:diode tie broken, gate->FirstStageYsourceGCC2` |
| [`mr-release-XDiodeTransistorNmos3-FirstStage-0039`](faults/mr-release-XDiodeTransistorNmos3-FirstStage-0039/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos3:diode tie broken, gate->FirstStageYsourceTransconductance` |
| [`mr-release-XDiodeTransistorNmos4-FirstStage-0040`](faults/mr-release-XDiodeTransistorNmos4-FirstStage-0040/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorNmos4:diode tie broken, gate->FirstStageYout1` |
| [`mr-release-XDiodeTransistorNmos4-FirstStage-0041`](faults/mr-release-XDiodeTransistorNmos4-FirstStage-0041/) | connectivity | mirror | easy | 1 | 3 | — | `XDiodeTransistorNmos4:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`mr-release-XDiodeTransistorNmos4-FirstStage-0042`](faults/mr-release-XDiodeTransistorNmos4-FirstStage-0042/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos4:diode tie broken, gate->FirstStageYsourceGCC2` |
| [`mr-release-XDiodeTransistorNmos4-FirstStage-0043`](faults/mr-release-XDiodeTransistorNmos4-FirstStage-0043/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos4:diode tie broken, gate->FirstStageYsourceTransconductance` |
| [`mr-release-XDiodeTransistorPmos5-FirstStage-0044`](faults/mr-release-XDiodeTransistorPmos5-FirstStage-0044/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorPmos5:diode tie broken, gate->FirstStageYout1` |
| [`mr-release-XDiodeTransistorPmos5-FirstStage-0045`](faults/mr-release-XDiodeTransistorPmos5-FirstStage-0045/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorPmos5:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`mr-release-XDiodeTransistorPmos5-FirstStage-0046`](faults/mr-release-XDiodeTransistorPmos5-FirstStage-0046/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorPmos5:diode tie broken, gate->FirstStageYsourceGCC2` |
| [`mr-release-XDiodeTransistorPmos5-FirstStage-0047`](faults/mr-release-XDiodeTransistorPmos5-FirstStage-0047/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorPmos5:diode tie broken, gate->FirstStageYsourceTransconductance` |
| [`mr-release-XDiodeTransistorPmos6-FirstStage-0048`](faults/mr-release-XDiodeTransistorPmos6-FirstStage-0048/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorPmos6:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`mr-release-XDiodeTransistorPmos6-FirstStage-0049`](faults/mr-release-XDiodeTransistorPmos6-FirstStage-0049/) | connectivity | mirror | hard | 1 | 1 | — | `XDiodeTransistorPmos6:diode tie broken, gate->FirstStageYsourceGCC2` |
| [`mr-release-XDiodeTransistorPmos6-VoltageBia`](faults/mr-release-XDiodeTransistorPmos6-VoltageBia/) | connectivity | mirror | easy | 1 | 3 | — | `XDiodeTransistorPmos6:diode tie broken, gate->VoltageBiasXXnXX1Yinner` |
| [`po-hdr-simpletwostage-03`](faults/po-hdr-simpletwostage-03/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 0<->3 (ibias/out)` |
| [`po-hdr-simpletwostage-04`](faults/po-hdr-simpletwostage-04/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 0<->4 (ibias/sourceNmos)` |
| [`po-hdr-simpletwostage-05`](faults/po-hdr-simpletwostage-05/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 0<->5 (ibias/sourcePmos)` |
| [`po-hdr-simpletwostage-12`](faults/po-hdr-simpletwostage-12/) | connectivity | port_order | easy | 1 | 3 | — | `simpletwostageopamp_simpleopamp43_9:header ports 1<->2 (in1/in2)` |
| [`po-hdr-simpletwostage-14`](faults/po-hdr-simpletwostage-14/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 1<->4 (in1/sourceNmos)` |
| [`po-hdr-simpletwostage-15`](faults/po-hdr-simpletwostage-15/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 1<->5 (in1/sourcePmos)` |
| [`po-hdr-simpletwostage-24`](faults/po-hdr-simpletwostage-24/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 2<->4 (in2/sourceNmos)` |
| [`po-hdr-simpletwostage-25`](faults/po-hdr-simpletwostage-25/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 2<->5 (in2/sourcePmos)` |
| [`po-hdr-simpletwostage-34`](faults/po-hdr-simpletwostage-34/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 3<->4 (out/sourceNmos)` |
| [`po-hdr-simpletwostage-35`](faults/po-hdr-simpletwostage-35/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 3<->5 (out/sourcePmos)` |
| [`po-hdr-simpletwostage-45`](faults/po-hdr-simpletwostage-45/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 4<->5 (sourceNmos/sourcePmos)` |
| [`rb1-param-input-width`](faults/rb1-param-input-width/) | parameter | rule_based | medium | 1 | 2 | 7 | `param_wNormalTransistorPmos17 x0.05` |
| [`rb3-conn-output-gate-drain-swap`](faults/rb3-conn-output-gate-drain-swap/) | connectivity | rule_based | easy | 1 | 4 | 9 | `XNormalTransistorNmos7:drain<->gate` |
| [`rb4-struct-remove-diode-load`](faults/rb4-struct-remove-diode-load/) | structural | rule_based | easy | 1 | 4 | 9 | `XDiodeTransistorNmos1:removed` |
| [`sb1-subtle-1`](faults/sb1-subtle-1/) | parameter | subtle_single | hard | 1 | 1 | — | `param_wNormalTransistorPmos13 x0.6666666666666666` |
| [`sb10-subtle-2`](faults/sb10-subtle-2/) | combined | subtle_chain | hard | 2 | 1 | — | `param_wDiodeTransistorNmos4 x0.6666666666666666; param_lDiodeTransistorPmos5 x1.5` |
| [`sb11-subtle-2`](faults/sb11-subtle-2/) | combined | subtle_chain | hard | 2 | 1 | — | `param_wNormalTransistorPmos13 x1.5; param_lDiodeTransistorPmos5 x1.5` |
| [`sb2-subtle-1`](faults/sb2-subtle-1/) | parameter | subtle_single | hard | 1 | 1 | — | `param_wNormalTransistorPmos19 x1.5` |
| [`sb3-subtle-1`](faults/sb3-subtle-1/) | parameter | subtle_single | hard | 1 | 1 | — | `param_wDiodeTransistorNmos4 x1.5` |
| [`sb4-subtle-2`](faults/sb4-subtle-2/) | combined | subtle_chain | hard | 2 | 1 | — | `param_wNormalTransistorPmos13 x1.5; param_lNormalTransistorPmos15 x0.6666666666666666` |
| [`sb5-subtle-2`](faults/sb5-subtle-2/) | combined | subtle_chain | medium | 2 | 2 | — | `param_lNormalTransistorPmos15 x0.6666666666666666; param_wDiodeTransistorNmos4 x0.6666666666666666` |
| [`sb6-subtle-2`](faults/sb6-subtle-2/) | combined | subtle_chain | hard | 2 | 1 | — | `param_wDiodeTransistorNmos4 x0.6666666666666666; param_wNormalTransistorPmos13 x1.5` |
| [`sb7-subtle-2`](faults/sb7-subtle-2/) | combined | subtle_chain | hard | 2 | 1 | — | `param_wDiodeTransistorNmos4 x0.6666666666666666; param_wNormalTransistorPmos19 x0.6666666666666666` |
| [`sb8-subtle-2`](faults/sb8-subtle-2/) | combined | subtle_chain | hard | 2 | 1 | — | `param_wNormalTransistorPmos13 x1.5; param_wNormalTransistorPmos19 x0.6666666666666666` |
| [`sb9-subtle-3`](faults/sb9-subtle-3/) | combined | subtle_chain | hard | 3 | 1 | — | `param_wNormalTransistorPmos19 x0.6666666666666666; param_lDiodeTransistorPmos5 x1.5; param_wDiodeTransistorPmos5 x0.6666666666666666` |
| [`vs-transpose_0-odeTransistorNmos4`](faults/vs-transpose_0-odeTransistorNmos4/) | parameter | value_shape | medium | 1 | 3 | — | `param_wDiodeTransistorNmos4 x0.2089650626235992` |
| [`wr-gate-XDiodeTransistorNmos1-in1`](faults/wr-gate-XDiodeTransistorNmos1-in1/) | connectivity | gate | easy | 1 | 4 | — | `XDiodeTransistorNmos1:gate->in1` |
| [`wr-gate-XDiodeTransistorNmos4-out`](faults/wr-gate-XDiodeTransistorNmos4-out/) | connectivity | gate | easy | 1 | 4 | — | `XDiodeTransistorNmos4:gate->out` |
| [`wr-gate-XNormalTransistorNmos12-in1`](faults/wr-gate-XNormalTransistorNmos12-in1/) | connectivity | gate | medium | 1 | 2 | — | `XNormalTransistorNmos12:gate->in1` |
| [`wr-gate-XNormalTransistorNmos12-outSourceVol`](faults/wr-gate-XNormalTransistorNmos12-outSourceVol/) | connectivity | gate | easy | 1 | 4 | — | `XNormalTransistorNmos12:gate->outSourceVoltageBiasXXnXX2` |
| [`wr-gate-XNormalTransistorNmos8-FirstStageYs`](faults/wr-gate-XNormalTransistorNmos8-FirstStageYs/) | connectivity | gate | hard | 1 | 1 | — | `XNormalTransistorNmos8:gate->FirstStageYsourceGCC1` |
| [`wr-gate-XNormalTransistorPmos13-out`](faults/wr-gate-XNormalTransistorPmos13-out/) | connectivity | gate | medium | 1 | 3 | — | `XNormalTransistorPmos13:gate->out` |
| [`wr-gate-XNormalTransistorPmos17-FirstStageYo`](faults/wr-gate-XNormalTransistorPmos17-FirstStageYo/) | connectivity | gate | easy | 1 | 4 | — | `XNormalTransistorPmos17:gate->FirstStageYout1` |
| [`wr-rail-bulk-XNormalTransistorNmos12-sourcePmos`](faults/wr-rail-bulk-XNormalTransistorNmos12-sourcePmos/) | connectivity | rail | hard | 1 | 1 | — | `XNormalTransistorNmos12:bulk->sourcePmos` |
| [`wr-rail-bulk-XNormalTransistorPmos14-sourceNmos`](faults/wr-rail-bulk-XNormalTransistorPmos14-sourceNmos/) | connectivity | rail | medium | 1 | 2 | — | `XNormalTransistorPmos14:bulk->sourceNmos` |
| [`wr-rail-bulk-XNormalTransistorPmos17-sourceNmos`](faults/wr-rail-bulk-XNormalTransistorPmos17-sourceNmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorPmos17:bulk->sourceNmos` |
| [`wr-rail-src-XDiodeTransistorNmos2-sourcePmos`](faults/wr-rail-src-XDiodeTransistorNmos2-sourcePmos/) | connectivity | rail | easy | 1 | 4 | — | `XDiodeTransistorNmos2:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorNmos10-sourcePmos`](faults/wr-rail-src-XNormalTransistorNmos10-sourcePmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorNmos10:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorNmos7-sourcePmos`](faults/wr-rail-src-XNormalTransistorNmos7-sourcePmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorNmos7:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorNmos9-sourcePmos`](faults/wr-rail-src-XNormalTransistorNmos9-sourcePmos/) | connectivity | rail | medium | 1 | 2 | — | `XNormalTransistorNmos9:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorPmos17-sourceNmos`](faults/wr-rail-src-XNormalTransistorPmos17-sourceNmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorPmos17:source->sourceNmos` |
| [`wr-short-XDiodeTransistorNmos3-FirstStageYs`](faults/wr-short-XDiodeTransistorNmos3-FirstStageYs/) | connectivity | short | easy | 1 | 4 | — | `XDiodeTransistorNmos3:drain->FirstStageYsourceGCC1` |
| [`wr-short-XNormalTransistorNmos11-FirstStageYo`](faults/wr-short-XNormalTransistorNmos11-FirstStageYo/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos11:drain->FirstStageYout1` |
| [`wr-short-XNormalTransistorNmos12-FirstStageYo`](faults/wr-short-XNormalTransistorNmos12-FirstStageYo/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos12:drain->FirstStageYout1` |
| [`wr-short-XNormalTransistorNmos7-FirstStageYo`](faults/wr-short-XNormalTransistorNmos7-FirstStageYo/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos7:drain->FirstStageYout1` |
| [`wr-short-XNormalTransistorNmos8-FirstStageYo`](faults/wr-short-XNormalTransistorNmos8-FirstStageYo/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos8:drain->FirstStageYout1` |
| [`wr-short-XNormalTransistorPmos13-FirstStageYs`](faults/wr-short-XNormalTransistorPmos13-FirstStageYs/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorPmos13:drain->FirstStageYsourceGCC1` |
| [`wr-short-XNormalTransistorPmos16-FirstStageYo`](faults/wr-short-XNormalTransistorPmos16-FirstStageYo/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorPmos16:drain->FirstStageYout1` |

Each folder holds the patch, the exact diff, the broken file, and images of what changed
and what it did.
