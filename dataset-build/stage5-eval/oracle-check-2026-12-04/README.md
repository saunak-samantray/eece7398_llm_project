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
| main at the time of writing | `39cfbfa` |

**`main` does not contain this code.** PR #3 was still open when this ran. These results describe
the merged tree, not `main`.

`main` has moved five commits ahead of the base that was tested. All five touch only Markdown,
LaTeX, slide HTML and the evidence files in this folder — no harness code, no circuit, no instance
data — so the *code and data* under test are identical to what merging PR #3 into today's `main`
would produce. Verified with `git diff --name-only d06dc5e..39cfbfa`.

Environment: ngspice 45.2, Python 3.12.3, NumPy 1.26.4, pinned open_pdks SKY130A, LOADBench
reduced models.

---

## Result

| cohort | tasks | perfect repairer | do-nothing | acceptance |
|---|---:|---:|---:|---|
| subtle | 29 | **29 / 29** | 0 / 29 | 58/58 rows accepted |
| blatant3 | 16 | **16 / 16** | 0 / 16 | 32/32 rows accepted |
| original | 52 | **52 / 52** | 0 / 52 | 104/104 rows accepted |
| **total** | **97** | **97 / 97** | **0 / 97** | **194/194** |

The `original` cohort is the 52 held-out instances used in trial 1, added overnight on 4 December
(01:37–03:45, about 2 h 8 min, 12 gradings at once). It covers all six held-out circuits —
`lb_opamp_47_9` 11, `lb_opamp_43_9` 11, `filter_F2_tow_thomas` 10, `bias_B1_beta_multiplier` 8,
`fan_smc` 7, `ref_R1_bandgap` 5 — and it is the cohort the earlier passes could not reach.
Evidence in `original/`.

**The circuit that was unpassable now passes.** On `lb_opamp_47_9` the perfect repairer verifies
11 of 11. Its supply-current check reads 0.00920212 A against the recalibrated 0.0184 A limit, so
the 9.2 mA figure quoted in the report is confirmed against a live grading rather than carried
forward from an earlier note.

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

## Retracted: the `filter_F2` margin flag was my error

An earlier version of this file flagged the Tow-Thomas filter as passing its own hidden
output-offset check by about 1%, and called it the same shape as the defect that made
`lb_opamp_47_9` unpassable. **Both halves were wrong.** It is retracted here rather than deleted.

| | |
|---|---|
| what I claimed | measured 0.019755 V against a 0.02 V limit, ~1% margin |
| what it actually measures | **0.000245 V** against 0.02 V — it clears by a factor of **80** |
| where the number came from | 0.019755 is the *margin* the acceptance log prints, not the value. I read the summary and never opened the measurement under it. |

The second half was wrong too. I wrote that the 0.02 limit does not follow the stated derivation
rule. It follows a stated rule I had not read: `hidden_tests.FLOOR` sets an absolute 20 mV floor
for `vo_dc_offset_V`, with the reasoning written beside it —

> A multiplicative margin is meaningless for a quantity whose ideal value is zero: twice
> almost-nothing is still almost-nothing, and the check becomes a hair trigger that a sound repair
> can trip.

Doubling this reference's 0.000245 V would give a 0.49 mV limit. 20 mV is about 1% of a 1.8 V
rail — which is, almost certainly, where my "1%" came from.

Confirmed by reading `hidden_detail` directly out of `original/results.json` and by re-running
`calibrate_hidden.py`, which prints `filter_F2_tow_thomas  vo_dc_offset_V  worst=0.000245 -> < 0.02`.

**What is left of it, much smaller:** this check is *lenient*, not tight. A reference that clears
its limit eighty-fold is unlikely to catch any repair the visible specifications do not already
reject. That is disclosed in `report/disclosures.tex` and needs no action.

## Deviations from the written procedure

1. **Many gradings at once, not one.** `--workers 8 --grade-workers 8` for the first two cohorts
   and `--workers 12 --grade-workers 12` for `original`, instead of `--workers 2
   --grade-workers 1`. The oracle and no-op agents are deterministic and the grader re-simulates a
   clean copy, so concurrency cannot change a verdict — but it is a departure, and a reviewer
   should know the run was not byte-for-byte the specified one.
2. ~~**45 of the 97 catalogued tasks.**~~ **Closed 4 December: all 97 are now covered.** The
   `original` cohort was deferred because `fan_smc` grades slowly; run at 12 workers it finished in
   about two hours rather than the 19 estimated serially.
3. **Catalog and acceptance logs were regenerated after the fact.** The first pass sent them to the
   terminal instead of to a file. They were re-run against the same stored results — the acceptance
   step reads the result file and does not re-simulate — and reproduce the same totals.

## Not covered

- The optional masking/sabotage edit controls.
- The CLI and deployment acceptance, which needs an approved model configuration.
- Any live agent run. Nothing here proves the model actually uses the restored feedback; that
  needs a small paid pilot before committing to the full experiment.

## Reading the paths in the logs

The logs reference `/home/saunak/Coursework/EECE7398/pr3-oracle-check/…`, a throwaway git
worktree checked out detached at `0efdc48`. It is not part of the repository and can be removed
with `git worktree remove`. The paths are left unedited rather than rewritten, because an edited
log is not evidence.
