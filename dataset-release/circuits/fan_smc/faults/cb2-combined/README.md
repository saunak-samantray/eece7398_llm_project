# cb2-combined

**Circuit** `fan_smc` | **category** combined | **difficulty** easy | **made by** combined | **faults in this instance** 2

## What is broken

**Step 1: Connectivity — one terminal moved to a different net**

Target: `xm15:bulk->VOUT` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- xm15 VOUTN VB3 DM_2 GNDA sky130_fd_pr__nfet_01v8 l='MOSFET_17_7_L_BIASCM_NMOS' w='MOSFET_17_7_W_BIASCM_NMOS*1' m='MOSFET_17_7_M_BIASCM_NMOS*4'
+ xm15 VOUTN VB3 DM_2 VOUT sky130_fd_pr__nfet_01v8 l='MOSFET_17_7_L_BIASCM_NMOS' w='MOSFET_17_7_W_BIASCM_NMOS*1' m='MOSFET_17_7_M_BIASCM_NMOS*4'
```

**Step 2: Structural — device deleted**

Target: `xm10:removed` in `dut.spice`

A device card is commented out. The device is gone: its bias path, its load, or its compensation disappears with it. Commenting rather than deleting keeps the change a single-line edit, which is what makes it exactly reversible.

```diff
- xm7 net049 net013 VDDA VDDA sky130_fd_pr__pfet_01v8 l='MOSFET_0_8_L_BIASCM_PMOS' w='MOSFET_0_8_W_BIASCM_PMOS*1' m='MOSFET_0_8_M_BIASCM_PMOS'
xm10 net043 net050 VDDA VDDA sky130_fd_pr__pfet_01v8 l='MOSFET_10_1_L_gm2_PMOS' w='MOSFET_10_1_W_gm2_PMOS*1' m='MOSFET_10_1_M_gm2_PMOS'
+ xm7 net049 net013 VDDA VDDA sky130_fd_pr__pfet_01v8 l='MOSFET_0_8_L_BIASCM_PMOS' w='MOSFET_0_8_W_BIASCM_PMOS*1' m='MOSFET_0_8_M_BIASCM_PMOS'
```

The two edits are applied **in this order**, and step 2 was generated against the netlist step 1 had already changed, so the pair is a real sequence rather than two independent edits. Reversal replays them backwards.

## Why this breaks the circuit

**`xm15`** is the NMOS cascode lifting the `in1` side of the input pair up to `VOUTN`. The edit itself: bulk moved from `GNDA` to `VOUT`. Only the body terminal moved. Nothing in the signal path is disconnected, which is what makes this one hard to spot by reading the netlist: the device still conducts, but its threshold now follows whatever that net does, and if the net sits at the wrong potential the body junction can forward-bias. The effect is a shift rather than a break — the stacked device's drive changes, which moves both the output resistance it contributes and the headroom it consumes.

**`xm10`** is the PMOS that carries `net050` into the second stage at `net043`. The device is gone from the netlist entirely, so the second stage has no device driving the output. The first stage still works and its output node still moves, but nothing is turning that movement into output current.

Those two edits are applied in order, and everything measured below is of the pair together. This page does not claim which of the two is responsible for which part of the shortfall — the dataset measured the combination, not the halves.

Measured on this instance: `gain_dB` came out -13.8215 where it needs to be above 57.976. It also produced no number at all for `ugf_Hz`, `pm_deg` — the measurement the evaluator makes does not exist on this circuit any more, which is a harder failure than being out of band. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: xm10, xm15 | nets involved: GNDA, VOUT

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 57.976 | -13.8215 | **FAILS** |
| `ugf_Hz` | > 1.26298e+06 | — | **FAILS** |
| `pm_deg` | > 68.315 | — | **FAILS** |

Fails **3 of 3** visible specs at nominal: `gain_dB`, `ugf_Hz`, `pm_deg`.

Across the 9 supply/temperature points it fails at **9 of 9** — it fails everywhere.
![grid](images/grid.png)

## Images

![schematic with the fault marked](images/schematic.svg)

The same schematic as the circuit page, redrawn from the **faulty** netlist. Red is what
changed; a deleted device is left in place in grey and dashed with a ✗ so the gap is
visible. A moved terminal shows the net it is on now, with the net it left beneath it.
Nothing here is drawn from the patch text — the image is built by diffing the faulty
netlist against the reference, and the build fails if that diff disagrees with the
targets recorded for this instance.

![faulty netlist](images/fault.svg)

The changed device is outlined in red; nets it touches are orange. Rendered from the faulty netlist, not a drawn schematic.

![effect](images/effect.png)

## Files

| file | what it is |
|---|---|
| `patch.json` | the reversible patch, with SHA-256 of the netlist before and after |
| `change.diff` | the exact lines removed and added |
| `faulty_dut.spice` | the broken file as the agent receives it |

Reference SHA-256 `1d1558e1cbbc003d…` → faulty `d33ec5e2eaa9713b…`. `verify.py` at the top of this release re-applies the patch and checks both.
