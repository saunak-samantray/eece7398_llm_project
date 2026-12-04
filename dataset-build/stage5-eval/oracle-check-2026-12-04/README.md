# Oracle check, 4 December 2026 — task 8

Run on Saunak's host, which has ngspice and both model sets. Procedure:
`docs/harness-fixes/ORACLE-CHECK.md` on the `jingshu/harness-fixes` branch.

**No model calls.** Everything here is simulation and deterministic scripted agents, so none of
it consumed account usage.

---

## What was tested, exactly

| | |
|---|---|
| commit actually run | `0efdc48e21562ff391f6b29943a2bb0124a51163` |
| which is GitHub's computed merge of | `d06dc5e` (main) + `16cd763` (`jingshu/harness-fixes`, PR #3) |
| main at the time of writing | `5a8f2fd` |

**`main` does not contain this code.** PR #3 was still open when this ran. These results describe
the merged tree, not `main`.

`main` has moved two commits ahead of the base that was tested (`3c437f7`, `5a8f2fd`). Both touch
only `audit/*.md`, so the *code and data* under test are identical to what merging PR #3 into
today's `main` would produce. Verified with `git diff --name-only d06dc5e..5a8f2fd`.

Environment: ngspice 45.2, Python 3.12.3, NumPy 1.26.4, pinned open_pdks SKY130A, LOADBench
reduced models.

---

## Result

| cohort | tasks | perfect repairer | do-nothing | acceptance |
|---|---:|---:|---:|---|
| subtle | 29 | **29 / 29** | 0 / 29 | 58/58 rows accepted |
| blatant3 | 16 | **16 / 16** | 0 / 16 | 32/32 rows accepted |
| **total** | **45** | **45 / 45** | **0 / 45** | **90/90** |

Zero unexpected outcomes. Zero infrastructure errors.

The counts were recomputed from `results.json.jsonl` independently of the checker's own
`Accepted` line, and agree with it.

### The fix works

The defect: on three circuits the agent-facing wrapper asked the evaluator for a measurement key
the evaluator never emitted, so conditions B and C returned nothing. `subtle/broker/` holds the
rendered feedback from the broker smoke test. On `lb_opamp_47_9`, which was the broken one:

```
[call 1/5] candidate 0 (c18b3af0…) nominal 1.89 V, 27 °C
ngspice status: completed
metric                  value                     target    deviation  result
gain_dB      59.54260983651572                    > 47.82       +24.5% PASS
ugf_Hz       99530066.88564073              > 2.90349e+08       -65.7% FAIL
pm_deg       75.06281365522331                   > 47.053       +59.5% PASS
swing_V             0.7752081                    > 0.375      +106.7% PASS
```

Both B and C report the same four values at the same point; C adds targets, deviations and
verdicts. The `ugf_Hz` failure is the injected fault, found by measurement.

### The voltage change did not invalidate any fault

The fix moves the feedback point on three circuits from 1.8 V to 1.89 V. 59 of the dataset's 153
instances live on those circuits and were originally retained by simulating at the old point, so
each had to be re-checked. For the 45 held-out instances covered here, the do-nothing agent —
which submits the faulty netlist untouched — fails every one. The damage is still damage at the
new point.

---

## Flag for the team

**`filter_F2_tow_thomas` passes its own hidden output-offset check by about one percent.**

Measured 0.019755 V against a limit of 0.02 V, identically on all 14 of its instances. The
checker prints it as a positive margin, and the procedure says to flag a reference close to a
boundary.

Why it matters: a repair that is electrically correct but not byte-identical to the reference
could cross 0.02 and be recorded as a failure. That is the same shape as the defect that made
`lb_opamp_47_9` unpassable for weeks.

The stated derivation rule is the reference's own worst value relaxed by a factor of two. Doubling
0.019755 gives 0.0395, not 0.02, so this limit does not appear to come from that rule. Worth
someone checking where 0.02 came from.

This figure is **reported from the checker's output, not independently measured here.** An attempt
to confirm it separately read the wrong source and was abandoned rather than guessed at.

---

## Deviations from the written procedure

1. **Eight gradings at once, not one.** `--workers 8 --grade-workers 8` instead of `--workers 2
   --grade-workers 1`. The oracle and no-op agents are deterministic and the grader re-simulates a
   clean copy, so concurrency cannot change a verdict — but it is a departure, and a reviewer
   should know the run was not byte-for-byte the specified one.
2. **45 of the 97 catalogued tasks.** The `original` cohort (52 held-out instances) is dominated by
   `fan_smc` at roughly 46 minutes per grading, about 19 hours of simulation. The 45 here cover
   every circuit in the restarted subtlety experiment. The remaining 52 are still owed.
3. **Catalog and acceptance logs were regenerated after the fact.** The first pass sent them to the
   terminal instead of to a file. They were re-run against the same stored results — the acceptance
   step reads the result file and does not re-simulate — and reproduce the same totals.

## Not covered

- The `original` 52-task cohort, including every `fan_smc` and `bias_B1` instance.
- The optional masking/sabotage edit controls.
- The CLI and deployment acceptance, which needs an approved model configuration.
- Any live agent run. Nothing here proves the model actually uses the restored feedback; that
  needs a small paid pilot before committing to the full experiment.

## Reading the paths in the logs

The logs reference `/home/saunak/Coursework/EECE7398/pr3-oracle-check/…`, a throwaway git
worktree that no longer exists. The paths are left unedited rather than rewritten, because an
edited log is not evidence.
