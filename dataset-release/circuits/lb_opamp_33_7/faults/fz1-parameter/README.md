# fz1-parameter

**Circuit** `lb_opamp_33_7` | **category** parameter | **difficulty** medium | **made by** fuzzed | **faults in this instance** 1

## What is broken

**Parameter — device sizing scaled**

Target: `param_wNormalTransistorNmos11 x0.1` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wNormalTransistorNmos11=107.22
+ .param param_wNormalTransistorNmos11=10.72
```

## What it does to the circuit

Devices touched: XNormalTransistorNmos11

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 38.232 | 42.7148 | ok |
| `ugf_Hz` | > 2.11223e+07 | 8.05408e+06 | **FAILS** |
| `pm_deg` | > 54.007 | 48.5824 | **FAILS** |
| `swing_V` | > 0.723 | 0.917399 | ok |

Fails **2 of 4** visible specs at nominal: `ugf_Hz`, `pm_deg`.

Across the nine supply/temperature points it fails at **9 of 9** — it fails everywhere.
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
| `faulty_params.cir` | the broken file as the agent receives it |

Reference SHA-256 `339188714a959a53…` → faulty `75f58ef018746ed4…`. `verify.py` at the top of this release re-applies the patch and checks both.
