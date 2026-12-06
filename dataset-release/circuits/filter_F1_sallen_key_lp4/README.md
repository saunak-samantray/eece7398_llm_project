# filter_F1_sallen_key_lp4

**Family** active filter | **PDK** LOADBench continuous SKY130 (reduced_sky130_combined) | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | project-authored |
| embeds | SimpleTwoStageOpAmp_SimpleOpAmp1_1 (LOADBench, CC-BY-4.0) |
| design_basis | textbook filter topology, component values from design equations |

## What it is

An active RC filter: operational amplifiers plus a resistor/capacitor network whose values set the transfer function directly. The corner frequency and the stopband attenuation are properties of those passive values, so a resistor or capacitor that is wrong moves the response immediately — there is no feedback loop hiding it. This circuit instantiates `SimpleTwoStageOpAmp_SimpleOpAmp1_1` as a block, so a fault inside that block is literally the same netlist as the standalone op-amp task; the two are not independent designs.

## How it works

A fourth-order Sallen-Key low-pass filter with a 1 MHz corner, built from two identical sections.

**Shape.** Two second-order Sallen-Key sections in series make a fourth-order filter.
Each section is two resistors in the signal path, one capacitor to ground, one capacitor
wrapped around the amplifier, and an op-amp wired as a unity-gain buffer.

**Section one.** The signal enters at `in` through `R1a` to `s1a`, then through `R1b` to
`s1b`. `C1g` holds `s1b` to ground. `s1b` drives the amplifier's non-inverting input, and
`XA1`'s output `o1` is tied straight back to its own inverting input -- a buffer with a
gain of exactly one. `C1f` is the part that makes it second-order: it feeds the output
back to `s1a`, the junction between the two resistors. At low frequency that feedback does
nothing; near the corner it lifts the response and sets the section's Q.

**Section two.** `R2a`, `R2b`, `C2g`, `C2f` and `XA2` repeat the arrangement, starting
from `o1` and ending at `o2`. The two sections carry different capacitor values -- that is
what gives the pair of sections two different Qs and so a flat fourth-order response
rather than a lumpy one.

**Bias.** `Ib_A1` and `Ib_A2` supply the `ibias` current each op-amp block needs.

**What the specs are watching.** `gain_10k_dB` checks the passband is flat and unity at
10 kHz; `f3dB_Hz` checks the corner is where the design equations put it; `att_5M_dB`
checks the stopband falls at the fourth-order rate. Because the response is set directly
by resistor and capacitor values, a single wrong passive moves a spec immediately -- there
is no feedback loop to hide it.

**The amplifier inside.** `XA1` and `XA2` are two instances of the same op-amp block,
which is the netlist of `lb_opamp_1_1`. A fault injected inside that block is present in
both instances at once.

## Schematic

![schematic](images/schematic.svg)

Standard symbols, supply rail at the top, ground at the bottom, signal left to right.
A rounded tag is a named net: two tags carrying the same name are the same wire, which
is how a drawing this size stays free of crossing lines. Device labels give W/L in
micrometres and the multiplier. Only the *placement* of the devices was chosen by hand —
every pin, net and wire is read from `reference/dut.spice` when the image is built, and a
checker reads the finished drawing back and refuses it unless it matches the netlist.

![SimpleTwoStageOpAmp_SimpleOpAmp1_1 schematic](images/schematic-SimpleTwoStageOpAmp_SimpleOpAmp1_1.svg)

`SimpleTwoStageOpAmp_SimpleOpAmp1_1` drawn the same way. `filter_F1_sallen_key_lp4` instantiates it more than once, so an edit
inside this block appears in every instance at the same time.

## Connectivity graph

![topology](images/topology.svg)

Rendered from `reference/dut.spice`: **12 devices** across **11 nets** (flat deck, no subcircuit ports).
Boxes are devices, ellipses are nets, edge labels are terminal roles. Supply nets are
pinned to the top of the drawing and ground to the bottom.

This is the same circuit as the schematic above, drawn a different way: here every net is
a node of its own, so it shows the raw connectivity without any placement decision at all.

![SimpleTwoStageOpAmp_SimpleOpAmp1_1](images/subcircuit-SimpleTwoStageOpAmp_SimpleOpAmp1_1.svg)

`SimpleTwoStageOpAmp_SimpleOpAmp1_1` is instantiated inside this circuit; the block above is its contents.

## Devices

| device | kind | terminals | model / value |
|---|---|---|---|
| `C1f` | cap | s1a, o1 | `1.722693e-11` |
| `C1g` | cap | s1b, 0 | `1.470389e-11` |
| `C2f` | cap | s2a, o2 | `4.159037e-11` |
| `C2g` | cap | s2b, 0 | `6.090423e-12` |
| `Ib_A1` | src | nib_A1, 0 | `DC {ibias}` |
| `Ib_A2` | src | nib_A2, 0 | `DC {ibias}` |
| `R1a` | res | in, s1a | `10000.0` |
| `R1b` | res | s1a, s1b | `10000.0` |
| `R2a` | res | o1, s2a | `10000.0` |
| `R2b` | res | s2a, s2b | `10000.0` |
| `XA1` | sub | nib_A1, o1, s1b, o1, 0, vdd | `SimpleTwoStageOpAmp_SimpleOpAmp1_1` |
| `XA2` | sub | nib_A2, o2, s2b, o2, 0, vdd | `SimpleTwoStageOpAmp_SimpleOpAmp1_1` |

## What it has to achieve

| spec | requirement | analysis | where the limit comes from |
|---|---|---|---|
| `gain_10k_dB` | between -0.3 and 0.3 | AC | design-equation band; the verified reference sits well inside it |
| `f3dB_Hz` | between 950000 and 1.05e+06 | AC | design-equation band; the verified reference sits well inside it |
| `att_5M_dB` | < -45 | AC | design-equation limit |

Verified at **all nine** points: supplies [1.62, 1.8, 1.98] V × temperatures [-40, 27, 125] °C, corner `tt`. The reference passes every spec at every one of them; that is the precondition for injecting any fault.

![reference response](images/response.png)

Reference frequency response at the nominal point, with spec limits drawn.

## Faults built on this circuit

**71 retained** out of 133 candidates generated.

| instance | category | made by | difficulty | faults | fails | of 9 points | target |
|---|---|---|---|---|---|---|---|
| [`cb2-combined`](faults/cb2-combined/) | combined | combined | medium | 2 | 3 | 9 | `XDiodeTransistorNmos1:removed; XNormalTransistorPmos8:removed` |
| [`cb3x1-same_type`](faults/cb3x1-same_type/) | combined | combined_3 | medium | 3 | 3 | — | `XDiodeTransistorNmos1:removed; C2g:removed; XNormalTransistorPmos8:removed` |
| [`cb3x2-mixed_type`](faults/cb3x2-mixed_type/) | combined | combined_3 | medium | 3 | 3 | — | `XNormalTransistorNmos3:drain<->gate; C1f value x4.0; R1a value x0.25` |
| [`cb3x3-mixed_type`](faults/cb3x3-mixed_type/) | combined | combined_3 | medium | 3 | 3 | — | `XNormalTransistorNmos3:drain<->gate; XDiodeTransistorNmos1:removed; XNormalTransistorPmos8:removed` |
| [`cb3x4-mixed_type`](faults/cb3x4-mixed_type/) | combined | combined_3 | medium | 3 | 2 | — | `C1f value x4.0; R1a value x0.25; C2g:removed` |
| [`fz4-structural`](faults/fz4-structural/) | structural | fuzzed | medium | 1 | 3 | 9 | `XNormalTransistorPmos8:removed` |
| [`mr-diode-XNormalTransistorNmos3`](faults/mr-diode-XNormalTransistorNmos3/) | connectivity | mirror | medium | 1 | 3 | — | `XNormalTransistorNmos3:gate outFirstStage->own drain out (diode-connected)` |
| [`mr-diode-XNormalTransistorNmos4`](faults/mr-diode-XNormalTransistorNmos4/) | connectivity | mirror | medium | 1 | 3 | — | `XNormalTransistorNmos4:gate FirstStageYout1->own drain outFirstStage (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos6`](faults/mr-diode-XNormalTransistorPmos6/) | connectivity | mirror | medium | 1 | 3 | — | `XNormalTransistorPmos6:gate in2->own drain outFirstStage (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos7`](faults/mr-diode-XNormalTransistorPmos7/) | connectivity | mirror | medium | 1 | 3 | — | `XNormalTransistorPmos7:gate in1->own drain FirstStageYout1 (diode-connected)` |
| [`mr-diode-XNormalTransistorPmos8`](faults/mr-diode-XNormalTransistorPmos8/) | connectivity | mirror | hard | 1 | 1 | — | `XNormalTransistorPmos8:gate ibias->own drain FirstStageYsourceTransconductance (diode-connected)` |
| [`mr-release-XDiodeTransistorNmos1-FirstStage`](faults/mr-release-XDiodeTransistorNmos1-FirstStage/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorNmos1:diode tie broken, gate->FirstStageYsourceTransconductance` |
| [`mr-release-XDiodeTransistorNmos1-ibias`](faults/mr-release-XDiodeTransistorNmos1-ibias/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorNmos1:diode tie broken, gate->ibias` |
| [`mr-release-XDiodeTransistorNmos1-in1`](faults/mr-release-XDiodeTransistorNmos1-in1/) | connectivity | mirror | medium | 1 | 2 | — | `XDiodeTransistorNmos1:diode tie broken, gate->in1` |
| [`mr-release-XDiodeTransistorNmos1-in2`](faults/mr-release-XDiodeTransistorNmos1-in2/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorNmos1:diode tie broken, gate->in2` |
| [`mr-release-XDiodeTransistorPmos2-FirstStage-0053`](faults/mr-release-XDiodeTransistorPmos2-FirstStage-0053/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorPmos2:diode tie broken, gate->FirstStageYout1` |
| [`mr-release-XDiodeTransistorPmos2-FirstStage-0054`](faults/mr-release-XDiodeTransistorPmos2-FirstStage-0054/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorPmos2:diode tie broken, gate->FirstStageYsourceTransconductance` |
| [`mr-release-XDiodeTransistorPmos2-in1`](faults/mr-release-XDiodeTransistorPmos2-in1/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorPmos2:diode tie broken, gate->in1` |
| [`mr-release-XDiodeTransistorPmos2-in2`](faults/mr-release-XDiodeTransistorPmos2-in2/) | connectivity | mirror | medium | 1 | 3 | — | `XDiodeTransistorPmos2:diode tie broken, gate->in2` |
| [`po-call-XA1-03`](faults/po-call-XA1-03/) | connectivity | port_order | medium | 1 | 3 | — | `XA1:call ports 0<->3 (nib_A1/o1)` |
| [`po-call-XA1-04`](faults/po-call-XA1-04/) | connectivity | port_order | medium | 1 | 3 | — | `XA1:call ports 0<->4 (nib_A1/0)` |
| [`po-call-XA1-05`](faults/po-call-XA1-05/) | connectivity | port_order | medium | 1 | 3 | — | `XA1:call ports 0<->5 (nib_A1/vdd)` |
| [`po-call-XA1-12`](faults/po-call-XA1-12/) | connectivity | port_order | medium | 1 | 3 | — | `XA1:call ports 1<->2 (o1/s1b)` |
| [`po-call-XA1-14`](faults/po-call-XA1-14/) | connectivity | port_order | medium | 1 | 3 | — | `XA1:call ports 1<->4 (o1/0)` |
| [`po-call-XA1-15`](faults/po-call-XA1-15/) | connectivity | port_order | medium | 1 | 3 | — | `XA1:call ports 1<->5 (o1/vdd)` |
| [`po-call-XA1-24`](faults/po-call-XA1-24/) | connectivity | port_order | medium | 1 | 3 | — | `XA1:call ports 2<->4 (s1b/0)` |
| [`po-call-XA1-25`](faults/po-call-XA1-25/) | connectivity | port_order | medium | 1 | 2 | — | `XA1:call ports 2<->5 (s1b/vdd)` |
| [`po-call-XA1-34`](faults/po-call-XA1-34/) | connectivity | port_order | medium | 1 | 3 | — | `XA1:call ports 3<->4 (o1/0)` |
| [`po-call-XA1-35`](faults/po-call-XA1-35/) | connectivity | port_order | medium | 1 | 3 | — | `XA1:call ports 3<->5 (o1/vdd)` |
| [`po-call-XA1-45`](faults/po-call-XA1-45/) | connectivity | port_order | medium | 1 | 3 | — | `XA1:call ports 4<->5 (0/vdd)` |
| [`po-call-XA2-03`](faults/po-call-XA2-03/) | connectivity | port_order | medium | 1 | 3 | — | `XA2:call ports 0<->3 (nib_A2/o2)` |
| [`po-call-XA2-04`](faults/po-call-XA2-04/) | connectivity | port_order | medium | 1 | 3 | — | `XA2:call ports 0<->4 (nib_A2/0)` |
| [`po-call-XA2-05`](faults/po-call-XA2-05/) | connectivity | port_order | medium | 1 | 3 | — | `XA2:call ports 0<->5 (nib_A2/vdd)` |
| [`po-call-XA2-12`](faults/po-call-XA2-12/) | connectivity | port_order | medium | 1 | 3 | — | `XA2:call ports 1<->2 (o2/s2b)` |
| [`po-call-XA2-14`](faults/po-call-XA2-14/) | connectivity | port_order | medium | 1 | 3 | — | `XA2:call ports 1<->4 (o2/0)` |
| [`po-call-XA2-15`](faults/po-call-XA2-15/) | connectivity | port_order | medium | 1 | 3 | — | `XA2:call ports 1<->5 (o2/vdd)` |
| [`po-call-XA2-24`](faults/po-call-XA2-24/) | connectivity | port_order | medium | 1 | 3 | — | `XA2:call ports 2<->4 (s2b/0)` |
| [`po-call-XA2-25`](faults/po-call-XA2-25/) | connectivity | port_order | medium | 1 | 2 | — | `XA2:call ports 2<->5 (s2b/vdd)` |
| [`po-call-XA2-34`](faults/po-call-XA2-34/) | connectivity | port_order | medium | 1 | 3 | — | `XA2:call ports 3<->4 (o2/0)` |
| [`po-call-XA2-35`](faults/po-call-XA2-35/) | connectivity | port_order | medium | 1 | 3 | — | `XA2:call ports 3<->5 (o2/vdd)` |
| [`po-call-XA2-45`](faults/po-call-XA2-45/) | connectivity | port_order | medium | 1 | 3 | — | `XA2:call ports 4<->5 (0/vdd)` |
| [`po-hdr-simpletwostage-03`](faults/po-hdr-simpletwostage-03/) | connectivity | port_order | medium | 1 | 3 | — | `simpletwostageopamp_simpleopamp1_1:header ports 0<->3 (ibias/out)` |
| [`po-hdr-simpletwostage-04`](faults/po-hdr-simpletwostage-04/) | connectivity | port_order | medium | 1 | 3 | — | `simpletwostageopamp_simpleopamp1_1:header ports 0<->4 (ibias/sourceNmos)` |
| [`po-hdr-simpletwostage-05`](faults/po-hdr-simpletwostage-05/) | connectivity | port_order | medium | 1 | 3 | — | `simpletwostageopamp_simpleopamp1_1:header ports 0<->5 (ibias/sourcePmos)` |
| [`po-hdr-simpletwostage-12`](faults/po-hdr-simpletwostage-12/) | connectivity | port_order | medium | 1 | 3 | — | `simpletwostageopamp_simpleopamp1_1:header ports 1<->2 (in1/in2)` |
| [`po-hdr-simpletwostage-14`](faults/po-hdr-simpletwostage-14/) | connectivity | port_order | medium | 1 | 3 | — | `simpletwostageopamp_simpleopamp1_1:header ports 1<->4 (in1/sourceNmos)` |
| [`po-hdr-simpletwostage-15`](faults/po-hdr-simpletwostage-15/) | connectivity | port_order | medium | 1 | 3 | — | `simpletwostageopamp_simpleopamp1_1:header ports 1<->5 (in1/sourcePmos)` |
| [`po-hdr-simpletwostage-24`](faults/po-hdr-simpletwostage-24/) | connectivity | port_order | medium | 1 | 3 | — | `simpletwostageopamp_simpleopamp1_1:header ports 2<->4 (in2/sourceNmos)` |
| [`po-hdr-simpletwostage-25`](faults/po-hdr-simpletwostage-25/) | connectivity | port_order | medium | 1 | 2 | — | `simpletwostageopamp_simpleopamp1_1:header ports 2<->5 (in2/sourcePmos)` |
| [`po-hdr-simpletwostage-34`](faults/po-hdr-simpletwostage-34/) | connectivity | port_order | medium | 1 | 3 | — | `simpletwostageopamp_simpleopamp1_1:header ports 3<->4 (out/sourceNmos)` |
| [`po-hdr-simpletwostage-35`](faults/po-hdr-simpletwostage-35/) | connectivity | port_order | medium | 1 | 3 | — | `simpletwostageopamp_simpleopamp1_1:header ports 3<->5 (out/sourcePmos)` |
| [`po-hdr-simpletwostage-45`](faults/po-hdr-simpletwostage-45/) | connectivity | port_order | medium | 1 | 2 | — | `simpletwostageopamp_simpleopamp1_1:header ports 4<->5 (sourceNmos/sourcePmos)` |
| [`rb3-conn-output-gate-drain-swap`](faults/rb3-conn-output-gate-drain-swap/) | connectivity | rule_based | medium | 1 | 3 | 9 | `XNormalTransistorNmos3:drain<->gate` |
| [`rb4-struct-remove-diode-load`](faults/rb4-struct-remove-diode-load/) | structural | rule_based | medium | 1 | 3 | 9 | `XDiodeTransistorNmos1:removed` |
| [`rb5-param-passive-cap`](faults/rb5-param-passive-cap/) | parameter | rule_based | hard | 1 | 1 | 9 | `C1f value x4.0` |
| [`rb6-param-passive-res`](faults/rb6-param-passive-res/) | parameter | rule_based | hard | 1 | 1 | 9 | `R1a value x0.25` |
| [`rb7-struct-remove-passive`](faults/rb7-struct-remove-passive/) | structural | rule_based | medium | 1 | 2 | 9 | `C2g:removed` |
| [`sb1-subtle-1`](faults/sb1-subtle-1/) | parameter | subtle_single | hard | 1 | 1 | — | `C2f value x0.6666666666666666` |
| [`sb2-subtle-1`](faults/sb2-subtle-1/) | parameter | subtle_single | hard | 1 | 1 | — | `C2g value x0.6666666666666666` |
| [`sb3-subtle-1`](faults/sb3-subtle-1/) | parameter | subtle_single | hard | 1 | 1 | — | `C1g value x0.6666666666666666` |
| [`wr-rail-src-XDiodeTransistorNmos1-sourcePmos`](faults/wr-rail-src-XDiodeTransistorNmos1-sourcePmos/) | connectivity | rail | medium | 1 | 3 | — | `XDiodeTransistorNmos1:source->sourcePmos` |
| [`wr-rail-src-XDiodeTransistorPmos2-sourceNmos`](faults/wr-rail-src-XDiodeTransistorPmos2-sourceNmos/) | connectivity | rail | medium | 1 | 2 | — | `XDiodeTransistorPmos2:source->sourceNmos` |
| [`wr-rail-src-XNormalTransistorNmos3-sourcePmos`](faults/wr-rail-src-XNormalTransistorNmos3-sourcePmos/) | connectivity | rail | medium | 1 | 3 | — | `XNormalTransistorNmos3:source->sourcePmos` |
| [`wr-rail-src-XNormalTransistorPmos8-sourceNmos`](faults/wr-rail-src-XNormalTransistorPmos8-sourceNmos/) | connectivity | rail | medium | 1 | 3 | — | `XNormalTransistorPmos8:source->sourceNmos` |
| [`wr-short-XDiodeTransistorNmos1-ibias`](faults/wr-short-XDiodeTransistorNmos1-ibias/) | connectivity | short | medium | 1 | 3 | — | `XDiodeTransistorNmos1:drain->ibias` |
| [`wr-short-XNormalTransistorNmos4-FirstStageYo`](faults/wr-short-XNormalTransistorNmos4-FirstStageYo/) | connectivity | short | medium | 1 | 3 | — | `XNormalTransistorNmos4:drain->FirstStageYout1` |
| [`wr-short-XNormalTransistorNmos4-FirstStageYs`](faults/wr-short-XNormalTransistorNmos4-FirstStageYs/) | connectivity | short | medium | 1 | 3 | — | `XNormalTransistorNmos4:drain->FirstStageYsourceTransconductance` |
| [`wr-short-XNormalTransistorPmos5-FirstStageYo`](faults/wr-short-XNormalTransistorPmos5-FirstStageYo/) | connectivity | short | medium | 1 | 3 | — | `XNormalTransistorPmos5:drain->FirstStageYout1` |
| [`wr-short-XNormalTransistorPmos6-FirstStageYs`](faults/wr-short-XNormalTransistorPmos6-FirstStageYs/) | connectivity | short | medium | 1 | 3 | — | `XNormalTransistorPmos6:drain->FirstStageYsourceTransconductance` |
| [`wr-short-XNormalTransistorPmos8-FirstStageYo`](faults/wr-short-XNormalTransistorPmos8-FirstStageYo/) | connectivity | short | medium | 1 | 3 | — | `XNormalTransistorPmos8:drain->FirstStageYout1` |
| [`wr-short-XNormalTransistorPmos8-ibias`](faults/wr-short-XNormalTransistorPmos8-ibias/) | connectivity | short | medium | 1 | 3 | — | `XNormalTransistorPmos8:drain->ibias` |

Each folder holds the patch, the exact diff, the broken file, and images of what changed
and what it did.
