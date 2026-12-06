# fan_smc

**Family** multi stage opamp | **PDK** pinned SKY130 open_pdks 54435919 | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | Open-Source Analog Circuit Sizing Benchmark Suite |
| upstream | CODA-Team/AnalogGym |
| licence | BSD-3-Clause |
| suite_revision | e8308aa273c1a6737a5dee89178c4d48270ff87e |

## What it is

A multi-stage amplifier with split-capacitor Miller compensation. More gain stages buy more gain but add poles, so the compensation network is doing more work than in a two-stage design and is correspondingly easier to break. This circuit instantiates `fan_smc_pin_3` as a block, so a fault inside that block is literally the same netlist as the standalone op-amp task; the two are not independent designs.

## How it works

A three-stage operational transconductance amplifier with a single Miller capacitor.

**Bias fan-out.** `I0` pushes the reference current into `xm0`, a diode-connected PMOS.
The gate voltage it makes, `net013`, is shared by `xm4` (the tail), `xm7`, `xm3`, `xm2`
and `xm1` -- one current setting five branches. `VB3` and `VB4`, the cascode gate
voltages, come from the strings `xm3`/`xm14`, `xm1`/`xm12`/`xm17` and `xm2`/`xm13`/`xm18`.

**First stage.** `xm4` sources the tail into `net31`. The PMOS input pair is `xm8`
(`VINN`) and `xm9` (`VINP`). Their drains, `DM_2` and `net063`, are each also the drain
of a current sink (`xm19`, `xm20`) and the source of an NMOS cascode (`xm15`, `xm16`) --
the folded-cascode arrangement. `xm15` lands on `VOUTN`, which `xm5` diode-loads and `xm6`
mirrors onto `net050`, so the differential signal arrives single-ended at `net050`.

**Second and third stages.** `net050` drives the output PMOS `xm11` directly. It also
goes the long way round to the output NMOS: through `xm10` into `net043`, which `xm21`
diode-loads, then through `xm22` into `net049`, which `xm7` loads as a current source, and
finally into the gate of `xm23`. The output `VOUT` sits between `xm11` and `xm23`.

**Compensation.** `C0`, from `net050` to `VOUT`, is the single Miller capacitor that gives
the topology its name. With three stages and one capacitor, `pm_deg` is the spec that
notices first when anything in the chain moves.

**A detail worth knowing.** This netlist writes its ports in lower case (`vdda`, `gnda`,
`vout`) and its device terminals in upper case (`VDDA`, `GNDA`, `VOUT`). SPICE does not
care; both spellings are the same net. Any tool that reads this file and treats names as
case-sensitive will draw a supply rail that connects to nothing.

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
| 1 | `xm15`, `xm16`, `xm17`, `xm12`, `xm18`, `xm13` |
| 2 | `xm19`, `xm20` |
| 3 | `xm22`, `xm21` |
| 4 | `xm7`, `xm6`, `xm5`, `xm3`, `xm2`, `xm1`, `xm0` |
| 5 | `xm9`, `xm8` |

## Connectivity graph

![topology](images/topology.svg)

Rendered from `reference/dut.spice`: **26 devices** across **18 nets**, with ports `gnda`, `vdda`, `vinn`, `vinp`, `vout`.
Boxes are devices, ellipses are nets, edge labels are terminal roles. Supply nets are
pinned to the top of the drawing and ground to the bottom.

This is the same circuit as the schematic above, drawn a different way: here every net is
a node of its own, so it shows the raw connectivity without any placement decision at all.

![fan_smc_pin_3](images/subcircuit-fan_smc_pin_3.svg)

`fan_smc_pin_3` is instantiated inside this circuit; the block above is its contents.

## Devices

| device | kind | terminals | model / value |
|---|---|---|---|
| `C0` | cap | net050, VOUT | `'CAPACITOR_0'` |
| `I0` | src | net013, GNDA | `'CURRENT_0_BIAS'` |
| `xm0` | pfet | D=net013, G=net013, S=VDDA, B=VDDA | `sky130_fd_pr__pfet_01v8` |
| `xm1` | pfet | D=VB4, G=net013, S=VDDA, B=VDDA | `sky130_fd_pr__pfet_01v8` |
| `xm10` | pfet | D=net043, G=net050, S=VDDA, B=VDDA | `sky130_fd_pr__pfet_01v8` |
| `xm11` | pfet | D=VOUT, G=net050, S=VDDA, B=VDDA | `sky130_fd_pr__pfet_01v8` |
| `xm12` | nfet | D=VB4, G=VB3, S=net54, B=GNDA | `sky130_fd_pr__nfet_01v8` |
| `xm13` | nfet | D=DM_1, G=VB3, S=net56, B=GNDA | `sky130_fd_pr__nfet_01v8` |
| `xm14` | nfet | D=VB3, G=VB3, S=GNDA, B=GNDA | `sky130_fd_pr__nfet_01v8` |
| `xm15` | nfet | D=VOUTN, G=VB3, S=DM_2, B=GNDA | `sky130_fd_pr__nfet_01v8` |
| `xm16` | nfet | D=net050, G=VB3, S=net063, B=GNDA | `sky130_fd_pr__nfet_01v8` |
| `xm17` | nfet | D=net54, G=VB4, S=GNDA, B=GNDA | `sky130_fd_pr__nfet_01v8` |
| `xm18` | nfet | D=net56, G=VB4, S=GNDA, B=GNDA | `sky130_fd_pr__nfet_01v8` |
| `xm19` | nfet | D=DM_2, G=VB4, S=GNDA, B=GNDA | `sky130_fd_pr__nfet_01v8` |
| `xm2` | pfet | D=DM_1, G=net013, S=VDDA, B=VDDA | `sky130_fd_pr__pfet_01v8` |
| `xm20` | nfet | D=net063, G=VB4, S=GNDA, B=GNDA | `sky130_fd_pr__nfet_01v8` |
| `xm21` | nfet | D=net043, G=net043, S=GNDA, B=GNDA | `sky130_fd_pr__nfet_01v8` |
| `xm22` | nfet | D=net049, G=net043, S=GNDA, B=GNDA | `sky130_fd_pr__nfet_01v8` |
| `xm23` | nfet | D=VOUT, G=net049, S=GNDA, B=GNDA | `sky130_fd_pr__nfet_01v8` |
| `xm3` | pfet | D=VB3, G=net013, S=VDDA, B=VDDA | `sky130_fd_pr__pfet_01v8` |
| `xm4` | pfet | D=net31, G=net013, S=VDDA, B=VDDA | `sky130_fd_pr__pfet_01v8` |
| `xm5` | pfet | D=VOUTN, G=VOUTN, S=VDDA, B=VDDA | `sky130_fd_pr__pfet_01v8` |
| `xm6` | pfet | D=net050, G=VOUTN, S=VDDA, B=VDDA | `sky130_fd_pr__pfet_01v8` |
| `xm7` | pfet | D=net049, G=net013, S=VDDA, B=VDDA | `sky130_fd_pr__pfet_01v8` |
| `xm8` | pfet | D=DM_2, G=VINN, S=net31, B=net31 | `sky130_fd_pr__pfet_01v8` |
| `xm9` | pfet | D=net063, G=VINP, S=net31, B=net31 | `sky130_fd_pr__pfet_01v8` |

## What it has to achieve

| spec | requirement | analysis | where the limit comes from |
|---|---|---|---|
| `gain_dB` | > 57.976 | AC, open loop | verified worst case 63.976 dB, 6 dB margin |
| `ugf_Hz` | > 1.26298e+06 | AC, unity-gain frequency | verified worst case 2020761 Hz, 1.6x margin |
| `pm_deg` | > 68.315 | AC, phase margin | verified worst case 74.015 deg, 5.7 deg margin |

Verified at **all nine** points: supplies [1.8, 1.89, 1.98] V × temperatures [-40, 27, 125] °C, corner `tt`. The reference passes every spec at every one of them; that is the precondition for injecting any fault.

![reference response](images/response.png)

Reference frequency response at the nominal point, with spec limits drawn.

## Faults built on this circuit

**95 retained** out of 144 candidates generated.

| instance | category | made by | difficulty | faults | fails | of 9 points | target |
|---|---|---|---|---|---|---|---|
| [`cb2-combined`](faults/cb2-combined/) | combined | combined | easy | 2 | 3 | 9 | `xm15:bulk->VOUT; xm10:removed` |
| [`fl-xm0-hvt`](faults/fl-xm0-hvt/) | structural | flavour | hard | 1 | 1 | — | `xm0:pfet_01v8->pfet_01v8_hvt` |
| [`fl-xm0-lvt`](faults/fl-xm0-lvt/) | structural | flavour | medium | 1 | 2 | — | `xm0:pfet_01v8->pfet_01v8_lvt` |
| [`fl-xm1-lvt`](faults/fl-xm1-lvt/) | structural | flavour | easy | 1 | 3 | — | `xm1:pfet_01v8->pfet_01v8_lvt` |
| [`fl-xm10-lvt`](faults/fl-xm10-lvt/) | structural | flavour | medium | 1 | 2 | — | `xm10:pfet_01v8->pfet_01v8_lvt` |
| [`fl-xm11-lvt`](faults/fl-xm11-lvt/) | structural | flavour | hard | 1 | 1 | — | `xm11:pfet_01v8->pfet_01v8_lvt` |
| [`fl-xm14-lvt`](faults/fl-xm14-lvt/) | structural | flavour | hard | 1 | 1 | — | `xm14:nfet_01v8->nfet_01v8_lvt` |
| [`fl-xm15-lvt`](faults/fl-xm15-lvt/) | structural | flavour | hard | 1 | 1 | — | `xm15:nfet_01v8->nfet_01v8_lvt` |
| [`fl-xm16-lvt`](faults/fl-xm16-lvt/) | structural | flavour | easy | 1 | 3 | — | `xm16:nfet_01v8->nfet_01v8_lvt` |
| [`fl-xm19-lvt`](faults/fl-xm19-lvt/) | structural | flavour | easy | 1 | 3 | — | `xm19:nfet_01v8->nfet_01v8_lvt` |
| [`fl-xm20-lvt`](faults/fl-xm20-lvt/) | structural | flavour | easy | 1 | 3 | — | `xm20:nfet_01v8->nfet_01v8_lvt` |
| [`fl-xm5-hvt`](faults/fl-xm5-hvt/) | structural | flavour | medium | 1 | 2 | — | `xm5:pfet_01v8->pfet_01v8_hvt` |
| [`fl-xm5-lvt`](faults/fl-xm5-lvt/) | structural | flavour | easy | 1 | 3 | — | `xm5:pfet_01v8->pfet_01v8_lvt` |
| [`fl-xm6-hvt`](faults/fl-xm6-hvt/) | structural | flavour | easy | 1 | 3 | — | `xm6:pfet_01v8->pfet_01v8_hvt` |
| [`fl-xm6-lvt`](faults/fl-xm6-lvt/) | structural | flavour | easy | 1 | 3 | — | `xm6:pfet_01v8->pfet_01v8_lvt` |
| [`fl-xm7-lvt`](faults/fl-xm7-lvt/) | structural | flavour | easy | 1 | 3 | — | `xm7:pfet_01v8->pfet_01v8_lvt` |
| [`fl-xm9-lvt`](faults/fl-xm9-lvt/) | structural | flavour | easy | 1 | 3 | — | `xm9:pfet_01v8->pfet_01v8_lvt` |
| [`fz1-structural`](faults/fz1-structural/) | structural | fuzzed | hard | 1 | 1 | 9 | `C0:removed` |
| [`fz2-structural`](faults/fz2-structural/) | structural | fuzzed | easy | 1 | 3 | 9 | `xm19:removed` |
| [`fz4-structural`](faults/fz4-structural/) | structural | fuzzed | easy | 1 | 3 | 9 | `xm10:removed` |
| [`fz5-parameter`](faults/fz5-parameter/) | parameter | fuzzed | easy | 1 | 3 | 9 | `MOSFET_0_8_L_BIASCM_PMOS x10.0` |
| [`fz6-connectivity`](faults/fz6-connectivity/) | connectivity | fuzzed | easy | 1 | 3 | 9 | `xm15:bulk->VOUT` |
| [`mr-diode-xm10`](faults/mr-diode-xm10/) | connectivity | mirror | easy | 1 | 3 | — | `xm10:gate net050->own drain net043 (diode-connected)` |
| [`mr-diode-xm11`](faults/mr-diode-xm11/) | connectivity | mirror | hard | 1 | 1 | — | `xm11:gate net050->own drain VOUT (diode-connected)` |
| [`mr-diode-xm15`](faults/mr-diode-xm15/) | connectivity | mirror | easy | 1 | 3 | — | `xm15:gate VB3->own drain VOUTN (diode-connected)` |
| [`mr-diode-xm16`](faults/mr-diode-xm16/) | connectivity | mirror | easy | 1 | 3 | — | `xm16:gate VB3->own drain net050 (diode-connected)` |
| [`mr-diode-xm17`](faults/mr-diode-xm17/) | connectivity | mirror | easy | 1 | 3 | — | `xm17:gate VB4->own drain net54 (diode-connected)` |
| [`mr-diode-xm19`](faults/mr-diode-xm19/) | connectivity | mirror | easy | 1 | 3 | — | `xm19:gate VB4->own drain DM_2 (diode-connected)` |
| [`mr-diode-xm20`](faults/mr-diode-xm20/) | connectivity | mirror | easy | 1 | 3 | — | `xm20:gate VB4->own drain net063 (diode-connected)` |
| [`mr-diode-xm22`](faults/mr-diode-xm22/) | connectivity | mirror | medium | 1 | 3 | — | `xm22:gate net043->own drain net049 (diode-connected)` |
| [`mr-diode-xm23`](faults/mr-diode-xm23/) | connectivity | mirror | medium | 1 | 2 | — | `xm23:gate net049->own drain VOUT (diode-connected)` |
| [`mr-diode-xm3`](faults/mr-diode-xm3/) | connectivity | mirror | hard | 1 | 1 | — | `xm3:gate net013->own drain VB3 (diode-connected)` |
| [`mr-diode-xm4`](faults/mr-diode-xm4/) | connectivity | mirror | medium | 1 | 2 | — | `xm4:gate net013->own drain net31 (diode-connected)` |
| [`mr-diode-xm6`](faults/mr-diode-xm6/) | connectivity | mirror | easy | 1 | 3 | — | `xm6:gate VOUTN->own drain net050 (diode-connected)` |
| [`mr-diode-xm7`](faults/mr-diode-xm7/) | connectivity | mirror | medium | 1 | 2 | — | `xm7:gate net013->own drain net049 (diode-connected)` |
| [`mr-diode-xm8`](faults/mr-diode-xm8/) | connectivity | mirror | easy | 1 | 3 | — | `xm8:gate VINN->own drain DM_2 (diode-connected)` |
| [`mr-diode-xm9`](faults/mr-diode-xm9/) | connectivity | mirror | medium | 1 | 2 | — | `xm9:gate VINP->own drain net063 (diode-connected)` |
| [`mr-release-xm0-DM_1`](faults/mr-release-xm0-DM_1/) | connectivity | mirror | hard | 1 | 1 | — | `xm0:diode tie broken, gate->DM_1` |
| [`mr-release-xm0-DM_2`](faults/mr-release-xm0-DM_2/) | connectivity | mirror | medium | 1 | 2 | — | `xm0:diode tie broken, gate->DM_2` |
| [`mr-release-xm0-GNDA`](faults/mr-release-xm0-GNDA/) | connectivity | mirror | medium | 1 | 2 | — | `xm0:diode tie broken, gate->GNDA` |
| [`mr-release-xm0-VB3`](faults/mr-release-xm0-VB3/) | connectivity | mirror | hard | 1 | 1 | — | `xm0:diode tie broken, gate->VB3` |
| [`mr-release-xm14-DM_1`](faults/mr-release-xm14-DM_1/) | connectivity | mirror | easy | 1 | 3 | — | `xm14:diode tie broken, gate->DM_1` |
| [`mr-release-xm14-VB4`](faults/mr-release-xm14-VB4/) | connectivity | mirror | easy | 1 | 3 | — | `xm14:diode tie broken, gate->VB4` |
| [`mr-release-xm21-DM_2`](faults/mr-release-xm21-DM_2/) | connectivity | mirror | medium | 1 | 2 | — | `xm21:diode tie broken, gate->DM_2` |
| [`mr-release-xm21-GNDA`](faults/mr-release-xm21-GNDA/) | connectivity | mirror | easy | 1 | 3 | — | `xm21:diode tie broken, gate->GNDA` |
| [`mr-release-xm5-DM_1`](faults/mr-release-xm5-DM_1/) | connectivity | mirror | easy | 1 | 3 | — | `xm5:diode tie broken, gate->DM_1` |
| [`mr-release-xm5-DM_2`](faults/mr-release-xm5-DM_2/) | connectivity | mirror | easy | 1 | 3 | — | `xm5:diode tie broken, gate->DM_2` |
| [`mr-release-xm5-GNDA`](faults/mr-release-xm5-GNDA/) | connectivity | mirror | easy | 1 | 3 | — | `xm5:diode tie broken, gate->GNDA` |
| [`mr-release-xm5-VB3`](faults/mr-release-xm5-VB3/) | connectivity | mirror | easy | 1 | 3 | — | `xm5:diode tie broken, gate->VB3` |
| [`np-xm0`](faults/np-xm0/) | structural | polarity | hard | 1 | 1 | — | `xm0:pfet->nfet` |
| [`np-xm1`](faults/np-xm1/) | structural | polarity | hard | 1 | 1 | — | `xm1:pfet->nfet` |
| [`np-xm10`](faults/np-xm10/) | structural | polarity | easy | 1 | 3 | — | `xm10:pfet->nfet` |
| [`np-xm11`](faults/np-xm11/) | structural | polarity | easy | 1 | 3 | — | `xm11:pfet->nfet` |
| [`np-xm14`](faults/np-xm14/) | structural | polarity | medium | 1 | 2 | — | `xm14:nfet->pfet` |
| [`np-xm15`](faults/np-xm15/) | structural | polarity | easy | 1 | 3 | — | `xm15:nfet->pfet` |
| [`np-xm16`](faults/np-xm16/) | structural | polarity | easy | 1 | 3 | — | `xm16:nfet->pfet` |
| [`np-xm17`](faults/np-xm17/) | structural | polarity | easy | 1 | 3 | — | `xm17:nfet->pfet` |
| [`np-xm19`](faults/np-xm19/) | structural | polarity | easy | 1 | 3 | — | `xm19:nfet->pfet` |
| [`np-xm20`](faults/np-xm20/) | structural | polarity | easy | 1 | 3 | — | `xm20:nfet->pfet` |
| [`np-xm21`](faults/np-xm21/) | structural | polarity | easy | 1 | 3 | — | `xm21:nfet->pfet` |
| [`np-xm22`](faults/np-xm22/) | structural | polarity | medium | 1 | 2 | — | `xm22:nfet->pfet` |
| [`np-xm23`](faults/np-xm23/) | structural | polarity | medium | 1 | 2 | — | `xm23:nfet->pfet` |
| [`np-xm4`](faults/np-xm4/) | structural | polarity | medium | 1 | 2 | — | `xm4:pfet->nfet` |
| [`np-xm5`](faults/np-xm5/) | structural | polarity | easy | 1 | 3 | — | `xm5:pfet->nfet` |
| [`np-xm6`](faults/np-xm6/) | structural | polarity | easy | 1 | 3 | — | `xm6:pfet->nfet` |
| [`np-xm7`](faults/np-xm7/) | structural | polarity | medium | 1 | 2 | — | `xm7:pfet->nfet` |
| [`np-xm8`](faults/np-xm8/) | structural | polarity | easy | 1 | 3 | — | `xm8:pfet->nfet` |
| [`np-xm9`](faults/np-xm9/) | structural | polarity | easy | 1 | 3 | — | `xm9:pfet->nfet` |
| [`po-hdr-fan_smc_pin_3-01`](faults/po-hdr-fan_smc_pin_3-01/) | connectivity | port_order | easy | 1 | 3 | — | `fan_smc_pin_3:header ports 0<->1 (gnda/vdda)` |
| [`po-hdr-fan_smc_pin_3-02`](faults/po-hdr-fan_smc_pin_3-02/) | connectivity | port_order | easy | 1 | 3 | — | `fan_smc_pin_3:header ports 0<->2 (gnda/vinn)` |
| [`po-hdr-fan_smc_pin_3-03`](faults/po-hdr-fan_smc_pin_3-03/) | connectivity | port_order | easy | 1 | 3 | — | `fan_smc_pin_3:header ports 0<->3 (gnda/vinp)` |
| [`po-hdr-fan_smc_pin_3-04`](faults/po-hdr-fan_smc_pin_3-04/) | connectivity | port_order | easy | 1 | 2 | — | `fan_smc_pin_3:header ports 0<->4 (gnda/vout)` |
| [`po-hdr-fan_smc_pin_3-12`](faults/po-hdr-fan_smc_pin_3-12/) | connectivity | port_order | easy | 1 | 3 | — | `fan_smc_pin_3:header ports 1<->2 (vdda/vinn)` |
| [`po-hdr-fan_smc_pin_3-13`](faults/po-hdr-fan_smc_pin_3-13/) | connectivity | port_order | easy | 1 | 3 | — | `fan_smc_pin_3:header ports 1<->3 (vdda/vinp)` |
| [`po-hdr-fan_smc_pin_3-14`](faults/po-hdr-fan_smc_pin_3-14/) | connectivity | port_order | easy | 1 | 3 | — | `fan_smc_pin_3:header ports 1<->4 (vdda/vout)` |
| [`po-hdr-fan_smc_pin_3-23`](faults/po-hdr-fan_smc_pin_3-23/) | connectivity | port_order | easy | 1 | 3 | — | `fan_smc_pin_3:header ports 2<->3 (vinn/vinp)` |
| [`po-hdr-fan_smc_pin_3-24`](faults/po-hdr-fan_smc_pin_3-24/) | connectivity | port_order | easy | 1 | 3 | — | `fan_smc_pin_3:header ports 2<->4 (vinn/vout)` |
| [`rb4-struct-remove-diode-load`](faults/rb4-struct-remove-diode-load/) | structural | rule_based | easy | 1 | 3 | 9 | `xm5:removed` |
| [`vs-decade_down-T_11_1_M_gmf2_PMOS`](faults/vs-decade_down-T_11_1_M_gmf2_PMOS/) | parameter | value_shape | hard | 1 | 1 | — | `MOSFET_11_1_M_gmf2_PMOS x0.1` |
| [`vs-decade_up-ET_10_1_L_gm2_PMOS`](faults/vs-decade_up-ET_10_1_L_gm2_PMOS/) | parameter | value_shape | easy | 1 | 3 | — | `MOSFET_10_1_L_gm2_PMOS x10.0` |
| [`vs-decade_up-ET_23_1_L_gm3_NMOS`](faults/vs-decade_up-ET_23_1_L_gm3_NMOS/) | parameter | value_shape | medium | 1 | 3 | — | `MOSFET_23_1_L_gm3_NMOS x10.0` |
| [`vs-decade_up-T_11_1_L_gmf2_PMOS`](faults/vs-decade_up-T_11_1_L_gmf2_PMOS/) | parameter | value_shape | hard | 1 | 1 | — | `MOSFET_11_1_L_gmf2_PMOS x10.0` |
| [`vs-decade_up-T_11_1_M_gmf2_PMOS`](faults/vs-decade_up-T_11_1_M_gmf2_PMOS/) | parameter | value_shape | medium | 1 | 2 | — | `MOSFET_11_1_M_gmf2_PMOS x10.0` |
| [`vs-decade_up-T_11_1_W_gmf2_PMOS`](faults/vs-decade_up-T_11_1_W_gmf2_PMOS/) | parameter | value_shape | medium | 1 | 2 | — | `MOSFET_11_1_W_gmf2_PMOS x10.0` |
| [`wr-gate-xm11-VB3`](faults/wr-gate-xm11-VB3/) | connectivity | gate | medium | 1 | 2 | — | `xm11:gate->VB3` |
| [`wr-gate-xm19-VINN`](faults/wr-gate-xm19-VINN/) | connectivity | gate | hard | 1 | 1 | — | `xm19:gate->VINN` |
| [`wr-gate-xm22-net050`](faults/wr-gate-xm22-net050/) | connectivity | gate | easy | 1 | 3 | — | `xm22:gate->net050` |
| [`wr-gate-xm23-VOUTN`](faults/wr-gate-xm23-VOUTN/) | connectivity | gate | medium | 1 | 2 | — | `xm23:gate->VOUTN` |
| [`wr-rail-bulk-xm8-GNDA`](faults/wr-rail-bulk-xm8-GNDA/) | connectivity | rail | medium | 1 | 2 | — | `xm8:bulk->GNDA` |
| [`wr-rail-src-xm7-GNDA`](faults/wr-rail-src-xm7-GNDA/) | connectivity | rail | medium | 1 | 2 | — | `xm7:source->GNDA` |
| [`wr-short-xm13-VB3`](faults/wr-short-xm13-VB3/) | connectivity | short | medium | 1 | 2 | — | `xm13:drain->VB3` |
| [`wr-short-xm19-VB3`](faults/wr-short-xm19-VB3/) | connectivity | short | easy | 1 | 3 | — | `xm19:drain->VB3` |
| [`wr-short-xm2-DM_2`](faults/wr-short-xm2-DM_2/) | connectivity | short | easy | 1 | 3 | — | `xm2:drain->DM_2` |
| [`wr-short-xm3-DM_2`](faults/wr-short-xm3-DM_2/) | connectivity | short | easy | 1 | 3 | — | `xm3:drain->DM_2` |
| [`wr-short-xm9-DM_1`](faults/wr-short-xm9-DM_1/) | connectivity | short | hard | 1 | 1 | — | `xm9:drain->DM_1` |

Each folder holds the patch, the exact diff, the broken file, and images of what changed
and what it did.
