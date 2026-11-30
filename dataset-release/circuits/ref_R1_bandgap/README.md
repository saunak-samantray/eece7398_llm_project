# ref_R1_bandgap

**Family** voltage reference | **split** held_out | **PDK** pinned SKY130 open_pdks 54435919 | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | project-authored |
| design_basis | bandgap voltage reference, corrected from the Sizing Suite sky130_bgr topology |

## What it is

A bandgap voltage reference: a PTAT current summed against a base-emitter voltage to cancel temperature drift and hold an output voltage steady. It is the most tightly balanced circuit in the set, which is why stacking two faults on it usually stops it converging rather than merely shifting it off spec.

## Topology

![topology](images/topology.svg)

Rendered from `reference/dut.spice`: **39 devices** across **29 nets** (flat deck, no subcircuit ports).
Boxes are devices, ellipses are nets, edge labels are terminal roles. Supply nets are
pinned to the top of the drawing and ground to the bottom. This is a connectivity graph
drawn from the netlist, not a hand-drawn schematic — the project has no schematic source.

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
