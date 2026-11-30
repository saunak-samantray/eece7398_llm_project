# bias_B1_beta_multiplier

**Family** bias reference | **split** development | **PDK** pinned SKY130 open_pdks 54435919 | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | project-authored |
| design_basis | self-biased beta-multiplier current reference |

## What it is

A self-biased beta-multiplier current reference. It generates a current that is set by a resistor and a device ratio rather than by the supply voltage, and mirrors copies of it out. Its job is to stay put: the output current must hold its band across supply and temperature, and the mirror ratio must track. There is no AC path, so everything is measured at the DC operating point.

## Topology

![topology](images/topology.svg)

Rendered from `reference/dut.spice`: **10 devices** across **9 nets** (flat deck, no subcircuit ports).
Boxes are devices, ellipses are nets, edge labels are terminal roles. Supply nets are
pinned to the top of the drawing and ground to the bottom. This is a connectivity graph
drawn from the netlist, not a hand-drawn schematic — the project has no schematic source.

## Devices

| device | kind | terminals | model / value |
|---|---|---|---|
| `Rkick` | res | vdd, vbn | `3Meg` |
| `XM1` | nfet | D=vbn, G=vbn, S=0, B=0 | `sky130_fd_pr__nfet_01v8` |
| `XM2` | nfet | D=vbp, G=vbn, S=sR, B=0 | `sky130_fd_pr__nfet_01v8` |
| `XM3` | pfet | D=vbp, G=vbp, S=vdd, B=vdd | `sky130_fd_pr__pfet_01v8` |
| `XM4` | pfet | D=vbn, G=vbp, S=vdd, B=vdd | `sky130_fd_pr__pfet_01v8` |
| `XMo1` | pfet | D=o1, G=vbp, S=vdd, B=vdd | `sky130_fd_pr__pfet_01v8` |
| `XMo2` | pfet | D=o2, G=vbp, S=vdd, B=vdd | `sky130_fd_pr__pfet_01v8` |
| `XR0` | res | sR, r1, 0 | `sky130_fd_pr__res_high_po_1p41` |
| `XR1` | res | r1, r2, 0 | `sky130_fd_pr__res_high_po_1p41` |
| `XR2` | res | r2, 0, 0 | `sky130_fd_pr__res_high_po_1p41` |

## What it has to achieve

| spec | requirement | analysis | where the limit comes from |
|---|---|---|---|
| `iout1_A` | between 5e-06 and 2e-05 | DC operating point | stage-3 verified 8.016-12.341 uA across the grid |
| `mirror_ratio` | between 1.8 and 2.2 | DC operating point | 1x/2x output devices; stage-3 verified ratio 2.000 |

Verified at **all nine** points: supplies [1.62, 1.8, 1.98] V × temperatures [-40, 27, 125] °C, corner `tt`. The reference passes every spec at every one of them; that is the precondition for injecting any fault.

![reference response](images/response.png)

This circuit has no AC sweep — it is a DC reference — so its metrics are shown against their allowed bands instead.

## Faults built on this circuit

**8 retained** out of 13 candidates generated.

| instance | category | made by | difficulty | faults | fails | of 9 points | target |
|---|---|---|---|---|---|---|---|
| [`cb1-combined`](faults/cb1-combined/) | combined | combined | medium | 2 | 2 | 9 | `XMo1:removed; XM2:removed` |
| [`cb3-combined`](faults/cb3-combined/) | combined | combined | hard | 2 | 1 | 9 | `Rkick:terminal1->sky130_fd_pr__res_high_po_1p41; XM3.w` |
| [`fz1-parameter`](faults/fz1-parameter/) | parameter | fuzzed | hard | 1 | 1 | 9 | `XM3.w` |
| [`fz4-structural`](faults/fz4-structural/) | structural | fuzzed | medium | 1 | 2 | 9 | `XMo1:removed` |
| [`fz6-structural`](faults/fz6-structural/) | structural | fuzzed | hard | 1 | 1 | 9 | `XM2:removed` |
| [`rb1-param-device-width`](faults/rb1-param-device-width/) | parameter | rule_based | hard | 1 | 1 | 9 | `XM1.w` |
| [`rb2-param-device-length`](faults/rb2-param-device-length/) | parameter | rule_based | hard | 1 | 1 | 9 | `XM2.l` |
| [`rb4-struct-remove-diode-load`](faults/rb4-struct-remove-diode-load/) | structural | rule_based | hard | 1 | 1 | 9 | `XM1:removed` |

Each folder holds the patch, the exact diff, the broken file, and images of what changed
and what it did.
