# Remove the development / held-out split — agreed 2026-12-06, do it after trial 2 finishes

**Decision:** there is one dataset of 780 fault instances. The development / held-out
division is not a property of the released dataset and must stop being reported as one.

**Not done yet, on purpose.** `task_ctx.py` reads `spec['split']` at runtime and the trial-2
chain imports it fresh for every circuit. Editing it while 190 runs are queued risks the
night's work to tidy a counter. Do this once `trial2-p3-lb_opamp_8_7` is finished.

## The state as of 2026-12-06

Already true:

- No fault instance carries a split. 0 of 780 in `dataset-release/dataset.json`.
- `TRIAL2-HANDOFF.md` already says the split is gone.

Still claiming otherwise:

| where | what it says |
|---|---|
| `dataset-release/dataset.json` | `totals.by_split` = 505 held out / 275 development, plus `families_development` and `families_held_out` |
| 10 × `dataset-release/circuits/*/reference/spec.json` | each circuit labelled `"split": "held_out"` or `"development"` |
| `report/main.tex` | 8 places, including `\nDev` / `\nHeld` macros and a results table keyed on the split |

## The thing that actually bites

```
runner.py:392   ap.add_argument('--split', default='development', ...)
```

The default is **`development`, not `all`**, and today that resolves to **4 circuits out of
10**. Anyone who forgets `--split all` silently runs 40 % of the dataset and gets a number
that looks fine. This is the one item that is a live hazard rather than stale prose.

## What to change

1. **`runner.py`** — make `all` the default, or drop `--split` entirely and always use every
   circuit. Nothing in trial 2 wants a subset.
2. **`dataset-release/dataset.json`** — drop `totals.by_split`, `families_development` and
   `families_held_out`. Keep `families` as one list.
3. **`report/main.tex`** — rewrite the eight places. `\nDev` and `\nHeld` come from
   `numbers.tex` via `refresh.py`, so that generator changes too.
4. **`freeze.py:75,81`** — stop emitting the split counters, so a rebuild does not put them
   back.

## What to keep, and say plainly once

`dataset-build/stage4-faults/circuits.py` assigns a split to each of the 10 circuits, and the
stage-4 generators carry it into task metadata. **Leave that.** It is true history: the
circuits really were assigned at design level while the benchmark was being built. Delete it
and the build record stops matching what happened.

Say it once, in the report: the assignment was part of construction, it was not carried into
the released dataset, and results are reported over all 780 instances.

## How to know it is done

- `grep -rn "held_out\|held-out" dataset-release report` returns nothing outside a single
  historical note.
- `python3 runner.py --help` shows no way to run a subset by accident.
- `audit/verify_dataset.py` passes.
