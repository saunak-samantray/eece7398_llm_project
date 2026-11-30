# rb1-param-input-width

**Circuit** `lb_opamp_43_9` | **category** parameter | **difficulty** medium | **made by** rule_based | **faults in this instance** 1

## What is broken

**Parameter — device sizing scaled**

Target: `param_wNormalTransistorPmos17 x0.05` in `params.cir`

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

```diff
- .param param_wNormalTransistorPmos17=194.96
+ .param param_wNormalTransistorPmos17=9.75
```

## Why this breaks the circuit

**`XNormalTransistorPmos17`** is the `in1` half of the PMOS differential pair. The edit itself: param_wNormalTransistorPmos17 194.96 → 9.75. No connection changed; only a number did. The pair's transconductance changes. In these netlists the two input devices are sized by the same parameter, so the pair usually stays matched and what moves is gain and bandwidth rather than offset — the circuit page lists which devices share a size.

Measured on this instance: `gain_dB` came out 44.5161 where it needs to be above 75.106; `ugf_Hz` came out 6.69945e+06 where it needs to be above 1.47529e+07. It fails at **7 of the 9** supply/temperature points, so a check at the nominal point alone would sometimes be measuring a circuit that passes.

*The paragraphs above are the general consequence of that kind of edit on a device with that job, so they hold for every instance that combines the two. The numbers are this instance's own measurements. Nothing between the two is asserted.*

## What it does to the circuit

Devices touched: XNormalTransistorPmos17

| spec | requirement | measured (nominal) | verdict |
|---|---|---|---|
| `gain_dB` | > 75.106 | 44.5161 | **FAILS** |
| `ugf_Hz` | > 1.47529e+07 | 6.69945e+06 | **FAILS** |
| `pm_deg` | > 50.283 | 60.9862 | ok |
| `swing_V` | > 0.734 | 1.23651 | ok |

Fails **2 of 4** visible specs at nominal: `gain_dB`, `ugf_Hz`.

Across the nine supply/temperature points it fails at **7 of 9** — so a check at nominal alone would not see it at every corner.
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

Reference SHA-256 `1e95320eb897f246…` → faulty `e831bf667c26db96…`. `verify.py` at the top of this release re-applies the patch and checks both.
