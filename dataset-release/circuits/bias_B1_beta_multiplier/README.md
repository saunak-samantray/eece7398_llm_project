# bias_B1_beta_multiplier

**Family** bias reference | **split** development | **PDK** pinned SKY130 open_pdks 54435919 | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | project-authored |
| design_basis | self-biased beta-multiplier current reference |

## What it is

A self-biased beta-multiplier current reference. It generates a current that is set by a resistor and a device ratio rather than by the supply voltage, and mirrors copies of it out. Its job is to stay put: the output current must hold its band across supply and temperature, and the mirror ratio must track. There is no AC path, so everything is measured at the DC operating point.

## How it works

A self-biased current reference: it makes a current that barely depends on the supply.

**The idea.** A beta multiplier does not copy a current from anywhere -- it finds its own.
`XM3` and `XM4` form a PMOS mirror from `vdd`, which forces the two branches to carry the
same current. The two branches are then made deliberately unequal: `XM1` is a plain
diode-connected NMOS, while `XM2` is four of the same device in parallel (`m=4`) with a
resistor string under its source.

Equal current through a 1x device and a 4x device needs different gate-source voltages.
Both gates are on `vbn`, so that difference has to appear across the resistors
`XR0`, `XR1` and `XR2` in series from `sR` to ground. The circuit settles at the one
current where that is true. Because the balance is between a device ratio and a resistor,
not between a current and the supply, the result is nearly supply-independent -- and
that is exactly what `iout1_A` checks across three supply voltages.

**Start-up.** This balance has a second solution: everything off, nothing conducting.
`Rkick`, a 3 MOhm resistor from `vdd` to `vbn`, leaks a tiny current into the NMOS gates so
the circuit always leaves the dead state. It carries almost no current once running.

**Outputs.** `XMo1` and `XMo2` copy the branch current out. `XMo2` is `m=2`, so it should
deliver twice `XMo1`; `mirror_ratio` is the spec that checks it did.

**Where it is fragile.** The current is set by a ratio and a resistance, so the resistor
string and the `m=4` on `XM2` are the two things the reference cannot survive losing.
Removing `XM1` removes the diode the whole loop is referenced to.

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
| 1 | `XM3`, `XM4`, `XMo1` |

## Connectivity graph

![topology](images/topology.svg)

Rendered from `reference/dut.spice`: **10 devices** across **9 nets** (flat deck, no subcircuit ports).
Boxes are devices, ellipses are nets, edge labels are terminal roles. Supply nets are
pinned to the top of the drawing and ground to the bottom.

This is the same circuit as the schematic above, drawn a different way: here every net is
a node of its own, so it shows the raw connectivity without any placement decision at all.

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
