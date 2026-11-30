# fz1-parameter

**Circuit** `filter_F2_tow_thomas` | **category** parameter | **difficulty** easy | **made by** fuzzed | **faults in this instance** 1

## What is broken

**Parameter — device sizing scaled**

Target: `param_wNormalTransistorNmos11 x0.1` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wNormalTransistorNmos11=203.46
+ .param param_wNormalTransistorNmos11=20.35
```

## Why this breaks the circuit

**`XNormalTransistorNmos11`** is the current sink under `FirstStageYsourceGCC2`, the folded node on the `in2` side. The edit itself: param_wNormalTransistorNmos11 203.46 → 20.35. No connection changed; only a number did. The current pulled out of the folded node changes, so the balance between what the input pair delivers and what the sink removes is off, and the stage's quiescent point moves.

Measured on this instance: `peak_gain_dB` came out -19.1443 where it has to land between 5 and 7; `f0_Hz` came out 92611.9 where it has to land between 47500 and 52500; `q` came out 0.291301 where it has to land between 4 and 6; `lp_dc_gain_dB` came out -32.3388 where it has to land between -9 and -7. It fails at **all 9** supply/temperature points.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: (a sizing parameter, no topology change)

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `peak_gain_dB` | between 5 and 7 | -19.1443 | **FAILS** |
| `f0_Hz` | between 47500 and 52500 | 92611.9 | **FAILS** |
| `q` | between 4 and 6 | 0.291301 | **FAILS** |
| `lp_dc_gain_dB` | between -9 and -7 | -32.3388 | **FAILS** |

Fails **4 of 4** visible specs at nominal: `peak_gain_dB`, `f0_Hz`, `q`, `lp_dc_gain_dB`.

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

Reference SHA-256 `1e95320eb897f246…` → faulty `ae39cad5f0445dfd…`. `verify.py` at the top of this release re-applies the patch and checks both.
