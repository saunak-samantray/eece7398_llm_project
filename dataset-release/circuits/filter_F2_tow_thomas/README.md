# filter_F2_tow_thomas

**Family** active filter | **PDK** LOADBench continuous SKY130 (reduced_sky130_combined) | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | project-authored |
| embeds | SimpleTwoStageOpAmp_SimpleOpAmp43_9 (LOADBench, CC-BY-4.0) |
| design_basis | textbook filter topology, component values from design equations |

## What it is

An active RC filter: operational amplifiers plus a resistor/capacitor network whose values set the transfer function directly. The corner frequency and the stopband attenuation are properties of those passive values, so a resistor or capacitor that is wrong moves the response immediately — there is no feedback loop hiding it. This circuit instantiates `SimpleTwoStageOpAmp_SimpleOpAmp43_9` as a block, so a fault inside that block is literally the same netlist as the standalone op-amp task; the two are not independent designs.

## How it works

A Tow-Thomas biquad: a resonant second-order section built from three op-amps.

**Shape.** The Tow-Thomas biquad is a loop of three amplifiers: a lossy integrator, a
clean integrator, and an inverter that closes the loop with the right sign.

**The loop.** `XA1` is the lossy integrator. Its inverting input `n1` is the summing
node: `Rin` brings the input in, `C1` is the integrating capacitor around it, and `Rq1`
sits in parallel with `C1` -- that resistor is the loss, and its value is what sets `q`.
`XA1`'s output `o1` feeds `R2` into `XA2`, a plain inverting integrator with `C2` around
it, whose output `o2` is the second state of the system. `XA3` with `R3` and `R4` is a
unity-gain inverter, and its output `o3` returns through `Rf` to `n1`, closing the loop.

**The reference.** All three non-inverting inputs sit on `vcm`. With a single supply the
signal has to swing about some mid-rail voltage, and `vcm` is it.

**Bias.** `Ib_A1`, `Ib_A2` and `Ib_A3` supply the `ibias` current for the three blocks.

**What the specs are watching.** `f0_Hz` is set by the two integrator time constants,
`q` almost entirely by `Rq1`, `peak_gain_dB` by both together, and `lp_dc_gain_dB` by the
input and feedback resistor ratio. The split is unusually clean: each spec has a component
it belongs to, which makes this circuit a good test of whether a repair was reasoned about
or guessed.

**The amplifier inside.** `XA1`, `XA2` and `XA3` are three instances of one op-amp block,
the netlist of `lb_opamp_43_9`. A fault inside it appears in all three at once.

## Schematic

![schematic](images/schematic.svg)

Standard symbols, supply rail at the top, ground at the bottom, signal left to right.
A rounded tag is a named net: two tags carrying the same name are the same wire, which
is how a drawing this size stays free of crossing lines. Device labels give W/L in
micrometres and the multiplier. Only the *placement* of the devices was chosen by hand —
every pin, net and wire is read from `reference/dut.spice` when the image is built, and a
checker reads the finished drawing back and refuses it unless it matches the netlist.

![SimpleTwoStageOpAmp_SimpleOpAmp43_9 schematic](images/schematic-SimpleTwoStageOpAmp_SimpleOpAmp43_9.svg)

`SimpleTwoStageOpAmp_SimpleOpAmp43_9` drawn the same way. `filter_F2_tow_thomas` instantiates it more than once, so an edit
inside this block appears in every instance at the same time.

## Connectivity graph

![topology](images/topology.svg)

Rendered from `reference/dut.spice`: **14 devices** across **13 nets** (flat deck, no subcircuit ports).
Boxes are devices, ellipses are nets, edge labels are terminal roles. Supply nets are
pinned to the top of the drawing and ground to the bottom.

This is the same circuit as the schematic above, drawn a different way: here every net is
a node of its own, so it shows the raw connectivity without any placement decision at all.

![SimpleTwoStageOpAmp_SimpleOpAmp43_9](images/subcircuit-SimpleTwoStageOpAmp_SimpleOpAmp43_9.svg)

`SimpleTwoStageOpAmp_SimpleOpAmp43_9` is instantiated inside this circuit; the block above is its contents.

## Devices

| device | kind | terminals | model / value |
|---|---|---|---|
| `C1` | cap | n1, o1 | `1e-11` |
| `C2` | cap | n2, o2 | `1e-11` |
| `Ib_A1` | src | nib_A1, 0 | `DC {ibias}` |
| `Ib_A2` | src | nib_A2, 0 | `DC {ibias}` |
| `Ib_A3` | src | nib_A3, 0 | `DC {ibias}` |
| `R2` | res | o1, n2 | `318310.0` |
| `R3` | res | o2, n3 | `318310.0` |
| `R4` | res | n3, o3 | `318310.0` |
| `Rf` | res | o3, n1 | `318310.0` |
| `Rin` | res | in, n1 | `795775.0` |
| `Rq1` | res | n1, o1 | `1591550.0` |
| `XA1` | sub | nib_A1, n1, vcm, o1, 0, vdd | `SimpleTwoStageOpAmp_SimpleOpAmp43_9` |
| `XA2` | sub | nib_A2, n2, vcm, o2, 0, vdd | `SimpleTwoStageOpAmp_SimpleOpAmp43_9` |
| `XA3` | sub | nib_A3, n3, vcm, o3, 0, vdd | `SimpleTwoStageOpAmp_SimpleOpAmp43_9` |

## What it has to achieve

| spec | requirement | analysis | where the limit comes from |
|---|---|---|---|
| `peak_gain_dB` | between 5 and 7 | AC | design-equation band; the verified reference sits well inside it |
| `f0_Hz` | between 47500 and 52500 | AC | design-equation band; the verified reference sits well inside it |
| `q` | between 4 and 6 | AC | design-equation band; the verified reference sits well inside it |
| `lp_dc_gain_dB` | between -9 and -7 | AC | design-equation band; the verified reference sits well inside it |

Verified at **all nine** points: supplies [1.62, 1.8, 1.98] V × temperatures [-40, 27, 125] °C, corner `tt`. The reference passes every spec at every one of them; that is the precondition for injecting any fault.

![reference response](images/response.png)

Reference frequency response at the nominal point, with spec limits drawn.

## Faults built on this circuit

**108 retained** out of 178 candidates generated.

| instance | category | made by | difficulty | faults | fails | of 9 points | target |
|---|---|---|---|---|---|---|---|
| [`cb3-combined`](faults/cb3-combined/) | combined | combined | easy | 2 | 4 | 9 | `XDiodeTransistorNmos1:removed; XNormalTransistorPmos16:removed` |
| [`cb3x1-same_type`](faults/cb3x1-same_type/) | combined | combined_3 | easy | 3 | 4 | — | `R4:removed; XNormalTransistorPmos16:removed; C2:removed` |
| [`cb3x2-same_type`](faults/cb3x2-same_type/) | combined | combined_3 | easy | 3 | 4 | — | `XDiodeTransistorNmos1:removed; Rq1:removed; C2:removed` |
| [`cb3x3-same_type`](faults/cb3x3-same_type/) | combined | combined_3 | easy | 3 | 4 | — | `XDiodeTransistorNmos1:removed; R4:removed; C2:removed` |
| [`cb3x4-mixed_type`](faults/cb3x4-mixed_type/) | combined | combined_3 | easy | 3 | 4 | — | `XDiodeTransistorNmos1:removed; C1 value x4.0; R4:removed` |
| [`cb3x5-mixed_type`](faults/cb3x5-mixed_type/) | combined | combined_3 | easy | 3 | 4 | — | `XNormalTransistorNmos7:drain<->gate; Rin value x0.25; C2:removed` |
| [`cb3x6-mixed_type`](faults/cb3x6-mixed_type/) | combined | combined_3 | medium | 3 | 3 | — | `XNormalTransistorNmos7:drain<->gate; Rq1:removed; C2:removed` |
| [`fz1-parameter`](faults/fz1-parameter/) | parameter | fuzzed | easy | 1 | 4 | 9 | `param_wNormalTransistorNmos11 x0.1` |
| [`fz2-structural`](faults/fz2-structural/) | structural | fuzzed | medium | 1 | 2 | 9 | `Rq1:removed` |
| [`fz4-structural`](faults/fz4-structural/) | structural | fuzzed | easy | 1 | 4 | 9 | `XNormalTransistorPmos16:removed` |
| [`fz6-structural`](faults/fz6-structural/) | structural | fuzzed | medium | 1 | 3 | 9 | `C2:removed` |
| [`mr-diode-XNormalTransistorPmos14`](faults/mr-diode-XNormalTransistorPmos14/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorPmos14:gate outFirstStage->own drain out (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos17`](faults/mr-diode-XNormalTransistorPmos17/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorPmos17:gate in1->own drain FirstStageYsourceGCC1 (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos18`](faults/mr-diode-XNormalTransistorPmos18/) | connectivity | mirror | easy | 1 | 4 | — | `XNormalTransistorPmos18:gate in2->own drain FirstStageYsourceGCC2 (diode-connected)` |
| [`mr-release-XDiodeTransistorNmos1-FirstStage-0073`](faults/mr-release-XDiodeTransistorNmos1-FirstStage-0073/) | connectivity | mirror | hard | 1 | 1 | — | `XDiodeTransistorNmos1:diode tie broken, gate->FirstStageYout1` |
| [`mr-release-XDiodeTransistorNmos1-FirstStage-0076`](faults/mr-release-XDiodeTransistorNmos1-FirstStage-0076/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorNmos1:diode tie broken, gate->FirstStageYsourceTransconductance` |
| [`mr-release-XDiodeTransistorNmos2-FirstStage-0078`](faults/mr-release-XDiodeTransistorNmos2-FirstStage-0078/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos2:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`mr-release-XDiodeTransistorNmos2-FirstStage-0079`](faults/mr-release-XDiodeTransistorNmos2-FirstStage-0079/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos2:diode tie broken, gate->FirstStageYsourceGCC2` |
| [`mr-release-XDiodeTransistorNmos3-FirstStage-0081`](faults/mr-release-XDiodeTransistorNmos3-FirstStage-0081/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos3:diode tie broken, gate->FirstStageYout1` |
| [`mr-release-XDiodeTransistorNmos3-FirstStage-0082`](faults/mr-release-XDiodeTransistorNmos3-FirstStage-0082/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos3:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`mr-release-XDiodeTransistorNmos3-FirstStage-0084`](faults/mr-release-XDiodeTransistorNmos3-FirstStage-0084/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos3:diode tie broken, gate->FirstStageYsourceTransconductance` |
| [`mr-release-XDiodeTransistorNmos4-FirstStage-0085`](faults/mr-release-XDiodeTransistorNmos4-FirstStage-0085/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos4:diode tie broken, gate->FirstStageYout1` |
| [`mr-release-XDiodeTransistorNmos4-FirstStage-0086`](faults/mr-release-XDiodeTransistorNmos4-FirstStage-0086/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos4:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`mr-release-XDiodeTransistorNmos4-FirstStage-0087`](faults/mr-release-XDiodeTransistorNmos4-FirstStage-0087/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos4:diode tie broken, gate->FirstStageYsourceGCC2` |
| [`mr-release-XDiodeTransistorNmos4-FirstStage-0088`](faults/mr-release-XDiodeTransistorNmos4-FirstStage-0088/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorNmos4:diode tie broken, gate->FirstStageYsourceTransconductance` |
| [`mr-release-XDiodeTransistorPmos5-FirstStage-0090`](faults/mr-release-XDiodeTransistorPmos5-FirstStage-0090/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorPmos5:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`mr-release-XDiodeTransistorPmos5-FirstStage-0091`](faults/mr-release-XDiodeTransistorPmos5-FirstStage-0091/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorPmos5:diode tie broken, gate->FirstStageYsourceGCC2` |
| [`mr-release-XDiodeTransistorPmos5-FirstStage-0092`](faults/mr-release-XDiodeTransistorPmos5-FirstStage-0092/) | connectivity | mirror | easy | 1 | 4 | — | `XDiodeTransistorPmos5:diode tie broken, gate->FirstStageYsourceTransconductance` |
| [`mr-release-XDiodeTransistorPmos6-FirstStage-0093`](faults/mr-release-XDiodeTransistorPmos6-FirstStage-0093/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorPmos6:diode tie broken, gate->FirstStageYsourceGCC1` |
| [`mr-release-XDiodeTransistorPmos6-FirstStage-0094`](faults/mr-release-XDiodeTransistorPmos6-FirstStage-0094/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorPmos6:diode tie broken, gate->FirstStageYsourceGCC2` |
| [`mr-release-XDiodeTransistorPmos6-VoltageBia`](faults/mr-release-XDiodeTransistorPmos6-VoltageBia/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorPmos6:diode tie broken, gate->VoltageBiasXXnXX1Yinner` |
| [`po-call-XA1-03`](faults/po-call-XA1-03/) | connectivity | port_order | easy | 1 | 4 | — | `XA1:call ports 0<->3 (nib_A1/o1)` |
| [`po-call-XA1-04`](faults/po-call-XA1-04/) | connectivity | port_order | easy | 1 | 4 | — | `XA1:call ports 0<->4 (nib_A1/0)` |
| [`po-call-XA1-05`](faults/po-call-XA1-05/) | connectivity | port_order | easy | 1 | 4 | — | `XA1:call ports 0<->5 (nib_A1/vdd)` |
| [`po-call-XA1-12`](faults/po-call-XA1-12/) | connectivity | port_order | easy | 1 | 4 | — | `XA1:call ports 1<->2 (n1/vcm)` |
| [`po-call-XA1-13`](faults/po-call-XA1-13/) | connectivity | port_order | easy | 1 | 4 | — | `XA1:call ports 1<->3 (n1/o1)` |
| [`po-call-XA1-14`](faults/po-call-XA1-14/) | connectivity | port_order | easy | 1 | 4 | — | `XA1:call ports 1<->4 (n1/0)` |
| [`po-call-XA1-15`](faults/po-call-XA1-15/) | connectivity | port_order | easy | 1 | 4 | — | `XA1:call ports 1<->5 (n1/vdd)` |
| [`po-call-XA1-23`](faults/po-call-XA1-23/) | connectivity | port_order | easy | 1 | 4 | — | `XA1:call ports 2<->3 (vcm/o1)` |
| [`po-call-XA1-24`](faults/po-call-XA1-24/) | connectivity | port_order | easy | 1 | 4 | — | `XA1:call ports 2<->4 (vcm/0)` |
| [`po-call-XA1-25`](faults/po-call-XA1-25/) | connectivity | port_order | easy | 1 | 4 | — | `XA1:call ports 2<->5 (vcm/vdd)` |
| [`po-call-XA1-34`](faults/po-call-XA1-34/) | connectivity | port_order | easy | 1 | 4 | — | `XA1:call ports 3<->4 (o1/0)` |
| [`po-call-XA1-35`](faults/po-call-XA1-35/) | connectivity | port_order | easy | 1 | 4 | — | `XA1:call ports 3<->5 (o1/vdd)` |
| [`po-call-XA1-45`](faults/po-call-XA1-45/) | connectivity | port_order | easy | 1 | 4 | — | `XA1:call ports 4<->5 (0/vdd)` |
| [`po-call-XA2-03`](faults/po-call-XA2-03/) | connectivity | port_order | easy | 1 | 4 | — | `XA2:call ports 0<->3 (nib_A2/o2)` |
| [`po-call-XA2-04`](faults/po-call-XA2-04/) | connectivity | port_order | easy | 1 | 4 | — | `XA2:call ports 0<->4 (nib_A2/0)` |
| [`po-call-XA2-05`](faults/po-call-XA2-05/) | connectivity | port_order | easy | 1 | 4 | — | `XA2:call ports 0<->5 (nib_A2/vdd)` |
| [`po-call-XA2-12`](faults/po-call-XA2-12/) | connectivity | port_order | easy | 1 | 4 | — | `XA2:call ports 1<->2 (n2/vcm)` |
| [`po-call-XA2-13`](faults/po-call-XA2-13/) | connectivity | port_order | medium | 1 | 3 | — | `XA2:call ports 1<->3 (n2/o2)` |
| [`po-call-XA2-14`](faults/po-call-XA2-14/) | connectivity | port_order | easy | 1 | 4 | — | `XA2:call ports 1<->4 (n2/0)` |
| [`po-call-XA2-15`](faults/po-call-XA2-15/) | connectivity | port_order | easy | 1 | 4 | — | `XA2:call ports 1<->5 (n2/vdd)` |
| [`po-call-XA2-23`](faults/po-call-XA2-23/) | connectivity | port_order | easy | 1 | 4 | — | `XA2:call ports 2<->3 (vcm/o2)` |
| [`po-call-XA2-24`](faults/po-call-XA2-24/) | connectivity | port_order | easy | 1 | 4 | — | `XA2:call ports 2<->4 (vcm/0)` |
| [`po-call-XA2-25`](faults/po-call-XA2-25/) | connectivity | port_order | medium | 1 | 3 | — | `XA2:call ports 2<->5 (vcm/vdd)` |
| [`po-call-XA2-34`](faults/po-call-XA2-34/) | connectivity | port_order | easy | 1 | 4 | — | `XA2:call ports 3<->4 (o2/0)` |
| [`po-call-XA2-35`](faults/po-call-XA2-35/) | connectivity | port_order | easy | 1 | 4 | — | `XA2:call ports 3<->5 (o2/vdd)` |
| [`po-call-XA2-45`](faults/po-call-XA2-45/) | connectivity | port_order | easy | 1 | 4 | — | `XA2:call ports 4<->5 (0/vdd)` |
| [`po-call-XA3-03`](faults/po-call-XA3-03/) | connectivity | port_order | easy | 1 | 4 | — | `XA3:call ports 0<->3 (nib_A3/o3)` |
| [`po-call-XA3-04`](faults/po-call-XA3-04/) | connectivity | port_order | easy | 1 | 4 | — | `XA3:call ports 0<->4 (nib_A3/0)` |
| [`po-call-XA3-05`](faults/po-call-XA3-05/) | connectivity | port_order | easy | 1 | 4 | — | `XA3:call ports 0<->5 (nib_A3/vdd)` |
| [`po-call-XA3-12`](faults/po-call-XA3-12/) | connectivity | port_order | easy | 1 | 4 | — | `XA3:call ports 1<->2 (n3/vcm)` |
| [`po-call-XA3-13`](faults/po-call-XA3-13/) | connectivity | port_order | medium | 1 | 3 | — | `XA3:call ports 1<->3 (n3/o3)` |
| [`po-call-XA3-14`](faults/po-call-XA3-14/) | connectivity | port_order | easy | 1 | 4 | — | `XA3:call ports 1<->4 (n3/0)` |
| [`po-call-XA3-15`](faults/po-call-XA3-15/) | connectivity | port_order | easy | 1 | 4 | — | `XA3:call ports 1<->5 (n3/vdd)` |
| [`po-call-XA3-23`](faults/po-call-XA3-23/) | connectivity | port_order | easy | 1 | 4 | — | `XA3:call ports 2<->3 (vcm/o3)` |
| [`po-call-XA3-24`](faults/po-call-XA3-24/) | connectivity | port_order | easy | 1 | 4 | — | `XA3:call ports 2<->4 (vcm/0)` |
| [`po-call-XA3-25`](faults/po-call-XA3-25/) | connectivity | port_order | medium | 1 | 3 | — | `XA3:call ports 2<->5 (vcm/vdd)` |
| [`po-call-XA3-34`](faults/po-call-XA3-34/) | connectivity | port_order | easy | 1 | 4 | — | `XA3:call ports 3<->4 (o3/0)` |
| [`po-call-XA3-35`](faults/po-call-XA3-35/) | connectivity | port_order | easy | 1 | 4 | — | `XA3:call ports 3<->5 (o3/vdd)` |
| [`po-call-XA3-45`](faults/po-call-XA3-45/) | connectivity | port_order | easy | 1 | 4 | — | `XA3:call ports 4<->5 (0/vdd)` |
| [`po-hdr-simpletwostage-03`](faults/po-hdr-simpletwostage-03/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 0<->3 (ibias/out)` |
| [`po-hdr-simpletwostage-04`](faults/po-hdr-simpletwostage-04/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 0<->4 (ibias/sourceNmos)` |
| [`po-hdr-simpletwostage-05`](faults/po-hdr-simpletwostage-05/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 0<->5 (ibias/sourcePmos)` |
| [`po-hdr-simpletwostage-12`](faults/po-hdr-simpletwostage-12/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 1<->2 (in1/in2)` |
| [`po-hdr-simpletwostage-13`](faults/po-hdr-simpletwostage-13/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 1<->3 (in1/out)` |
| [`po-hdr-simpletwostage-14`](faults/po-hdr-simpletwostage-14/) | connectivity | port_order | medium | 1 | 3 | — | `simpletwostageopamp_simpleopamp43_9:header ports 1<->4 (in1/sourceNmos)` |
| [`po-hdr-simpletwostage-15`](faults/po-hdr-simpletwostage-15/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 1<->5 (in1/sourcePmos)` |
| [`po-hdr-simpletwostage-23`](faults/po-hdr-simpletwostage-23/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 2<->3 (in2/out)` |
| [`po-hdr-simpletwostage-24`](faults/po-hdr-simpletwostage-24/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 2<->4 (in2/sourceNmos)` |
| [`po-hdr-simpletwostage-25`](faults/po-hdr-simpletwostage-25/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 2<->5 (in2/sourcePmos)` |
| [`po-hdr-simpletwostage-34`](faults/po-hdr-simpletwostage-34/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 3<->4 (out/sourceNmos)` |
| [`po-hdr-simpletwostage-35`](faults/po-hdr-simpletwostage-35/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 3<->5 (out/sourcePmos)` |
| [`po-hdr-simpletwostage-45`](faults/po-hdr-simpletwostage-45/) | connectivity | port_order | easy | 1 | 4 | — | `simpletwostageopamp_simpleopamp43_9:header ports 4<->5 (sourceNmos/sourcePmos)` |
| [`rb3-conn-output-gate-drain-swap`](faults/rb3-conn-output-gate-drain-swap/) | connectivity | rule_based | easy | 1 | 4 | 9 | `XNormalTransistorNmos7:drain<->gate` |
| [`rb4-struct-remove-diode-load`](faults/rb4-struct-remove-diode-load/) | structural | rule_based | easy | 1 | 4 | 9 | `XDiodeTransistorNmos1:removed` |
| [`rb5-param-passive-cap`](faults/rb5-param-passive-cap/) | parameter | rule_based | medium | 1 | 2 | 9 | `C1 value x4.0` |
| [`rb6-param-passive-res`](faults/rb6-param-passive-res/) | parameter | rule_based | medium | 1 | 2 | 9 | `Rin value x0.25` |
| [`rb7-struct-remove-passive`](faults/rb7-struct-remove-passive/) | structural | rule_based | easy | 1 | 4 | 9 | `R4:removed` |
| [`sb1-subtle-1`](faults/sb1-subtle-1/) | parameter | subtle_single | hard | 1 | 1 | — | `param_wNormalTransistorPmos13 x0.6666666666666666` |
| [`sb2-subtle-1`](faults/sb2-subtle-1/) | parameter | subtle_single | medium | 1 | 2 | — | `Rq1 value x1.5` |
| [`sb3-subtle-1`](faults/sb3-subtle-1/) | parameter | subtle_single | medium | 1 | 2 | — | `Rin value x0.6666666666666666` |
| [`sb4-subtle-2`](faults/sb4-subtle-2/) | combined | subtle_chain | easy | 2 | 4 | — | `param_wDiodeTransistorNmos4 x1.5; param_wNormalTransistorPmos19 x1.5` |
| [`sb5-subtle-2`](faults/sb5-subtle-2/) | combined | subtle_chain | hard | 2 | 1 | — | `param_wNormalTransistorPmos19 x1.5; param_lDiodeTransistorPmos5 x0.6666666666666666` |
| [`sb6-subtle-2`](faults/sb6-subtle-2/) | combined | subtle_chain | hard | 2 | 1 | — | `param_lDiodeTransistorPmos5 x0.6666666666666666; param_wDiodeTransistorNmos4 x1.5` |
| [`sb7-subtle-2`](faults/sb7-subtle-2/) | combined | subtle_chain | hard | 2 | 1 | — | `param_wDiodeTransistorNmos4 x1.5; param_lNormalTransistorPmos15 x1.5` |
| [`sb8-subtle-3`](faults/sb8-subtle-3/) | combined | subtle_chain | hard | 3 | 1 | — | `param_wNormalTransistorPmos19 x1.5; param_lNormalTransistorPmos15 x1.5; param_wNormalTransistorPmos15 x0.6666666666666666` |
| [`wr-rail-bulk-XNormalTransistorPmos17-sourceNmos`](faults/wr-rail-bulk-XNormalTransistorPmos17-sourceNmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorPmos17:bulk->sourceNmos` |
| [`wr-rail-src-XDiodeTransistorNmos4-sourcePmos`](faults/wr-rail-src-XDiodeTransistorNmos4-sourcePmos/) | connectivity | rail | easy | 1 | 4 | — | `XDiodeTransistorNmos4:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorNmos12-sourcePmos`](faults/wr-rail-src-XNormalTransistorNmos12-sourcePmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorNmos12:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorPmos17-sourceNmos`](faults/wr-rail-src-XNormalTransistorPmos17-sourceNmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorPmos17:source->sourceNmos` |
| [`wr-rail-src-XNormalTransistorPmos18-sourceNmos`](faults/wr-rail-src-XNormalTransistorPmos18-sourceNmos/) | connectivity | rail | easy | 1 | 4 | — | `XNormalTransistorPmos18:source->sourceNmos` |
| [`wr-short-XNormalTransistorNmos11-FirstStageYs`](faults/wr-short-XNormalTransistorNmos11-FirstStageYs/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos11:drain->FirstStageYsourceGCC1` |
| [`wr-short-XNormalTransistorNmos8-FirstStageYs`](faults/wr-short-XNormalTransistorNmos8-FirstStageYs/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos8:drain->FirstStageYsourceGCC1` |
| [`wr-short-XNormalTransistorNmos9-FirstStageYs`](faults/wr-short-XNormalTransistorNmos9-FirstStageYs/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorNmos9:drain->FirstStageYsourceGCC1` |
| [`wr-short-XNormalTransistorPmos15-FirstStageYo`](faults/wr-short-XNormalTransistorPmos15-FirstStageYo/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorPmos15:drain->FirstStageYout1` |
| [`wr-short-XNormalTransistorPmos15-FirstStageYs`](faults/wr-short-XNormalTransistorPmos15-FirstStageYs/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorPmos15:drain->FirstStageYsourceGCC1` |
| [`wr-short-XNormalTransistorPmos17-FirstStageYs`](faults/wr-short-XNormalTransistorPmos17-FirstStageYs/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorPmos17:drain->FirstStageYsourceGCC2` |
| [`wr-short-XNormalTransistorPmos18-FirstStageYs`](faults/wr-short-XNormalTransistorPmos18-FirstStageYs/) | connectivity | short | easy | 1 | 4 | — | `XNormalTransistorPmos18:drain->FirstStageYsourceGCC1` |

Each folder holds the patch, the exact diff, the broken file, and images of what changed
and what it did.
