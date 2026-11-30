# filter_F2_tow_thomas

**Family** active filter | **split** held_out | **PDK** LOADBench continuous SKY130 (reduced_sky130_combined) | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | project-authored |
| embeds | SimpleTwoStageOpAmp_SimpleOpAmp43_9 (LOADBench, CC-BY-4.0) |
| design_basis | textbook filter topology, component values from design equations |

## What it is

An active RC filter: operational amplifiers plus a resistor/capacitor network whose values set the transfer function directly. The corner frequency and the stopband attenuation are properties of those passive values, so a resistor or capacitor that is wrong moves the response immediately — there is no feedback loop hiding it. This circuit instantiates `SimpleTwoStageOpAmp_SimpleOpAmp43_9` as a block; a fault inside that block is literally the same netlist as the standalone op-amp task, which is why the two are pinned to the same side of the development/held-out split.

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

**10 retained** out of 16 candidates generated.

| instance | category | made by | difficulty | faults | fails | of 9 points | target |
|---|---|---|---|---|---|---|---|
| [`cb3-combined`](faults/cb3-combined/) | combined | combined | easy | 2 | 4 | 9 | `XDiodeTransistorNmos1:removed; XNormalTransistorPmos16:removed` |
| [`fz1-parameter`](faults/fz1-parameter/) | parameter | fuzzed | easy | 1 | 4 | 9 | `param_wNormalTransistorNmos11 x0.1` |
| [`fz2-structural`](faults/fz2-structural/) | structural | fuzzed | medium | 1 | 2 | 9 | `Rq1:removed` |
| [`fz4-structural`](faults/fz4-structural/) | structural | fuzzed | easy | 1 | 4 | 9 | `XNormalTransistorPmos16:removed` |
| [`fz6-structural`](faults/fz6-structural/) | structural | fuzzed | medium | 1 | 3 | 9 | `C2:removed` |
| [`rb3-conn-output-gate-drain-swap`](faults/rb3-conn-output-gate-drain-swap/) | connectivity | rule_based | easy | 1 | 4 | 9 | `XNormalTransistorNmos7:drain<->gate` |
| [`rb4-struct-remove-diode-load`](faults/rb4-struct-remove-diode-load/) | structural | rule_based | easy | 1 | 4 | 9 | `XDiodeTransistorNmos1:removed` |
| [`rb5-param-passive-cap`](faults/rb5-param-passive-cap/) | parameter | rule_based | medium | 1 | 2 | 9 | `C1 value x4.0` |
| [`rb6-param-passive-res`](faults/rb6-param-passive-res/) | parameter | rule_based | medium | 1 | 2 | 9 | `Rin value x0.25` |
| [`rb7-struct-remove-passive`](faults/rb7-struct-remove-passive/) | structural | rule_based | easy | 1 | 4 | 9 | `R4:removed` |

Each folder holds the patch, the exact diff, the broken file, and images of what changed
and what it did.
