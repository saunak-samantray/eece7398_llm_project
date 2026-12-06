# lb_opamp_8_7

**Family** two stage opamp | **PDK** LOADBench continuous SKY130 (reduced_sky130_combined) | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | LOADBench |
| doi | 10.5281/zenodo.21759759 |
| licence | CC-BY-4.0 |
| design | SimpleTwoStageOpAmp_SimpleOpAmp8_7 |

## What it is

A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. The specs that matter are open-loop gain, unity-gain frequency, phase margin and output swing — gain and bandwidth trade against each other, and phase margin is what stops it ringing. This circuit instantiates `SimpleTwoStageOpAmp_SimpleOpAmp8_7` as a block, so a fault inside that block is literally the same netlist as the standalone op-amp task; the two are not independent designs.

## How it works

The same two-stage amplifier built the other way up: NMOS input pair, PMOS mirror load.

**Bias.** `XDiodeTransistorNmos1` is the diode-connected NMOS that turns the `ibias`
current into a gate voltage, and it biases both `XNormalTransistorNmos6` (the tail) and
`XNormalTransistorNmos3` (the output pull-down).

**First stage.** `XNormalTransistorNmos6` sinks the tail current from
`FirstStageYsourceTransconductance`. The NMOS pair is `XNormalTransistorNmos5` (gate
`in1`) and `XNormalTransistorNmos4` (gate `in2`). The load is a PMOS mirror:
`XDiodeTransistorPmos2` on the diode side, `XNormalTransistorPmos8` on the output side,
meeting the signal at `outFirstStage`.

**Second stage.** `XNormalTransistorPmos7` is the common-source device this time, pulling
`out` up, with `XNormalTransistorNmos3` as the current-source load pulling down.

**Why it is here.** It is the mirror image of `lb_opamp_1_1`: same topology, opposite
polarity. An agent that has learned "the input pair is PMOS" from one circuit gets that
assumption tested by the other.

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

Rendered from `reference/dut.spice`: **9 devices** across **9 nets**, with ports `ibias`, `in1`, `in2`, `out`, `sourceNmos`, `sourcePmos`.
Boxes are devices, ellipses are nets, edge labels are terminal roles. Supply nets are
pinned to the top of the drawing and ground to the bottom.

This is the same circuit as the schematic above, drawn a different way: here every net is
a node of its own, so it shows the raw connectivity without any placement decision at all.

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

**78 retained** out of 109 candidates generated.

| instance | category | made by | difficulty | faults | fails | of 9 points | target |
|---|---|---|---|---|---|---|---|
| [`bmlit-DiodeTransistorNmos1-x1.6`](faults/bmlit-DiodeTransistorNmos1-x1.6/) | parameter | mismatch | hard | 1 | 1 | — | `param_lDiodeTransistorNmos1 x1.6` |
| [`bmlit-ormalTransistorNmos4-x1.6`](faults/bmlit-ormalTransistorNmos4-x1.6/) | parameter | mismatch | hard | 1 | 1 | — | `param_lNormalTransistorNmos4 x1.6` |
| [`cb1-combined`](faults/cb1-combined/) | combined | combined | easy | 2 | 4 | 9 | `XNormalTransistorPmos7:pfet->nfet; XNormalTransistorPmos8:removed` |
| [`cb2-combined`](faults/cb2-combined/) | combined | combined | medium | 2 | 2 | 9 | `param_lDiodeTransistorPmos2 x0.1; param_wNormalTransistorNmos6 x0.1` |
| [`cb3x1-same_type`](faults/cb3x1-same_type/) | combined | combined_3 | medium | 3 | 2 | — | `param_wNormalTransistorNmos5 x0.05; param_wNormalTransistorNmos6 x0.1; param_lDiodeTransistorPmos2 x0.1` |
| [`cb3x2-mixed_type`](faults/cb3x2-mixed_type/) | combined | combined_3 | easy | 3 | 4 | — | `XNormalTransistorPmos7:pfet->nfet; XNormalTransistorPmos8:removed; XNormalTransistorNmos6:gate<->bulk` |
| [`cb3x3-mixed_type`](faults/cb3x3-mixed_type/) | combined | combined_3 | easy | 3 | 4 | — | `XNormalTransistorNmos3:drain<->gate; XNormalTransistorPmos8:removed; XNormalTransistorNmos6:gate<->bulk` |
| [`cb3x4-mixed_type`](faults/cb3x4-mixed_type/) | combined | combined_3 | easy | 3 | 4 | — | `XNormalTransistorNmos3:drain<->gate; XNormalTransistorPmos7:pfet->nfet; XNormalTransistorPmos8:removed` |
| [`fz1-parameter`](faults/fz1-parameter/) | parameter | fuzzed | hard | 1 | 1 | 9 | `param_wNormalTransistorNmos6 x0.1` |
| [`fz2-structural`](faults/fz2-structural/) | structural | fuzzed | easy | 1 | 4 | 9 | `XNormalTransistorPmos7:pfet->nfet` |
| [`fz3-structural`](faults/fz3-structural/) | structural | fuzzed | easy | 1 | 4 | 9 | `XNormalTransistorPmos8:removed` |
| [`fz4-parameter`](faults/fz4-parameter/) | parameter | fuzzed | hard | 1 | 1 | 8 | `param_lDiodeTransistorPmos2 x0.1` |
| [`fz5-connectivity`](faults/fz5-connectivity/) | connectivity | fuzzed | hard | 1 | 1 | 9 | `XNormalTransistorNmos6:gate<->bulk` |
| [`mr-diode-XNormalTransistorNmos3`](faults/mr-diode-XNormalTransistorNmos3/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorNmos3:gate ibias->own drain out (diode-connected)` |
| [`mr-diode-XNormalTransistorNmos4`](faults/mr-diode-XNormalTransistorNmos4/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorNmos4:gate in2->own drain outFirstStage (diode-connected)` |
| [`mr-diode-XNormalTransistorNmos5`](faults/mr-diode-XNormalTransistorNmos5/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorNmos5:gate in1->own drain FirstStageYout1 (diode-connected)` |
| [`mr-diode-XNormalTransistorNmos6`](faults/mr-diode-XNormalTransistorNmos6/) | connectivity | mirror | hard | 1 | 1 | — | `XNormalTransistorNmos6:gate ibias->own drain FirstStageYsourceTransconductance (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos7`](faults/mr-diode-XNormalTransistorPmos7/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorPmos7:gate outFirstStage->own drain out (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos8`](faults/mr-diode-XNormalTransistorPmos8/) | connectivity | mirror | medium | 1 | 2 | — | `XNormalTransistorPmos8:gate FirstStageYout1->own drain outFirstStage (diode-connected)` |
| [`mr-release-XDiodeTransistorNmos1-FirstStage`](faults/mr-release-XDiodeTransistorNmos1-FirstStage/) | connectivity | mirror | easy | 1 | 3 | — | `XDiodeTransistorNmos1:diode tie broken, gate->FirstStageYsourceTransconductance` |
| [`mr-release-XDiodeTransistorNmos1-in1`](faults/mr-release-XDiodeTransistorNmos1-in1/) | connectivity | mirror | easy | 1 | 3 | — | `XDiodeTransistorNmos1:diode tie broken, gate->in1` |
| [`mr-release-XDiodeTransistorNmos1-in2`](faults/mr-release-XDiodeTransistorNmos1-in2/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos1:diode tie broken, gate->in2` |
| [`mr-release-XDiodeTransistorPmos2-in1`](faults/mr-release-XDiodeTransistorPmos2-in1/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorPmos2:diode tie broken, gate->in1` |
| [`po-hdr-simpletwostage-03`](faults/po-hdr-simpletwostage-03/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp8_7:header ports 0<->3 (ibias/out)` |
| [`po-hdr-simpletwostage-04`](faults/po-hdr-simpletwostage-04/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp8_7:header ports 0<->4 (ibias/sourceNmos)` |
| [`po-hdr-simpletwostage-05`](faults/po-hdr-simpletwostage-05/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp8_7:header ports 0<->5 (ibias/sourcePmos)` |
| [`po-hdr-simpletwostage-12`](faults/po-hdr-simpletwostage-12/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp8_7:header ports 1<->2 (in1/in2)` |
| [`po-hdr-simpletwostage-14`](faults/po-hdr-simpletwostage-14/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp8_7:header ports 1<->4 (in1/sourceNmos)` |
| [`po-hdr-simpletwostage-15`](faults/po-hdr-simpletwostage-15/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp8_7:header ports 1<->5 (in1/sourcePmos)` |
| [`po-hdr-simpletwostage-24`](faults/po-hdr-simpletwostage-24/) | connectivity | port_order | easy | 1 | 2 | — | `simpletwostageopamp_simpleopamp8_7:header ports 2<->4 (in2/sourceNmos)` |
| [`po-hdr-simpletwostage-25`](faults/po-hdr-simpletwostage-25/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp8_7:header ports 2<->5 (in2/sourcePmos)` |
| [`po-hdr-simpletwostage-34`](faults/po-hdr-simpletwostage-34/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp8_7:header ports 3<->4 (out/sourceNmos)` |
| [`po-hdr-simpletwostage-35`](faults/po-hdr-simpletwostage-35/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp8_7:header ports 3<->5 (out/sourcePmos)` |
| [`po-hdr-simpletwostage-45`](faults/po-hdr-simpletwostage-45/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp8_7:header ports 4<->5 (sourceNmos/sourcePmos)` |
| [`rb1-param-input-width`](faults/rb1-param-input-width/) | parameter | rule_based | medium | 1 | 2 | 6 | `param_wNormalTransistorNmos5 x0.05` |
| [`rb3-conn-output-gate-drain-swap`](faults/rb3-conn-output-gate-drain-swap/) | connectivity | rule_based | easy | 1 | 4 | 9 | `XNormalTransistorNmos3:drain<->gate` |
| [`sb1-subtle-1`](faults/sb1-subtle-1/) | parameter | subtle_single | hard | 1 | 1 | — | `param_wDiodeTransistorNmos1 x0.6666666666666666` |
| [`sb10-subtle-2`](faults/sb10-subtle-2/) | combined | subtle_chain | medium | 2 | 3 | — | `param_wNormalTransistorNmos6 x1.5; param_wNormalTransistorPmos8 x0.6666666666666666` |
| [`sb11-subtle-2`](faults/sb11-subtle-2/) | combined | subtle_chain | hard | 2 | 1 | — | `param_wNormalTransistorNmos6 x1.5; param_lDiodeTransistorPmos2 x1.5` |
| [`sb12-subtle-3`](faults/sb12-subtle-3/) | combined | subtle_chain | medium | 3 | 3 | — | `param_wNormalTransistorPmos8 x0.6666666666666666; param_lDiodeTransistorPmos2 x1.5; param_wDiodeTransistorPmos2 x0.6666666666666666` |
| [`sb13-subtle-3`](faults/sb13-subtle-3/) | combined | subtle_chain | medium | 3 | 3 | — | `param_lNormalTransistorPmos8 x1.5; param_lDiodeTransistorPmos2 x1.5; param_wDiodeTransistorPmos2 x0.6666666666666666` |
| [`sb2-subtle-1`](faults/sb2-subtle-1/) | parameter | subtle_single | hard | 1 | 1 | — | `param_wNormalTransistorPmos7 x0.6666666666666666` |
| [`sb3-subtle-1`](faults/sb3-subtle-1/) | parameter | subtle_single | hard | 1 | 1 | — | `param_lNormalTransistorPmos7 x1.5` |
| [`sb4-subtle-1`](faults/sb4-subtle-1/) | parameter | subtle_single | hard | 1 | 1 | — | `param_lDiodeTransistorNmos1 x1.5` |
| [`sb5-subtle-2`](faults/sb5-subtle-2/) | combined | subtle_chain | hard | 2 | 1 | — | `param_lNormalTransistorPmos8 x0.6666666666666666; param_lDiodeTransistorPmos2 x0.6666666666666666` |
| [`sb6-subtle-3`](faults/sb6-subtle-3/) | combined | subtle_chain | hard | 3 | 1 | — | `param_lDiodeTransistorPmos2 x0.6666666666666666; param_wNormalTransistorNmos3 x0.6666666666666666; param_wDiodeTransistorPmos2 x0.6666666666666666` |
| [`sb7-subtle-3`](faults/sb7-subtle-3/) | combined | subtle_chain | hard | 3 | 1 | — | `param_wNormalTransistorNmos3 x0.6666666666666666; param_lNormalTransistorPmos8 x0.6666666666666666; param_lDiodeTransistorPmos2 x0.6666666666666666` |
| [`sb8-subtle-3`](faults/sb8-subtle-3/) | combined | subtle_chain | easy | 3 | 4 | — | `param_wNormalTransistorPmos8 x0.6666666666666666; param_lNormalTransistorPmos8 x1.5; param_wNormalTransistorNmos6 x1.5` |
| [`sb9-subtle-2`](faults/sb9-subtle-2/) | combined | subtle_chain | medium | 2 | 3 | — | `param_lNormalTransistorPmos8 x1.5; param_wNormalTransistorNmos6 x1.5` |
| [`vs-decade_down-odeTransistorPmos2`](faults/vs-decade_down-odeTransistorPmos2/) | parameter | value_shape | hard | 1 | 1 | — | `param_wDiodeTransistorPmos2 x0.1` |
| [`vs-decade_up-malTransistorNmos3`](faults/vs-decade_up-malTransistorNmos3/) | parameter | value_shape | hard | 1 | 1 | — | `param_lNormalTransistorNmos3 x10.0` |
| [`vs-decade_up-odeTransistorNmos1-0029`](faults/vs-decade_up-odeTransistorNmos1-0029/) | parameter | value_shape | easy | 1 | 4 | — | `param_lDiodeTransistorNmos1 x10.0` |
| [`vs-decade_up-odeTransistorNmos1-0031`](faults/vs-decade_up-odeTransistorNmos1-0031/) | parameter | value_shape | hard | 1 | 1 | — | `param_wDiodeTransistorNmos1 x10.0` |
| [`vs-decade_up-odeTransistorNmos1-0032`](faults/vs-decade_up-odeTransistorNmos1-0032/) | parameter | value_shape | hard | 1 | 1 | — | `param_mDiodeTransistorNmos1 x10.0` |
| [`vs-decade_up-odeTransistorPmos2`](faults/vs-decade_up-odeTransistorPmos2/) | parameter | value_shape | hard | 1 | 1 | — | `param_mDiodeTransistorPmos2 x10.0` |
| [`vs-transpose_0-malTransistorNmos3`](faults/vs-transpose_0-malTransistorNmos3/) | parameter | value_shape | hard | 1 | 1 | — | `param_wNormalTransistorNmos3 x0.34938975168375525` |
| [`vs-transpose_0-odeTransistorNmos1`](faults/vs-transpose_0-odeTransistorNmos1/) | parameter | value_shape | easy | 1 | 4 | — | `param_lDiodeTransistorNmos1 x9.63013698630137` |
| [`wr-gate-XDiodeTransistorNmos1-outFirstStag`](faults/wr-gate-XDiodeTransistorNmos1-outFirstStag/) | connectivity | gate | easy | 1 | 3 | — | `XDiodeTransistorNmos1:gate->outFirstStage` |
| [`wr-gate-XDiodeTransistorPmos2-out`](faults/wr-gate-XDiodeTransistorPmos2-out/) | connectivity | gate | medium | 1 | 3 | — | `XDiodeTransistorPmos2:gate->out` |
| [`wr-gate-XNormalTransistorNmos4-FirstStageYo`](faults/wr-gate-XNormalTransistorNmos4-FirstStageYo/) | connectivity | gate | easy | 1 | 4 | — | `XNormalTransistorNmos4:gate->FirstStageYout1` |
| [`wr-gate-XNormalTransistorNmos5-ibias`](faults/wr-gate-XNormalTransistorNmos5-ibias/) | connectivity | gate | easy | 1 | 4 | — | `XNormalTransistorNmos5:gate->ibias` |
| [`wr-gate-XNormalTransistorNmos6-out`](faults/wr-gate-XNormalTransistorNmos6-out/) | connectivity | gate | easy | 1 | 4 | — | `XNormalTransistorNmos6:gate->out` |
| [`wr-gate-XNormalTransistorPmos7-in2`](faults/wr-gate-XNormalTransistorPmos7-in2/) | connectivity | gate | easy | 1 | 4 | — | `XNormalTransistorPmos7:gate->in2` |
| [`wr-rail-src-XDiodeTransistorNmos1-sourcePmos`](faults/wr-rail-src-XDiodeTransistorNmos1-sourcePmos/) | connectivity | rail | easy | 1 | 4 | — | `XDiodeTransistorNmos1:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorNmos3-sourcePmos`](faults/wr-rail-src-XNormalTransistorNmos3-sourcePmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorNmos3:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorNmos4-sourceNmos`](faults/wr-rail-src-XNormalTransistorNmos4-sourceNmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorNmos4:source->sourceNmos` |
| [`wr-rail-src-XNormalTransistorNmos4-sourcePmos`](faults/wr-rail-src-XNormalTransistorNmos4-sourcePmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorNmos4:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorNmos5-sourceNmos`](faults/wr-rail-src-XNormalTransistorNmos5-sourceNmos/) | connectivity | rail | medium | 1 | 3 | — | `XNormalTransistorNmos5:source->sourceNmos` |
| [`wr-rail-src-XNormalTransistorNmos6-sourcePmos`](faults/wr-rail-src-XNormalTransistorNmos6-sourcePmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorNmos6:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorPmos7-sourceNmos`](faults/wr-rail-src-XNormalTransistorPmos7-sourceNmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorPmos7:source->sourceNmos` |
| [`wr-rail-src-XNormalTransistorPmos8-sourceNmos`](faults/wr-rail-src-XNormalTransistorPmos8-sourceNmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorPmos8:source->sourceNmos` |
| [`wr-short-XNormalTransistorNmos3-FirstStageYo`](faults/wr-short-XNormalTransistorNmos3-FirstStageYo/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos3:drain->FirstStageYout1` |
| [`wr-short-XNormalTransistorNmos3-FirstStageYs`](faults/wr-short-XNormalTransistorNmos3-FirstStageYs/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos3:drain->FirstStageYsourceTransconductance` |
| [`wr-short-XNormalTransistorNmos4-FirstStageYo`](faults/wr-short-XNormalTransistorNmos4-FirstStageYo/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos4:drain->FirstStageYout1` |
| [`wr-short-XNormalTransistorNmos5-ibias`](faults/wr-short-XNormalTransistorNmos5-ibias/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos5:drain->ibias` |
| [`wr-short-XNormalTransistorNmos6-FirstStageYo`](faults/wr-short-XNormalTransistorNmos6-FirstStageYo/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos6:drain->FirstStageYout1` |
| [`wr-short-XNormalTransistorPmos7-FirstStageYo`](faults/wr-short-XNormalTransistorPmos7-FirstStageYo/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorPmos7:drain->FirstStageYout1` |
| [`wr-short-XNormalTransistorPmos8-FirstStageYo`](faults/wr-short-XNormalTransistorPmos8-FirstStageYo/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorPmos8:drain->FirstStageYout1` |

Each folder holds the patch, the exact diff, the broken file, and images of what changed
and what it did.
