# lb_opamp_33_7

**Family** two stage opamp | **split** development | **PDK** LOADBench continuous SKY130 (reduced_sky130_combined) | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | LOADBench |
| doi | 10.5281/zenodo.21759759 |
| licence | CC-BY-4.0 |
| design | SimpleTwoStageOpAmp_SimpleOpAmp33_7 |

## What it is

A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. The specs that matter are open-loop gain, unity-gain frequency, phase margin and output swing — gain and bandwidth trade against each other, and phase margin is what stops it ringing. This circuit instantiates `SimpleTwoStageOpAmp_SimpleOpAmp33_7` as a block; a fault inside that block is literally the same netlist as the standalone op-amp task, which is why the two are pinned to the same side of the development/held-out split.

## How it works

Two-stage op-amp with an NMOS pair, a cascoded tail and a cascoded load.

**Bias.** `XDiodeTransistorNmos1` takes the `ibias` current. Three separate bias strings
hang off it, each a PMOS over an NMOS: `XDiodeTransistorPmos3` over
`XNormalTransistorNmos6` makes `inputVoltageBiasXXpXX1`; `XDiodeTransistorPmos4` over
`XNormalTransistorNmos9` makes `outVoltageBiasXXpXX0`; and `XNormalTransistorPmos15`
over `XDiodeTransistorNmos2` makes `outVoltageBiasXXnXX1`. Those three voltages are what
bias the cascodes.

**Tail.** The tail is two devices deep: `XNormalTransistorNmos12` sits on top of
`XNormalTransistorNmos11`, meeting at `FirstStageYinnerStageBias`. Stacking the tail
raises its output resistance, which is one of the things that raises the stage gain.

**First stage.** The NMOS pair is `XNormalTransistorNmos10` (gate `in1`) and
`XNormalTransistorNmos8` (gate `in2`). The load on the `in1` side is the diode
`XDiodeTransistorPmos5`; on the `in2` side it is a PMOS cascode,
`XNormalTransistorPmos16` over `XNormalTransistorPmos14`, meeting at
`FirstStageYinnerTransistorStack2Load1`. The single-ended output is `outFirstStage`.

**Second stage.** `XNormalTransistorPmos13` drives `out` against
`XNormalTransistorNmos7`.

**What the stacking costs.** Every device in a stack needs its own saturation voltage,
so the headroom left for `swing_V` is smaller here than in the plain two-stage designs.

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

Rendered from `reference/dut.spice`: **17 devices** across **14 nets**, with ports `ibias`, `in1`, `in2`, `out`, `sourceNmos`, `sourcePmos`.
Boxes are devices, ellipses are nets, edge labels are terminal roles. Supply nets are
pinned to the top of the drawing and ground to the bottom.

This is the same circuit as the schematic above, drawn a different way: here every net is
a node of its own, so it shows the raw connectivity without any placement decision at all.

![SimpleTwoStageOpAmp_SimpleOpAmp33_7](images/subcircuit-SimpleTwoStageOpAmp_SimpleOpAmp33_7.svg)

`SimpleTwoStageOpAmp_SimpleOpAmp33_7` is instantiated inside this circuit; the block above is its contents.

## Devices

| device | kind | terminals | model / value |
|---|---|---|---|
| `Capacitor2` | cap | outFirstStage, out | `{param_cCapacitor2}` |
| `XDiodeTransistorNmos1` | nfet | D=ibias, G=ibias, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XDiodeTransistorNmos2` | nfet | D=outVoltageBiasXXnXX1, G=outVoltageBiasXXnXX1, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XDiodeTransistorPmos3` | pfet | D=inputVoltageBiasXXpXX1, G=inputVoltageBiasXXpXX1, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XDiodeTransistorPmos4` | pfet | D=outVoltageBiasXXpXX0, G=outVoltageBiasXXpXX0, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XDiodeTransistorPmos5` | pfet | D=FirstStageYinnerSourceLoad1, G=FirstStageYinnerSourceLoad1, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorNmos10` | nfet | D=FirstStageYinnerSourceLoad1, G=in1, S=FirstStageYsourceTransconductance, B=FirstStageYsourceTransconductance | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos11` | nfet | D=FirstStageYinnerStageBias, G=ibias, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos12` | nfet | D=FirstStageYsourceTransconductance, G=outVoltageBiasXXnXX1, S=FirstStageYinnerStageBias, B=FirstStageYinnerStageBias | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos6` | nfet | D=inputVoltageBiasXXpXX1, G=ibias, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos7` | nfet | D=out, G=ibias, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos8` | nfet | D=outFirstStage, G=in2, S=FirstStageYsourceTransconductance, B=FirstStageYsourceTransconductance | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorNmos9` | nfet | D=outVoltageBiasXXpXX0, G=ibias, S=sourceNmos, B=sourceNmos | `sky130_fd_pr__nfet_01v8_lvt` |
| `XNormalTransistorPmos13` | pfet | D=out, G=outFirstStage, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos14` | pfet | D=outFirstStage, G=inputVoltageBiasXXpXX1, S=FirstStageYinnerTransistorStack2Load1, B=FirstStageYinnerTransistorStack2Load1 | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos15` | pfet | D=outVoltageBiasXXnXX1, G=outVoltageBiasXXpXX0, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |
| `XNormalTransistorPmos16` | pfet | D=FirstStageYinnerTransistorStack2Load1, G=FirstStageYinnerSourceLoad1, S=sourcePmos, B=sourcePmos | `sky130_fd_pr__pfet_01v8_lvt` |

## What it has to achieve

| spec | requirement | analysis | where the limit comes from |
|---|---|---|---|
| `gain_dB` | > 38.232 | AC, open loop | verified worst case 44.232 dB, 6 dB margin |
| `ugf_Hz` | > 2.11223e+07 | AC, unity-gain frequency | verified worst case 33795624 Hz, 1.6x margin |
| `pm_deg` | > 54.007 | AC, phase margin | verified worst case 59.707 deg, 5.7 deg margin |
| `swing_V` | > 0.723 | DC sweep, output range | verified worst case 0.953 V, 0.23 V margin |

Verified at **all nine** points: supplies [1.8, 1.89, 1.98] V × temperatures [-40, 27, 125] °C, corner `tt`. The reference passes every spec at every one of them; that is the precondition for injecting any fault.

![reference response](images/response.png)

Reference frequency response at the nominal point, with spec limits drawn.

## Faults built on this circuit

**7 retained** out of 12 candidates generated.

| instance | category | made by | difficulty | faults | fails | of 9 points | target |
|---|---|---|---|---|---|---|---|
| [`cb1-combined`](faults/cb1-combined/) | combined | combined | easy | 2 | 4 | 9 | `XNormalTransistorPmos14:pfet->nfet; XNormalTransistorPmos15:removed` |
| [`fz1-parameter`](faults/fz1-parameter/) | parameter | fuzzed | medium | 1 | 2 | 9 | `param_wNormalTransistorNmos11 x0.1` |
| [`fz2-structural`](faults/fz2-structural/) | structural | fuzzed | hard | 1 | 1 | 9 | `XNormalTransistorPmos14:pfet->nfet` |
| [`fz3-structural`](faults/fz3-structural/) | structural | fuzzed | easy | 1 | 4 | 9 | `XNormalTransistorPmos15:removed` |
| [`fz5-connectivity`](faults/fz5-connectivity/) | connectivity | fuzzed | hard | 1 | 1 | 9 | `XNormalTransistorNmos11:gate<->bulk` |
| [`rb1-param-input-width`](faults/rb1-param-input-width/) | parameter | rule_based | medium | 1 | 2 | 9 | `param_wNormalTransistorNmos10 x0.05` |
| [`rb3-conn-output-gate-drain-swap`](faults/rb3-conn-output-gate-drain-swap/) | connectivity | rule_based | easy | 1 | 4 | 9 | `XNormalTransistorNmos7:drain<->gate` |

Each folder holds the patch, the exact diff, the broken file, and images of what changed
and what it did.
