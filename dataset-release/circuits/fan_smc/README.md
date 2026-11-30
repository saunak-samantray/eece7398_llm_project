# fan_smc

**Family** multi stage opamp | **split** held_out | **PDK** pinned SKY130 open_pdks 54435919 | **simulator** ngspice 45.2

## Where this circuit comes from

| | |
|---|---|
| dataset | Open-Source Analog Circuit Sizing Benchmark Suite |
| upstream | CODA-Team/AnalogGym |
| licence | BSD-3-Clause |
| suite_revision | e8308aa273c1a6737a5dee89178c4d48270ff87e |

## What it is

A multi-stage amplifier with split-capacitor Miller compensation. More gain stages buy more gain but add poles, so the compensation network is doing more work than in a two-stage design and is correspondingly easier to break. This circuit instantiates `fan_smc_pin_3` as a block; a fault inside that block is literally the same netlist as the standalone op-amp task, which is why the two are pinned to the same side of the development/held-out split.

## Topology

![topology](images/topology.svg)

Rendered from `reference/dut.spice`: **26 devices** across **18 nets**, with ports `gnda`, `vdda`, `vinn`, `vinp`, `vout`.
Boxes are devices, ellipses are nets, edge labels are terminal roles. Supply nets are
pinned to the top of the drawing and ground to the bottom. This is a connectivity graph
drawn from the netlist, not a hand-drawn schematic — the project has no schematic source.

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

**7 retained** out of 11 candidates generated.

| instance | category | made by | difficulty | faults | fails | of 9 points | target |
|---|---|---|---|---|---|---|---|
| [`cb2-combined`](faults/cb2-combined/) | combined | combined | easy | 2 | 3 | 9 | `xm15:bulk->VOUT; xm10:removed` |
| [`fz1-structural`](faults/fz1-structural/) | structural | fuzzed | hard | 1 | 1 | 9 | `C0:removed` |
| [`fz2-structural`](faults/fz2-structural/) | structural | fuzzed | easy | 1 | 3 | 9 | `xm19:removed` |
| [`fz4-structural`](faults/fz4-structural/) | structural | fuzzed | easy | 1 | 3 | 9 | `xm10:removed` |
| [`fz5-parameter`](faults/fz5-parameter/) | parameter | fuzzed | easy | 1 | 3 | 9 | `MOSFET_0_8_L_BIASCM_PMOS x10.0` |
| [`fz6-connectivity`](faults/fz6-connectivity/) | connectivity | fuzzed | easy | 1 | 3 | 9 | `xm15:bulk->VOUT` |
| [`rb4-struct-remove-diode-load`](faults/rb4-struct-remove-diode-load/) | structural | rule_based | easy | 1 | 3 | 9 | `xm5:removed` |

Each folder holds the patch, the exact diff, the broken file, and images of what changed
and what it did.
