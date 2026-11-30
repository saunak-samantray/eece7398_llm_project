# fz6-connectivity

**Circuit** `fan_smc` | **category** connectivity | **difficulty** easy | **made by** fuzzed | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `xm15:bulk->VOUT` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- xm15 VOUTN VB3 DM_2 GNDA sky130_fd_pr__nfet_01v8 l='MOSFET_17_7_L_BIASCM_NMOS' w='MOSFET_17_7_W_BIASCM_NMOS*1' m='MOSFET_17_7_M_BIASCM_NMOS*4'
+ xm15 VOUTN VB3 DM_2 VOUT sky130_fd_pr__nfet_01v8 l='MOSFET_17_7_L_BIASCM_NMOS' w='MOSFET_17_7_W_BIASCM_NMOS*1' m='MOSFET_17_7_M_BIASCM_NMOS*4'
```

## What it does to the circuit

Devices touched: xm15 | nets involved: GNDA, VOUT

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 57.976 | -53.4604 | **FAILS** |
| `ugf_Hz` | > 1.26298e+06 | — | **FAILS** |
| `pm_deg` | > 68.315 | — | **FAILS** |

Fails **3 of 3** visible specs at nominal: `gain_dB`, `ugf_Hz`, `pm_deg`.

Across the nine supply/temperature points it fails at **9 of 9** — it fails everywhere.
![grid](images/grid.png)

## Images

![faulty netlist](images/fault.svg)

The changed device is outlined in red; nets it touches are orange. Rendered from the faulty netlist, not a drawn schematic.

![effect](images/effect.png)

## Files

| file | what it is |
|---|---|
| `patch.json` | the reversible patch, with SHA-256 of the netlist before and after |
| `change.diff` | the exact lines removed and added |
| `faulty_dut.spice` | the broken file as the agent receives it |

Reference SHA-256 `1d1558e1cbbc003d…` → faulty `8b9fce37247403aa…`. `verify.py` at the top of this release re-applies the patch and checks both.
