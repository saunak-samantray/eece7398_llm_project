# df-Xra0

**Circuit** `ref_R1_bandgap` | **category** structural | **difficulty** medium | **made by** family | **faults in this instance** 1

## What is broken

**Connectivity — one terminal moved to a different net**

Target: `Xra0:res_high_po->res_xhigh_po` in `dut.spice`

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

```diff
- Xra0 q2x ra0 vdd sky130_fd_pr__res_high_po_1p41 w=1.41 l=7.8
+ Xra0 q2x ra0 vdd sky130_fd_pr__res_xhigh_po_1p41 w=1.41 l=7.8
```

## Why this breaks the circuit

**`Xra0`** is the first of the two resistors the base-emitter difference is dropped across. The edit itself: res_high_po_1p41 → res_xhigh_po_1p41. The device keeps its name, its connections and its size, but it is now the opposite polarity, so it no longer conducts the way the circuit needs it to: a branch of the RC network is open. The transfer function is set directly by these components, so removing one does not degrade the response — it replaces it with a different circuit's response.

Measured on this instance: `vref_V` came out 0.847775 where it has to land between 1.1 and 1.22; `iq_A` came out 1.30033e-05 where it has to land between 2e-05 and 8e-05.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: Xra0 | nets involved: res_xhigh_po

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `vref_V` | between 1.1 and 1.22 | 0.847775 | **FAILS** |
| `iq_A` | between 2e-05 and 8e-05 | 1.30033e-05 | **FAILS** |

Fails **2 of 2** visible specs at nominal: `vref_V`, `iq_A`.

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

Reference SHA-256 `33c32bf49e430d49…` → faulty `e0ea41922981b454…`. `verify.py` at the top of this release re-applies the patch and checks both.
