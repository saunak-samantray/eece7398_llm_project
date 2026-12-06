# lb_opamp_1_1

**Family** two stage opamp | **PDK** LOADBench continuous SKY130 (reduced_sky130_combined) | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | LOADBench |
| doi | 10.5281/zenodo.21759759 |
| licence | CC-BY-4.0 |
| design | SimpleTwoStageOpAmp_SimpleOpAmp1_1 |

## What it is

A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. The specs that matter are open-loop gain, unity-gain frequency, phase margin and output swing — gain and bandwidth trade against each other, and phase margin is what stops it ringing. This circuit instantiates `SimpleTwoStageOpAmp_SimpleOpAmp1_1` as a block, so a fault inside that block is literally the same netlist as the standalone op-amp task; the two are not independent designs.

## How it works

Two-stage Miller-compensated op-amp with a PMOS input pair.

**Bias.** An external current pulled out of `ibias` flows through
`XDiodeTransistorPmos2`, a PMOS wired as a diode. The gate voltage this creates is the
circuit's bias reference, and it is shared by `XNormalTransistorPmos8` and
`XNormalTransistorPmos5` -- so one external current sets both the first-stage tail
current and the output-stage pull-up current.

**First stage.** `XNormalTransistorPmos8` sources the tail current into
`FirstStageYsourceTransconductance`. The differential pair `XNormalTransistorPmos7`
(gate `in1`) and `XNormalTransistorPmos6` (gate `in2`) sit on that node and split the
tail current according to the input difference. Their drains land on an NMOS current
mirror: `XDiodeTransistorNmos1` is the diode side, `XNormalTransistorNmos4` the output
side. The mirror folds both halves of the differential signal into one node,
`outFirstStage`.

**Second stage.** `outFirstStage` drives the gate of `XNormalTransistorNmos3`, a common
-source NMOS, with `XNormalTransistorPmos5` acting as its current-source load. The
output is `out`.

**Compensation.** `Capacitor2` bridges `outFirstStage` and `out`. It splits the two
poles apart -- pulling the first-stage pole down and pushing the output pole up -- which
is what buys the phase margin that `pm_deg` measures.

**What the specs are watching.** `gain_dB` is the product of the two stages' gains, so
it moves if anything changes the current in either. `ugf_Hz` is set by the input pair's
transconductance divided by `Capacitor2`, which is why the pair's width and the
capacitor value are the two most direct handles on it. `pm_deg` fails when the output
pole moves in without the compensation following. `swing_V` depends on the output
devices staying in saturation.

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

### Devices sized together

These groups carry the same size, because the netlist defines one device's width,
length and multiplier in terms of another's. One edit to that shared number moves
every device in the group — which is why some parameter faults mark more than one
device in the pictures.

| group | devices |
|---|---|
| 1 | `XDiodeTransistorNmos1`, `XNormalTransistorNmos4` |
| 2 | `XNormalTransistorPmos6`, `XNormalTransistorPmos7` |

## Connectivity graph

![topology](images/topology.svg)

Rendered from `reference/dut.spice`: **9 devices** across **9 nets**, with ports `ibias`, `in1`, `in2`, `out`, `sourceNmos`, `sourcePmos`.
Boxes are devices, ellipses are nets, edge labels are terminal roles. Supply nets are
pinned to the top of the drawing and ground to the bottom.

This is the same circuit as the schematic above, drawn a different way: here every net is
a node of its own, so it shows the raw connectivity without any placement decision at all.

![SimpleTwoStageOpAmp_SimpleOpAmp1_1](images/subcircuit-SimpleTwoStageOpAmp_SimpleOpAmp1_1.svg)

`SimpleTwoStageOpAmp_SimpleOpAmp1_1` is instantiated inside this circuit; the block above is its contents.

## Devices

| device | kind | terminals | model / value |
|---|---|---|---|
| `Capacitor2` | cap | outFirstStage, out | `{param_cCapacitor2}` |
| `XDiodeTransistorNmos1` | nfet | D=FirstStageYout1, G=FirstStageYout1, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XDiodeTransistorPmos2` | pfet | D=ibias, G=ibias, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorNmos3` | nfet | D=out, G=outFirstStage, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos4` | nfet | D=outFirstStage, G=FirstStageYout1, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorPmos5` | pfet | D=out, G=ibias, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos6` | pfet | D=outFirstStage, G=in2, S=FirstStageYsourceTransconductance, B=FirstStageYsourceTransconductance | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos7` | pfet | D=FirstStageYout1, G=in1, S=FirstStageYsourceTransconductance, B=FirstStageYsourceTransconductance | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos8` | pfet | D=FirstStageYsourceTransconductance, G=ibias, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |

## What it has to achieve

| spec | requirement | analysis | where the limit comes from |
|---|---|---|---|
| `gain_dB` | > 55.018 | AC, open loop | verified worst case 61.018 dB, 6 dB margin |
| `ugf_Hz` | > 1.02776e+08 | AC, unity-gain frequency | verified worst case 164441800 Hz, 1.6x margin |
| `pm_deg` | > 54.982 | AC, phase margin | verified worst case 60.682 deg, 5.7 deg margin |
| `swing_V` | > 0.999 | DC sweep, output range | verified worst case 1.229 V, 0.23 V margin |

Verified at **all nine** points: supplies [1.62, 1.8, 1.98] V × temperatures [-40, 27, 125] °C, corner `tt`. The reference passes every spec at every one of them; that is the precondition for injecting any fault.

![reference response](images/response.png)

Reference frequency response at the nominal point, with spec limits drawn.

## Faults built on this circuit

**66 retained** out of 94 candidates generated.

| instance | category | made by | difficulty | faults | fails | of 9 points | target |
|---|---|---|---|---|---|---|---|
| [`bm-ormalTransistorPmos5-x1.6`](faults/bm-ormalTransistorPmos5-x1.6/) | parameter | mismatch | hard | 1 | 1 | — | `param_lNormalTransistorPmos5 unmatched from param_lDiodeTransistorPmos2 (x1.6)` |
| [`bm-ormalTransistorPmos8-x0.6`](faults/bm-ormalTransistorPmos8-x0.6/) | parameter | mismatch | hard | 1 | 1 | — | `param_lNormalTransistorPmos8 unmatched from param_lDiodeTransistorPmos2 (x0.6)` |
| [`cb1-combined`](faults/cb1-combined/) | combined | combined | easy | 2 | 4 | 9 | `XNormalTransistorPmos7:pfet->nfet; XNormalTransistorPmos8:removed` |
| [`cb3-combined`](faults/cb3-combined/) | combined | combined | easy | 2 | 4 | 9 | `XNormalTransistorNmos3:drain<->gate; XNormalTransistorPmos8:removed` |
| [`fz1-parameter`](faults/fz1-parameter/) | parameter | fuzzed | hard | 1 | 1 | 7 | `param_wNormalTransistorPmos6 x0.1` |
| [`fz2-structural`](faults/fz2-structural/) | structural | fuzzed | easy | 1 | 4 | 9 | `XNormalTransistorPmos7:pfet->nfet` |
| [`fz3-structural`](faults/fz3-structural/) | structural | fuzzed | easy | 1 | 4 | 9 | `XNormalTransistorPmos8:removed` |
| [`fz5-connectivity`](faults/fz5-connectivity/) | connectivity | fuzzed | medium | 1 | 2 | 9 | `XNormalTransistorPmos6:gate<->bulk` |
| [`mr-diode-XNormalTransistorNmos3`](faults/mr-diode-XNormalTransistorNmos3/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorNmos3:gate outFirstStage->own drain out (diode-connected)` |
| [`mr-diode-XNormalTransistorNmos4`](faults/mr-diode-XNormalTransistorNmos4/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorNmos4:gate FirstStageYout1->own drain outFirstStage (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos5`](faults/mr-diode-XNormalTransistorPmos5/) | connectivity | mirror | medium | 1 | 3 | — | `XNormalTransistorPmos5:gate ibias->own drain out (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos6`](faults/mr-diode-XNormalTransistorPmos6/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorPmos6:gate in2->own drain outFirstStage (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos7`](faults/mr-diode-XNormalTransistorPmos7/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorPmos7:gate in1->own drain FirstStageYout1 (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos8`](faults/mr-diode-XNormalTransistorPmos8/) | connectivity | mirror | hard | 1 | 1 | — | `XNormalTransistorPmos8:gate ibias->own drain FirstStageYsourceTransconductance (diode-connected)` |
| [`mr-release-XDiodeTransistorNmos1-FirstStage`](faults/mr-release-XDiodeTransistorNmos1-FirstStage/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorNmos1:diode tie broken, gate->FirstStageYsourceTransconductance` |
| [`mr-release-XDiodeTransistorNmos1-ibias`](faults/mr-release-XDiodeTransistorNmos1-ibias/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorNmos1:diode tie broken, gate->ibias` |
| [`mr-release-XDiodeTransistorNmos1-in1`](faults/mr-release-XDiodeTransistorNmos1-in1/) | connectivity | mirror | hard | 1 | 1 | — | `XDiodeTransistorNmos1:diode tie broken, gate->in1` |
| [`mr-release-XDiodeTransistorNmos1-in2`](faults/mr-release-XDiodeTransistorNmos1-in2/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorNmos1:diode tie broken, gate->in2` |
| [`mr-release-XDiodeTransistorPmos2-FirstStage-0025`](faults/mr-release-XDiodeTransistorPmos2-FirstStage-0025/) | connectivity | mirror | hard | 1 | 1 | — | `XDiodeTransistorPmos2:diode tie broken, gate->FirstStageYout1` |
| [`mr-release-XDiodeTransistorPmos2-FirstStage-0026`](faults/mr-release-XDiodeTransistorPmos2-FirstStage-0026/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorPmos2:diode tie broken, gate->FirstStageYsourceTransconductance` |
| [`mr-release-XDiodeTransistorPmos2-in1`](faults/mr-release-XDiodeTransistorPmos2-in1/) | connectivity | mirror | hard | 1 | 1 | — | `XDiodeTransistorPmos2:diode tie broken, gate->in1` |
| [`mr-release-XDiodeTransistorPmos2-in2`](faults/mr-release-XDiodeTransistorPmos2-in2/) | connectivity | mirror | hard | 1 | 1 | — | `XDiodeTransistorPmos2:diode tie broken, gate->in2` |
| [`po-hdr-simpletwostage-03`](faults/po-hdr-simpletwostage-03/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp1_1:header ports 0<->3 (ibias/out)` |
| [`po-hdr-simpletwostage-04`](faults/po-hdr-simpletwostage-04/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp1_1:header ports 0<->4 (ibias/sourceNmos)` |
| [`po-hdr-simpletwostage-05`](faults/po-hdr-simpletwostage-05/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp1_1:header ports 0<->5 (ibias/sourcePmos)` |
| [`po-hdr-simpletwostage-12`](faults/po-hdr-simpletwostage-12/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp1_1:header ports 1<->2 (in1/in2)` |
| [`po-hdr-simpletwostage-14`](faults/po-hdr-simpletwostage-14/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp1_1:header ports 1<->4 (in1/sourceNmos)` |
| [`po-hdr-simpletwostage-15`](faults/po-hdr-simpletwostage-15/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp1_1:header ports 1<->5 (in1/sourcePmos)` |
| [`po-hdr-simpletwostage-24`](faults/po-hdr-simpletwostage-24/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp1_1:header ports 2<->4 (in2/sourceNmos)` |
| [`po-hdr-simpletwostage-25`](faults/po-hdr-simpletwostage-25/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp1_1:header ports 2<->5 (in2/sourcePmos)` |
| [`po-hdr-simpletwostage-34`](faults/po-hdr-simpletwostage-34/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp1_1:header ports 3<->4 (out/sourceNmos)` |
| [`po-hdr-simpletwostage-35`](faults/po-hdr-simpletwostage-35/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp1_1:header ports 3<->5 (out/sourcePmos)` |
| [`po-hdr-simpletwostage-45`](faults/po-hdr-simpletwostage-45/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp1_1:header ports 4<->5 (sourceNmos/sourcePmos)` |
| [`rb1-param-input-width`](faults/rb1-param-input-width/) | parameter | rule_based | hard | 1 | 1 | 9 | `param_wNormalTransistorPmos6 x0.05` |
| [`rb3-conn-output-gate-drain-swap`](faults/rb3-conn-output-gate-drain-swap/) | connectivity | rule_based | easy | 1 | 4 | 9 | `XNormalTransistorNmos3:drain<->gate` |
| [`rb4-struct-remove-diode-load`](faults/rb4-struct-remove-diode-load/) | structural | rule_based | easy | 1 | 4 | 9 | `XDiodeTransistorNmos1:removed` |
| [`vs-decade_down-odeTransistorNmos1-0034`](faults/vs-decade_down-odeTransistorNmos1-0034/) | parameter | value_shape | hard | 1 | 1 | — | `param_lDiodeTransistorNmos1 x0.1` |
| [`vs-decade_down-odeTransistorNmos1-0036`](faults/vs-decade_down-odeTransistorNmos1-0036/) | parameter | value_shape | hard | 1 | 1 | — | `param_wDiodeTransistorNmos1 x0.1` |
| [`vs-decade_up-malTransistorNmos3`](faults/vs-decade_up-malTransistorNmos3/) | parameter | value_shape | hard | 1 | 1 | — | `param_lNormalTransistorNmos3 x10.0` |
| [`vs-decade_up-odeTransistorPmos2-0040`](faults/vs-decade_up-odeTransistorPmos2-0040/) | parameter | value_shape | hard | 1 | 1 | — | `param_wDiodeTransistorPmos2 x10.0` |
| [`vs-decade_up-odeTransistorPmos2-0042`](faults/vs-decade_up-odeTransistorPmos2-0042/) | parameter | value_shape | hard | 1 | 1 | — | `param_mDiodeTransistorPmos2 x10.0` |
| [`vs-transpose_0-malTransistorNmos3`](faults/vs-transpose_0-malTransistorNmos3/) | parameter | value_shape | hard | 1 | 1 | — | `param_lNormalTransistorNmos3 x7.666666666666665` |
| [`vs-transpose_0-odeTransistorNmos1`](faults/vs-transpose_0-odeTransistorNmos1/) | parameter | value_shape | hard | 1 | 1 | — | `param_wDiodeTransistorNmos1 x0.10458155769645314` |
| [`vs-transpose_1-malTransistorNmos3`](faults/vs-transpose_1-malTransistorNmos3/) | parameter | value_shape | hard | 1 | 1 | — | `param_lNormalTransistorNmos3 x2.6666666666666665` |
| [`wr-gate-XDiodeTransistorNmos1-outFirstStag`](faults/wr-gate-XDiodeTransistorNmos1-outFirstStag/) | connectivity | gate | easy | 1 | 4 | — | `XDiodeTransistorNmos1:gate->outFirstStage` |
| [`wr-gate-XDiodeTransistorPmos2-out`](faults/wr-gate-XDiodeTransistorPmos2-out/) | connectivity | gate | medium | 1 | 3 | — | `XDiodeTransistorPmos2:gate->out` |
| [`wr-gate-XNormalTransistorNmos4-FirstStageYs`](faults/wr-gate-XNormalTransistorNmos4-FirstStageYs/) | connectivity | gate | easy | 1 | 4 | — | `XNormalTransistorNmos4:gate->FirstStageYsourceTransconductance` |
| [`wr-gate-XNormalTransistorPmos6-out`](faults/wr-gate-XNormalTransistorPmos6-out/) | connectivity | gate | easy | 1 | 4 | — | `XNormalTransistorPmos6:gate->out` |
| [`wr-gate-XNormalTransistorPmos7-out`](faults/wr-gate-XNormalTransistorPmos7-out/) | connectivity | gate | easy | 1 | 2 | — | `XNormalTransistorPmos7:gate->out` |
| [`wr-gate-XNormalTransistorPmos8-outFirstStag`](faults/wr-gate-XNormalTransistorPmos8-outFirstStag/) | connectivity | gate | hard | 1 | 1 | — | `XNormalTransistorPmos8:gate->outFirstStage` |
| [`wr-rail-bulk-XNormalTransistorNmos4-sourcePmos`](faults/wr-rail-bulk-XNormalTransistorNmos4-sourcePmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorNmos4:bulk->sourcePmos` |
| [`wr-rail-bulk-XNormalTransistorPmos7-sourceNmos`](faults/wr-rail-bulk-XNormalTransistorPmos7-sourceNmos/) | connectivity | rail | medium | 1 | 2 | — | `XNormalTransistorPmos7:bulk->sourceNmos` |
| [`wr-rail-src-XDiodeTransistorNmos1-sourcePmos`](faults/wr-rail-src-XDiodeTransistorNmos1-sourcePmos/) | connectivity | rail | easy | 1 | 4 | — | `XDiodeTransistorNmos1:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorNmos3-sourcePmos`](faults/wr-rail-src-XNormalTransistorNmos3-sourcePmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorNmos3:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorNmos4-sourcePmos`](faults/wr-rail-src-XNormalTransistorNmos4-sourcePmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorNmos4:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorPmos6-sourceNmos`](faults/wr-rail-src-XNormalTransistorPmos6-sourceNmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorPmos6:source->sourceNmos` |
| [`wr-rail-src-XNormalTransistorPmos7-sourceNmos`](faults/wr-rail-src-XNormalTransistorPmos7-sourceNmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorPmos7:source->sourceNmos` |
| [`wr-rail-src-XNormalTransistorPmos8-sourceNmos`](faults/wr-rail-src-XNormalTransistorPmos8-sourceNmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorPmos8:source->sourceNmos` |
| [`wr-short-XDiodeTransistorNmos1-FirstStageYs`](faults/wr-short-XDiodeTransistorNmos1-FirstStageYs/) | connectivity | short | easy | 1 | 4 | — | `XDiodeTransistorNmos1:drain->FirstStageYsourceTransconductance` |
| [`wr-short-XNormalTransistorNmos3-FirstStageYo`](faults/wr-short-XNormalTransistorNmos3-FirstStageYo/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos3:drain->FirstStageYout1` |
| [`wr-short-XNormalTransistorNmos3-FirstStageYs`](faults/wr-short-XNormalTransistorNmos3-FirstStageYs/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos3:drain->FirstStageYsourceTransconductance` |
| [`wr-short-XNormalTransistorNmos4-FirstStageYo`](faults/wr-short-XNormalTransistorNmos4-FirstStageYo/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos4:drain->FirstStageYout1` |
| [`wr-short-XNormalTransistorPmos5-FirstStageYs`](faults/wr-short-XNormalTransistorPmos5-FirstStageYs/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorPmos5:drain->FirstStageYsourceTransconductance` |
| [`wr-short-XNormalTransistorPmos6-FirstStageYo`](faults/wr-short-XNormalTransistorPmos6-FirstStageYo/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorPmos6:drain->FirstStageYout1` |
| [`wr-short-XNormalTransistorPmos7-FirstStageYs`](faults/wr-short-XNormalTransistorPmos7-FirstStageYs/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorPmos7:drain->FirstStageYsourceTransconductance` |
| [`wr-short-XNormalTransistorPmos8-FirstStageYo`](faults/wr-short-XNormalTransistorPmos8-FirstStageYo/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorPmos8:drain->FirstStageYout1` |

Each folder holds the patch, the exact diff, the broken file, and images of what changed
and what it did.
