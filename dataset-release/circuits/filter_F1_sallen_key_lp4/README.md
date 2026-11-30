# filter_F1_sallen_key_lp4

**Family** active filter | **split** development | **PDK** LOADBench continuous SKY130 (reduced_sky130_combined) | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | project-authored |
| embeds | SimpleTwoStageOpAmp_SimpleOpAmp1_1 (LOADBench, CC-BY-4.0) |
| design_basis | textbook filter topology, component values from design equations |

## What it is

An active RC filter: operational amplifiers plus a resistor/capacitor network whose values set the transfer function directly. The corner frequency and the stopband attenuation are properties of those passive values, so a resistor or capacitor that is wrong moves the response immediately — there is no feedback loop hiding it. This circuit instantiates `SimpleTwoStageOpAmp_SimpleOpAmp1_1` as a block; a fault inside that block is literally the same netlist as the standalone op-amp task, which is why the two are pinned to the same side of the development/held-out split.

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

**7 retained** out of 17 candidates generated.

| instance | category | made by | difficulty | faults | fails | of 9 points | target |
|---|---|---|---|---|---|---|---|
| [`cb2-combined`](faults/cb2-combined/) | combined | combined | medium | 2 | 3 | 9 | `XDiodeTransistorNmos1:removed; XNormalTransistorPmos8:removed` |
| [`fz4-structural`](faults/fz4-structural/) | structural | fuzzed | medium | 1 | 3 | 9 | `XNormalTransistorPmos8:removed` |
| [`rb3-conn-output-gate-drain-swap`](faults/rb3-conn-output-gate-drain-swap/) | connectivity | rule_based | medium | 1 | 3 | 9 | `XNormalTransistorNmos3:drain<->gate` |
| [`rb4-struct-remove-diode-load`](faults/rb4-struct-remove-diode-load/) | structural | rule_based | medium | 1 | 3 | 9 | `XDiodeTransistorNmos1:removed` |
| [`rb5-param-passive-cap`](faults/rb5-param-passive-cap/) | parameter | rule_based | hard | 1 | 1 | 9 | `C1f value x4.0` |
| [`rb6-param-passive-res`](faults/rb6-param-passive-res/) | parameter | rule_based | hard | 1 | 1 | 9 | `R1a value x0.25` |
| [`rb7-struct-remove-passive`](faults/rb7-struct-remove-passive/) | structural | rule_based | medium | 1 | 2 | 9 | `C2g:removed` |

Each folder holds the patch, the exact diff, the broken file, and images of what changed
and what it did.
