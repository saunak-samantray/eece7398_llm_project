# ref_R1_bandgap

**Family** voltage reference | **split** held_out | **PDK** pinned SKY130 open_pdks 54435919 | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | project-authored |
| design_basis | bandgap voltage reference, corrected from the Sizing Suite sky130_bgr topology |

## What it is

A bandgap voltage reference: a PTAT current summed against a base-emitter voltage to cancel temperature drift and hold an output voltage steady. It is the most tightly balanced circuit in the set, which is why stacking two faults on it usually stops it converging rather than merely shifting it off spec.

## How it works

A bandgap voltage reference: about 1.16 V, held steady from -40 to 125 degrees C.

**The idea.** Two things in silicon drift with temperature in opposite directions. The
base-emitter voltage of a bipolar transistor falls as it gets hotter. The *difference*
between two base-emitter voltages, when the two devices run the same current at different
emitter areas, rises in exact proportion to absolute temperature. Add the right amount of
the second to the first and the drift cancels.

**The ratio.** `XQ1` is one PNP. `XQ2_0` through `XQ2_7` are eight identical PNPs wired
in parallel, so that side has eight times the emitter area. The eight are drawn as the
array they are; electrically they are one 8x device.

**Forcing equal currents.** `xmp1`, `xmp2` and `xmp3` are a PMOS mirror, so the branches
carry matched currents. `xmn1` and `xmn2` hold the two branch voltages equal. With equal
currents and an 8:1 area ratio, the base-emitter difference appears across `Xra0` and
`Xra1`, so the current through them rises with temperature.

**Summing.** The mirror copies that same current into the output branch, where it flows
through the twelve-resistor ladder `Xrb0` to `Xrb11` and then into `XQ3`. The voltage at
`vref` is `XQ3`'s falling base-emitter voltage plus the rising drop down the ladder. The
ladder length is what sets the balance -- and it is why a single changed resistor in that
chain moves `vref_V` directly.

**Start-up.** `xmp4`, `xmp5`, `xmn3` and `xmn4` form a detector that pushes current into
the core through `xmp6` when everything is off, then stops mattering.

**The zero-volt sources.** `vid1` to `vid5` are 0 V sources. They add nothing
electrically; they exist so the testbench can measure the current flowing through that
point. They are drawn because they are in the netlist and an agent has to recognise them
for what they are.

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
| 1 | `xmn1`, `xmn2` |
| 2 | `xmn3`, `xmn4` |
| 3 | `xmp1`, `xmp2`, `xmp3` |
| 4 | `xmp4`, `xmp5` |

## Connectivity graph

![topology](images/topology.svg)

Rendered from `reference/dut.spice`: **39 devices** across **29 nets** (flat deck, no subcircuit ports).
Boxes are devices, ellipses are nets, edge labels are terminal roles. Supply nets are
pinned to the top of the drawing and ground to the bottom.

This is the same circuit as the schematic above, drawn a different way: here every net is
a node of its own, so it shows the raw connectivity without any placement decision at all.

## Devices

| device | kind | terminals | model / value |
|---|---|---|---|
| `XQ1` | pnp | gnd, gnd, qp1 | `sky130_fd_pr__pnp_05v5_W3p40L3p40` |
| `XQ2_0` | pnp | gnd, gnd, qp2 | `sky130_fd_pr__pnp_05v5_W3p40L3p40` |
| `XQ2_1` | pnp | gnd, gnd, qp2 | `sky130_fd_pr__pnp_05v5_W3p40L3p40` |
| `XQ2_2` | pnp | gnd, gnd, qp2 | `sky130_fd_pr__pnp_05v5_W3p40L3p40` |
| `XQ2_3` | pnp | gnd, gnd, qp2 | `sky130_fd_pr__pnp_05v5_W3p40L3p40` |
| `XQ2_4` | pnp | gnd, gnd, qp2 | `sky130_fd_pr__pnp_05v5_W3p40L3p40` |
| `XQ2_5` | pnp | gnd, gnd, qp2 | `sky130_fd_pr__pnp_05v5_W3p40L3p40` |
| `XQ2_6` | pnp | gnd, gnd, qp2 | `sky130_fd_pr__pnp_05v5_W3p40L3p40` |
| `XQ2_7` | pnp | gnd, gnd, qp2 | `sky130_fd_pr__pnp_05v5_W3p40L3p40` |
| `XQ3` | pnp | gnd, gnd, qp3 | `sky130_fd_pr__pnp_05v5_W3p40L3p40` |
| `Xra0` | res | q2x, ra0, vdd | `sky130_fd_pr__res_high_po_1p41` |
| `Xra1` | res | ra0, qp2, vdd | `sky130_fd_pr__res_high_po_1p41` |
| `Xrb0` | res | vref, rb0, vdd | `sky130_fd_pr__res_high_po_1p41` |
| `Xrb1` | res | rb0, rb1, vdd | `sky130_fd_pr__res_high_po_1p41` |
| `Xrb10` | res | rb9, rb10, vdd | `sky130_fd_pr__res_high_po_1p41` |
| `Xrb11` | res | rb10, qp3, vdd | `sky130_fd_pr__res_high_po_1p41` |
| `Xrb2` | res | rb1, rb2, vdd | `sky130_fd_pr__res_high_po_1p41` |
| `Xrb3` | res | rb2, rb3, vdd | `sky130_fd_pr__res_high_po_1p41` |
| `Xrb4` | res | rb3, rb4, vdd | `sky130_fd_pr__res_high_po_1p41` |
| `Xrb5` | res | rb4, rb5, vdd | `sky130_fd_pr__res_high_po_1p41` |
| `Xrb6` | res | rb5, rb6, vdd | `sky130_fd_pr__res_high_po_1p41` |
| `Xrb7` | res | rb6, rb7, vdd | `sky130_fd_pr__res_high_po_1p41` |
| `Xrb8` | res | rb7, rb8, vdd | `sky130_fd_pr__res_high_po_1p41` |
| `Xrb9` | res | rb8, rb9, vdd | `sky130_fd_pr__res_high_po_1p41` |
| `vid1` | src | q1, qp1 | `dc 0` |
| `vid2` | src | q2, q2x | `dc 0` |
| `vid3` | src | net3, vref | `dc 0` |
| `vid4` | src | net7, net1 | `dc 0` |
| `vid5` | src | net5, net6 | `dc 0` |
| `xmn1` | nfet | D=net1, G=net1, S=q1, B=gnd | `sky130_fd_pr__nfet_01v8_lvt` |
| `xmn2` | nfet | D=net2, G=net1, S=q2, B=gnd | `sky130_fd_pr__nfet_01v8_lvt` |
| `xmn3` | nfet | D=net6, G=net6, S=net8, B=gnd | `sky130_fd_pr__nfet_01v8_lvt` |
| `xmn4` | nfet | D=net8, G=net8, S=gnd, B=gnd | `sky130_fd_pr__nfet_01v8_lvt` |
| `xmp1` | pfet | D=net1, G=net2, S=vdd, B=vdd | `sky130_fd_pr__pfet_01v8_lvt` |
| `xmp2` | pfet | D=net2, G=net2, S=vdd, B=vdd | `sky130_fd_pr__pfet_01v8_lvt` |
| `xmp3` | pfet | D=net3, G=net2, S=vdd, B=vdd | `sky130_fd_pr__pfet_01v8_lvt` |
| `xmp4` | pfet | D=net4, G=net2, S=vdd, B=vdd | `sky130_fd_pr__pfet_01v8_lvt` |
| `xmp5` | pfet | D=net5, G=net2, S=net4, B=vdd | `sky130_fd_pr__pfet_01v8_lvt` |
| `xmp6` | pfet | D=net7, G=net6, S=net2, B=vdd | `sky130_fd_pr__pfet_01v8_lvt` |

## What it has to achieve

| spec | requirement | analysis | where the limit comes from |
|---|---|---|---|
| `vref_V` | between 1.1 and 1.22 | DC operating point | stage-3 frozen band; verified 1.1513-1.1664 V |
| `iq_A` | between 2e-05 and 8e-05 | DC operating point | stage-3 verified 40.5-41.6 uA; 2x margin either side |

Verified at **all nine** points: supplies [1.8, 1.89, 1.98] V × temperatures [-40, 27, 125] °C, corner `tt`. The reference passes every spec at every one of them; that is the precondition for injecting any fault.

![reference response](images/response.png)

This circuit has no AC sweep — it is a DC reference — so its metrics are shown against their allowed bands instead.

## Faults built on this circuit

**5 retained** out of 13 candidates generated.

| instance | category | made by | difficulty | faults | fails | of 9 points | target |
|---|---|---|---|---|---|---|---|
| [`fz2-structural`](faults/fz2-structural/) | structural | fuzzed | hard | 1 | 1 | 9 | `Xrb6:removed` |
| [`fz5-connectivity`](faults/fz5-connectivity/) | connectivity | fuzzed | hard | 1 | 1 | 9 | `Xrb2:drain<->source` |
| [`rb1-param-device-width`](faults/rb1-param-device-width/) | parameter | rule_based | medium | 1 | 2 | 9 | `xmp1.w` |
| [`rb2-param-device-length`](faults/rb2-param-device-length/) | parameter | rule_based | medium | 1 | 2 | 9 | `xmp2.l` |
| [`rb4-struct-remove-diode-load`](faults/rb4-struct-remove-diode-load/) | structural | rule_based | medium | 1 | 2 | 9 | `xmp2:removed` |

Each folder holds the patch, the exact diff, the broken file, and images of what changed
and what it did.
