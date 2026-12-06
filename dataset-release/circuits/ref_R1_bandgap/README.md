# ref_R1_bandgap

**Family** voltage reference | **PDK** pinned SKY130 open_pdks 54435919 | **simulator** ngspice 45.2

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

**67 retained** out of 105 candidates generated.

| instance | category | made by | difficulty | faults | fails | of 9 points | target |
|---|---|---|---|---|---|---|---|
| [`df-Xra0`](faults/df-Xra0/) | structural | family | medium | 1 | 2 | — | `Xra0:res_high_po->res_xhigh_po` |
| [`df-Xra1`](faults/df-Xra1/) | structural | family | medium | 1 | 2 | — | `Xra1:res_high_po->res_xhigh_po` |
| [`df-Xrb0`](faults/df-Xrb0/) | structural | family | hard | 1 | 1 | — | `Xrb0:res_high_po->res_xhigh_po` |
| [`df-Xrb1`](faults/df-Xrb1/) | structural | family | hard | 1 | 1 | — | `Xrb1:res_high_po->res_xhigh_po` |
| [`df-Xrb10`](faults/df-Xrb10/) | structural | family | hard | 1 | 1 | — | `Xrb10:res_high_po->res_xhigh_po` |
| [`df-Xrb11`](faults/df-Xrb11/) | structural | family | hard | 1 | 1 | — | `Xrb11:res_high_po->res_xhigh_po` |
| [`df-Xrb2`](faults/df-Xrb2/) | structural | family | hard | 1 | 1 | — | `Xrb2:res_high_po->res_xhigh_po` |
| [`df-Xrb3`](faults/df-Xrb3/) | structural | family | hard | 1 | 1 | — | `Xrb3:res_high_po->res_xhigh_po` |
| [`df-Xrb4`](faults/df-Xrb4/) | structural | family | hard | 1 | 1 | — | `Xrb4:res_high_po->res_xhigh_po` |
| [`df-Xrb5`](faults/df-Xrb5/) | structural | family | hard | 1 | 1 | — | `Xrb5:res_high_po->res_xhigh_po` |
| [`df-Xrb6`](faults/df-Xrb6/) | structural | family | hard | 1 | 1 | — | `Xrb6:res_high_po->res_xhigh_po` |
| [`df-Xrb7`](faults/df-Xrb7/) | structural | family | hard | 1 | 1 | — | `Xrb7:res_high_po->res_xhigh_po` |
| [`df-Xrb8`](faults/df-Xrb8/) | structural | family | hard | 1 | 1 | — | `Xrb8:res_high_po->res_xhigh_po` |
| [`df-Xrb9`](faults/df-Xrb9/) | structural | family | hard | 1 | 1 | — | `Xrb9:res_high_po->res_xhigh_po` |
| [`fl-xmn1-1v8`](faults/fl-xmn1-1v8/) | structural | flavour | medium | 1 | 2 | — | `xmn1:nfet_01v8_lvt->nfet_01v8` |
| [`fl-xmn2-1v8`](faults/fl-xmn2-1v8/) | structural | flavour | medium | 1 | 2 | — | `xmn2:nfet_01v8_lvt->nfet_01v8` |
| [`fl-xmp1-1v8`](faults/fl-xmp1-1v8/) | structural | flavour | medium | 1 | 2 | — | `xmp1:pfet_01v8_lvt->pfet_01v8` |
| [`fl-xmp1-hvt`](faults/fl-xmp1-hvt/) | structural | flavour | medium | 1 | 2 | — | `xmp1:pfet_01v8_lvt->pfet_01v8_hvt` |
| [`fl-xmp2-1v8`](faults/fl-xmp2-1v8/) | structural | flavour | medium | 1 | 2 | — | `xmp2:pfet_01v8_lvt->pfet_01v8` |
| [`fl-xmp2-hvt`](faults/fl-xmp2-hvt/) | structural | flavour | medium | 1 | 2 | — | `xmp2:pfet_01v8_lvt->pfet_01v8_hvt` |
| [`fl-xmp3-1v8`](faults/fl-xmp3-1v8/) | structural | flavour | hard | 1 | 1 | — | `xmp3:pfet_01v8_lvt->pfet_01v8` |
| [`fl-xmp3-hvt`](faults/fl-xmp3-hvt/) | structural | flavour | hard | 1 | 1 | — | `xmp3:pfet_01v8_lvt->pfet_01v8_hvt` |
| [`fl-xmp4-1v8`](faults/fl-xmp4-1v8/) | structural | flavour | hard | 1 | 1 | — | `xmp4:pfet_01v8_lvt->pfet_01v8` |
| [`fl-xmp4-hvt`](faults/fl-xmp4-hvt/) | structural | flavour | hard | 1 | 1 | — | `xmp4:pfet_01v8_lvt->pfet_01v8_hvt` |
| [`fl-xmp5-1v8`](faults/fl-xmp5-1v8/) | structural | flavour | hard | 1 | 1 | — | `xmp5:pfet_01v8_lvt->pfet_01v8` |
| [`fl-xmp5-hvt`](faults/fl-xmp5-hvt/) | structural | flavour | hard | 1 | 1 | — | `xmp5:pfet_01v8_lvt->pfet_01v8_hvt` |
| [`fz2-structural`](faults/fz2-structural/) | structural | fuzzed | hard | 1 | 1 | 9 | `Xrb6:removed` |
| [`fz5-connectivity`](faults/fz5-connectivity/) | connectivity | fuzzed | hard | 1 | 1 | 9 | `Xrb2:drain<->source` |
| [`mr-diode-xmn2`](faults/mr-diode-xmn2/) | connectivity | mirror | hard | 1 | 1 | — | `xmn2:gate net1->own drain net2 (diode-connected)` |
| [`mr-diode-xmp1`](faults/mr-diode-xmp1/) | connectivity | mirror | hard | 1 | 1 | — | `xmp1:gate net2->own drain net1 (diode-connected)` |
| [`mr-release-xmn1-gnd`](faults/mr-release-xmn1-gnd/) | connectivity | mirror | medium | 1 | 2 | — | `xmn1:diode tie broken, gate->gnd` |
| [`mr-release-xmn1-net2`](faults/mr-release-xmn1-net2/) | connectivity | mirror | medium | 1 | 2 | — | `xmn1:diode tie broken, gate->net2` |
| [`mr-release-xmn1-net3`](faults/mr-release-xmn1-net3/) | connectivity | mirror | hard | 1 | 1 | — | `xmn1:diode tie broken, gate->net3` |
| [`mr-release-xmn1-net4`](faults/mr-release-xmn1-net4/) | connectivity | mirror | medium | 1 | 2 | — | `xmn1:diode tie broken, gate->net4` |
| [`mr-release-xmp2-gnd`](faults/mr-release-xmp2-gnd/) | connectivity | mirror | medium | 1 | 2 | — | `xmp2:diode tie broken, gate->gnd` |
| [`mr-release-xmp2-net1`](faults/mr-release-xmp2-net1/) | connectivity | mirror | medium | 1 | 2 | — | `xmp2:diode tie broken, gate->net1` |
| [`mr-release-xmp2-net3`](faults/mr-release-xmp2-net3/) | connectivity | mirror | medium | 1 | 2 | — | `xmp2:diode tie broken, gate->net3` |
| [`mr-release-xmp2-net4`](faults/mr-release-xmp2-net4/) | connectivity | mirror | medium | 1 | 2 | — | `xmp2:diode tie broken, gate->net4` |
| [`np-xmn1`](faults/np-xmn1/) | structural | polarity | medium | 1 | 2 | — | `xmn1:nfet->pfet` |
| [`np-xmn2`](faults/np-xmn2/) | structural | polarity | medium | 1 | 2 | — | `xmn2:nfet->pfet` |
| [`np-xmn3`](faults/np-xmn3/) | structural | polarity | hard | 1 | 1 | — | `xmn3:nfet->pfet` |
| [`np-xmp1`](faults/np-xmp1/) | structural | polarity | hard | 1 | 1 | — | `xmp1:pfet->nfet` |
| [`np-xmp2`](faults/np-xmp2/) | structural | polarity | hard | 1 | 1 | — | `xmp2:pfet->nfet` |
| [`np-xmp3`](faults/np-xmp3/) | structural | polarity | hard | 1 | 1 | — | `xmp3:pfet->nfet` |
| [`np-xmp4`](faults/np-xmp4/) | structural | polarity | hard | 1 | 1 | — | `xmp4:pfet->nfet` |
| [`np-xmp6`](faults/np-xmp6/) | structural | polarity | hard | 1 | 1 | — | `xmp6:pfet->nfet` |
| [`rb1-param-device-width`](faults/rb1-param-device-width/) | parameter | rule_based | medium | 1 | 2 | 9 | `xmp1.w` |
| [`rb2-param-device-length`](faults/rb2-param-device-length/) | parameter | rule_based | medium | 1 | 2 | 9 | `xmp2.l` |
| [`rb4-struct-remove-diode-load`](faults/rb4-struct-remove-diode-load/) | structural | rule_based | medium | 1 | 2 | 9 | `xmp2:removed` |
| [`vs-decade_up-xmp1.m`](faults/vs-decade_up-xmp1.m/) | parameter | value_shape | medium | 1 | 2 | — | `xmp1.m` |
| [`vs-decade_up-xmp2.m`](faults/vs-decade_up-xmp2.m/) | parameter | value_shape | medium | 1 | 2 | — | `xmp2.m` |
| [`vs-transpose_0-xmp1.l`](faults/vs-transpose_0-xmp1.l/) | parameter | value_shape | medium | 1 | 2 | — | `xmp1.l` |
| [`vs-transpose_0-xmp2.l`](faults/vs-transpose_0-xmp2.l/) | parameter | value_shape | medium | 1 | 2 | — | `xmp2.l` |
| [`vs-transpose_0-xmp2.w`](faults/vs-transpose_0-xmp2.w/) | parameter | value_shape | medium | 1 | 2 | — | `xmp2.w` |
| [`vs-transpose_0-xmp3.l`](faults/vs-transpose_0-xmp3.l/) | parameter | value_shape | hard | 1 | 1 | — | `xmp3.l` |
| [`vs-transpose_0-xmp3.w`](faults/vs-transpose_0-xmp3.w/) | parameter | value_shape | hard | 1 | 1 | — | `xmp3.w` |
| [`wr-gate-xmp2-rb6`](faults/wr-gate-xmp2-rb6/) | connectivity | gate | medium | 1 | 2 | — | `xmp2:gate->rb6` |
| [`wr-gate-xmp3-rb2`](faults/wr-gate-xmp3-rb2/) | connectivity | gate | hard | 1 | 1 | — | `xmp3:gate->rb2` |
| [`wr-gate-xmp6-qp1`](faults/wr-gate-xmp6-qp1/) | connectivity | gate | hard | 1 | 1 | — | `xmp6:gate->qp1` |
| [`wr-rail-bulk-xmn1-vdd`](faults/wr-rail-bulk-xmn1-vdd/) | connectivity | rail | medium | 1 | 2 | — | `xmn1:bulk->vdd` |
| [`wr-rail-bulk-xmn2-vdd`](faults/wr-rail-bulk-xmn2-vdd/) | connectivity | rail | medium | 1 | 2 | — | `xmn2:bulk->vdd` |
| [`wr-rail-bulk-xmp2-gnd`](faults/wr-rail-bulk-xmp2-gnd/) | connectivity | rail | medium | 1 | 2 | — | `xmp2:bulk->gnd` |
| [`wr-rail-src-xmn1-gnd`](faults/wr-rail-src-xmn1-gnd/) | connectivity | rail | medium | 1 | 2 | — | `xmn1:source->gnd` |
| [`wr-short-xmn1-net3`](faults/wr-short-xmn1-net3/) | connectivity | short | medium | 1 | 2 | — | `xmn1:drain->net3` |
| [`wr-short-xmn2-net1`](faults/wr-short-xmn2-net1/) | connectivity | short | medium | 1 | 2 | — | `xmn2:drain->net1` |
| [`wr-short-xmn2-net3`](faults/wr-short-xmn2-net3/) | connectivity | short | medium | 1 | 2 | — | `xmn2:drain->net3` |
| [`wr-short-xmp1-net2`](faults/wr-short-xmp1-net2/) | connectivity | short | medium | 1 | 2 | — | `xmp1:drain->net2` |

Each folder holds the patch, the exact diff, the broken file, and images of what changed
and what it did.
