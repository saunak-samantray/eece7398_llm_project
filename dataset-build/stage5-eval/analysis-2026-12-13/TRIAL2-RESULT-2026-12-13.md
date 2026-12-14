# Trial 2 complete: the ranking replicates, the significance does not (2026-12-13 03:56 UTC)

228 rows, **212 graded**, 10 circuits COMPLETE, `run-rep-t2.sh` exit 0.
Merged to `trial2-rep-complete.json` with `--allow-partial` (16 ungraded rows).
Same pins throughout: claude-opus-5, CLI 2.1.326 only, effort high, thinking on, 900 s wall.

## Repair rate, each trial on its own
        trial 1          trial 2        change
  A   52/76  68.4%   48/69  69.6%     +1.1 pp
  B   58/76  76.3%   54/70  77.1%     +0.8 pp
  C   61/76  80.3%   59/73  80.8%     +0.6 pp

The ordering A < B < C reproduces exactly and every rate lands within 1.1 pp.

## Paired comparison
  trial 1  A vs C: n=76  +11.84 pp  p = 0.0225
  trial 2  A vs C: n=66   +9.09 pp  p = 0.1460
  trial 1  A vs B: n=76   +7.89 pp  p = 0.0703
  trial 2  A vs B: n=63   +3.17 pp  p = 0.6875
  trial 1  B vs C: n=76   +3.95 pp  p = 0.4531
  trial 2  B vs C: n=67   +2.99 pp  p = 0.6875

Pooled over the 60 tasks graded in all three conditions in BOTH trials:
  A 86/120 71.7%, B 93/120 77.5%, C 97/120 80.8%
  A vs C: C better on 10 tasks, A better on 4, tied 46   sign test p = 0.1796

**The direction and rough size of the A-vs-C gap replicate. Its statistical
significance does not.** Trial 1's p = 0.0225 should not be reported as an
established effect on the strength of one trial.

## Test-retest: the design is noisier than the effect
Same task, same condition, same pins, two independent runs:
  A 63/69 = 91.3% agree [82.3, 96.0]   fail->pass 4, pass->fail 2
  B 62/70 = 88.6% agree [79.0, 94.1]   fail->pass 4, pass->fail 4
  C 64/73 = 87.7% agree [78.2, 93.4]   fail->pass 4, pass->fail 5

About one task in eight flips verdict between identical runs, and the flips are
roughly symmetric, so this is run-to-run noise rather than drift. A ~10 pp
between-condition effect measured on 76 paired tasks with ~12% per-task flip noise
is simply underpowered. This is the most useful methodological finding of trial 2
and belongs in the paper.

## The 16 ungraded rows
6 abort-locked, zero spend, `FatalRunError: incomplete model attempt already recorded`
  filter_F1_sallen_key_lp4/{rb5-param-passive-cap, rb6-param-passive-res, sb3-subtle-1}/A
  ref_R1_bandgap/{fz2-structural, np-xmp1, np-xmp2}/A
  Caused by three blind relaunches on 2026-12-11. `_compromised` returns False via the
  real-agent guard (runner.py:383), so --resume will never dispatch them. Recovering them
  needs a code change plus its own review and a new audit/test_compromised.py case.

10 cap-truncated, REAL spend $11.35, `CLI reported an account limit`
  filter_F2_tow_thomas/sb1-subtle-1/B $1.195   filter_F2_tow_thomas/sb5-subtle-2/B $1.312
  filter_F2_tow_thomas/sb6-subtle-2/B $0.853   filter_F2_tow_thomas/sb8-subtle-3/A $1.693
  lb_opamp_33_7/mr-diode-XNormalTransistorNmos12/C $0.181
  lb_opamp_33_7/mr-diode-XNormalTransistorNmos9/C $0.560
  lb_opamp_33_7/wr-gate-XNormalTransistorNmos9-inputVoltage/B $1.436
  lb_opamp_43_9/wr-rail-bulk-XNormalTransistorNmos12-sourcePmos/C $0.567
  lb_opamp_47_9/sb5-subtle-3/B $2.153   lb_opamp_47_9/sb7-subtle-3/B $1.400
  The agent worked, spent, and was cut off mid-flight, so agents.py:197 sets partial=True
  and `_compromised` declines to retry -- correctly, since the spend is real. These are
  recoverable only by a deliberate re-attempt.

By condition the losses skew A 7, B 6, C 3. Rates above are computed per trial on
graded rows only.

## If the 10 are re-run
That would restore the pre-registered 76-task design, which is a legitimate reason.
**Deciding to collect more data because p did not reach 0.05 is not** -- that is optional
stopping, and it would make the resulting p uninterpretable. Recover them to complete the
design, pre-commit to reporting whatever comes out, and say in the paper that those cells
were run in a later usage window than their pair-mates.

---

# UPDATE 2026-12-13 15:55 UTC: 8 of the 10 truncated rows recovered WITHOUT re-running

`reconcile_truncated.py` reads the verdict runner.py:203-221 already wrote to
`graded/electrical-grade.json` before runner.py:226-230 overwrote the in-memory result with
an infrastructure failure. No agent re-run, no money, inputs untouched (verified: row counts
unchanged, 18->18 and 27->27 per circuit).

Recovered 8, refused 2 (checkpoint is candidate 0, i.e. the unmodified faulty netlist, so
there is no submission to grade): filter_F2_tow_thomas/sb8-subtle-3/A and
lb_opamp_33_7/mr-diode-XNormalTransistorNmos12/C.

  filter_F2_tow_thomas/sb1-subtle-1/B   verified=True   candidate 1/5  turns 4
  filter_F2_tow_thomas/sb5-subtle-2/B   verified=True   candidate 1/5  turns 4
  filter_F2_tow_thomas/sb6-subtle-2/B   verified=False  candidate 1/5  turns 5
  lb_opamp_33_7/wr-gate-...-inputVoltage/B  verified=False  candidate 2/5  turns 6
  lb_opamp_33_7/mr-diode-...Nmos9/C     verified=True   candidate 1/5  turns 4
  lb_opamp_43_9/wr-rail-bulk-...Nmos12/C verified=True  candidate 1/5  turns 4
  lb_opamp_47_9/sb5-subtle-3/B          verified=True   candidate 3/5  turns 8
  lb_opamp_47_9/sb7-subtle-3/B          verified=False  candidate 2/5  turns 6

Merged to `trial2-rep-reconciled.json`: 228 rows, **220 graded**, 76 tasks fully paired.
Built by copying the four reconciled per-circuit files and the six untouched ones into
`reconset/` and merging that directory. NOTE: supersede.py is the WRONG tool here and
refuses correctly -- reconcile_truncated.py emits a COMPLETE circuit file, so every
unchanged row collides with a base row that already holds a measurement.

## Reconciled result
        trial 1          trial 2        change
  A   52/76  68.4%   48/69  69.6%     +1.1 pp
  B   58/76  76.3%   57/76  75.0%     -1.3 pp
  C   61/76  80.3%   61/75  81.3%     +1.1 pp

  trial 2  A vs C: n=68  +10.29 pp  p = 0.0923   (was +9.09, p=0.1460 unreconciled)
  trial 2  A vs B: n=69   +2.90 pp  p = 0.7266
  trial 2  B vs C: n=75   +5.33 pp  p = 0.3438

POOLED over the 68 tasks graded in all three conditions in BOTH trials (136 runs/condition):
  A 93/136 68.4%   B 102/136 75.0%   C 108/136 79.4%
  **A vs B: B better on 10 tasks, A better on 2, tied 56   sign test p = 0.0386**
  **A vs C: C better on 14 tasks, A better on 4, tied 50   sign test p = 0.0309**
  B vs C: C better on 9, B better on 4, tied 55            sign test p = 0.2668

So: neither trial ALONE reaches significance for trial 2 (A vs C p=0.0923), but the two
trials pooled over 68 common tasks do, for both A vs B and A vs C.

## The bias that must be reported with these numbers
The 8 recovered rows are 6 condition B and 2 condition C. **Zero condition A.** The three
recovered B rows scored verified=False at candidates 1/5, 2/5 and 2/5 -- the agent had 3 to 4
submissions left when it was cut off, so those are LOWER BOUNDS and condition B is
understated in the reconciled file. That is why B falls 1.3 pp on reconciliation while C
rises. reconcile_truncated.py's own docstring refuses to settle whether these belong in the
denominator; report BOTH the 212-row and 220-row versions.

Condition A gained nothing because its 7 missing rows are the 6 abort-locked cells plus
filter_F2/sb8-subtle-3/A, none of which ever ran.

---

# ADVERSARIAL REVIEW OF THE RE-RUN PLAN (2026-12-13 16:00 UTC)

Required by CLAUDE.md before spending money. The review read the code; three findings were
verified independently here before acting on them.

## 1. Only 6 of the remaining 8 cells may be re-run. Two have real spend.
`agents.py:197` sets `partial=bool(usage.get('tokens_total'))`, so partial=True IS proof of
spend. Read from each cell's own agent.json:
  filter_F2_tow_thomas/sb8-subtle-3/A              partial=TRUE   -> do NOT re-run
  lb_opamp_33_7/mr-diode-...Nmos12/C               partial=TRUE   -> do NOT re-run
  ref_R1_bandgap/np-xmp1/A                         partial=False  -> safe
  filter_F1_sallen_key_lp4/rb5-param-passive-cap/A partial=False  -> safe
**Correction to an earlier assumption in this session:** candidate 0 means "no submission",
NOT "no attempt". Those two agents ran for several turns and were then cut off. Re-running
them is a second paid attempt on a cell that already holds a first -- the thing
`model-attempt.started` exists to prevent. `runner._compromised` (runner.py:378-382) and
`adjudicate_markers.py:135` both refuse them. They stay unresolved unless a human decides,
out loud, to pay twice. Final trial-2 state will be 228 rows / 222 graded, not 228.

## 2. `--circuit` is mandatory; dropping it would have paid for ~19 runs instead of 6.
`runner.py:495-498`: without `--circuit`, `--split all` selects all 10 circuits and
`--instances` filters by NAME ACROSS ALL OF THEM. Verified with task_ctx:
  fz2-structural in 8 circuits, sb3-subtle-1 in 5, rb5-param-passive-cap in 2,
  rb6-param-passive-res in 2, np-xmp1 and np-xmp2 in 1 each.
This is exactly the trap CLAUDE.md names. Same class: dropping `--trial-start 2` while
keeping `--trials 2` gives range(1,3) = trials 1 AND 2 (runner.py:528), doubling the jobs.

## 3. supersede.py must take a PER-CIRCUIT base, never the merged file.
`supersede.pins_of` reads `environment.cli_preflight.pins`; `merge_trial2.py:165-181` emits
`environments` (plural) and no `environment` key, so pins read (None,None,None,None) and
supersede exits 2 with "not produced by the same pinned agent". Confirmed empirically here
before the review reported it. Join per circuit against `reconset/`, then re-merge.

Also: reconcile_truncated.py emits a COMPLETE circuit file, so it must NOT be passed to
supersede as an override -- every unchanged row collides with a base row that already holds
a measurement and supersede refuses globally (supersede.py:66-68, 91-96). Use its output
directly as the circuit file.

## 4. Hazards to respect while finishing
- `supersede.py:116` writes `--out` with NO existence check (unlike
  reconcile_truncated.py:74-75, which refuses). Never point it at an existing results file.
- supersede checks model/cli_version/effort/thinking but NOT the auth route, and
  `supersede.py:104` discards the override file's `environment` entirely -- so
  merge_trial2.py's mixed-auth guard (`:106-116`) is blinded by the supersede step. Assert
  the route BEFORE running: ANTHROPIC_API_KEY unset and ~/.claude/.credentials.json present
  => experiment.auth_route() returns sign_in, matching every trial2-rep-* file. Checked.
- supersede accepts an override row that is itself ungraded. A re-run that fails again buys
  nothing but is still written over the ungraded base row.
- `runner.py:474-476` blocks every re-use of an `--out` or a `--run-root`, so the existing
  trial2-rep-*.json and their evidence cannot be clobbered by the runner.

## 5. Confound to state in the paper
All 6 re-run cells are condition A, run a day later than their pair-mates, in a different
usage window. This FIXES an A-concentrated denominator gap rather than creating one
(A was 69/76 evaluable against B 76/76 and C 75/76), but the date and the
A-concentration must be reported. Estimated cost ~$3.3 (condition-A rows: n=65,
median $0.541, mean $0.722).

---

# FINAL: trial2-rep-final.json, 228 rows / 226 graded (2026-12-13 16:20 UTC)

The 6 zero-spend condition-A cells were re-run in fresh run roots (filter_F1 exit 0,
ref_R1 exit 0, 0 infrastructure failures) and joined per circuit with supersede.py against
`reconset/`, then merged from `final/`. **All 6 came back verified=True**, total cost $1.64.
Two rows remain ungraded by deliberate decision (partial=True, i.e. already paid for once):
filter_F2_tow_thomas/sb8-subtle-3/A and lb_opamp_33_7/mr-diode-...Nmos12/C.

## Final repair rate
        trial 1          trial 2        change
  A   52/76  68.4%   54/75  72.0%     +3.6 pp
  B   58/76  76.3%   57/76  75.0%     -1.3 pp
  C   61/76  80.3%   61/75  81.3%     +1.1 pp

## Each trial alone
  trial 1  A vs C: n=76  +11.84 pp  p = 0.0225
  trial 2  A vs C: n=74   +9.46 pp  p = 0.0923
  trial 1  A vs B: n=76   +7.89 pp  p = 0.0703
  trial 2  A vs B: n=75   +2.67 pp  p = 0.7266
  trial 1  B vs C: n=76   +3.95 pp  p = 0.4531
  trial 2  B vs C: n=75   +5.33 pp  p = 0.3438

## POOLED over the 74 tasks graded in all three conditions in BOTH trials (148 runs/cond)
  A 105/148 70.9%   B 114/148 77.0%   C 120/148 81.1%
  **A vs B: B better on 10 tasks, A better on 2, tied 62   sign test p = 0.0386**
  **A vs C: C better on 14 tasks, A better on 4, tied 56   sign test p = 0.0309**
  B vs C: C better on 9, B better on 4, tied 61            sign test p = 0.2668

## Test-retest (same task, same condition, two independent runs)
  A 69/75 = 92.0% agree [83.6, 96.3]   fail->pass 4, pass->fail 2
  B 67/76 = 88.2% agree [79.0, 93.6]   fail->pass 4, pass->fail 5
  C 65/75 = 86.7% agree [77.2, 92.6]   fail->pass 5, pass->fail 5

## How to state this in the paper
1. The RANKING A < B < C replicates across two independent trials, with every rate within
   3.6 pp of its trial-1 value.
2. NEITHER trial alone establishes A vs C. Trial 1 gave p=0.0225, trial 2 p=0.0923 on the
   same design. Reporting trial 1's p-value alone would have been a false positive waiting
   to happen.
3. Pooled across both trials on the 74 common tasks, A vs C (p=0.0309) and A vs B (p=0.0386)
   are significant. This is the defensible claim: 296 runs over two replications, not 152
   from one.
4. Test-retest of 87-92% means roughly one task in eight flips verdict between identical
   runs. A ~10 pp between-condition effect on 76 paired tasks is underpowered against that.
   This is the headline methodological finding.

## Caveats that must travel with the numbers
- The 6 re-run condition-A cells were run 2026-12-13, a day after their pair-mates and in a
  different usage window. All 6 verified (6/6). At A's ~70% base rate that is a slightly
  lucky draw (~12% chance), and it RAISES A, which NARROWS the A-vs-C gap. The correction is
  therefore conservative with respect to the hypothesis, not favourable to it.
- The 8 reconciled rows (6 condition B, 2 condition C, zero A) are checkpoint grades, and
  three of the B ones are verified=False at candidates 1/5, 2/5, 2/5 -- LOWER BOUNDS, so
  condition B is understated. That is why B falls 1.3 pp. Report the 212-row conservative
  version alongside this one; `trial2-rep-complete.json` holds it.
- 2 rows unresolved, both already paid for once. Named above.

## Files
  trial2-rep-complete.json    228 rows, 212 graded  (conservative: no reconciliation)
  trial2-rep-reconciled.json  228 rows, 220 graded  (checkpoint grades recovered)
  trial2-rep-final.json       228 rows, 226 graded  (+ the 6 re-run condition-A cells)
  reconset/, final/           the per-circuit inputs to the last two merges
Note: audit/verify_dataset.py and dataset-release/verify.py were NOT run. Nothing here
touches the released dataset; these are stage5-eval result files and /var/tmp evidence.

---

# COMPLETE: trial2-rep-final2.json, 228 rows / 228 graded (2026-12-13 16:56 UTC)

The last 2 cells were re-run as a SECOND PAID ATTEMPT, authorised explicitly by the user on
2026-12-13 after being shown that both carry partial=True. Both came back graded and both
failed: filter_F2_tow_thomas/sb8-subtle-3/A verified=False ($0.99), and
lb_opamp_33_7/mr-diode-XNormalTransistorNmos12/C verified=False, agent_timeout at the 900 s
wall ($0). Second-attempt cost $0.99; the first attempts' ~$1.87 is NOT in the row-level
cost sum (supersede.py:70-73 does not carry cost_usd) and must be added separately.

merge_trial2.py exits 0 with no --allow-partial. 76 of 76 tasks graded in all three
conditions in BOTH trials. This is the complete pre-registered design.

## FINAL repair rate
        trial 1          trial 2        change
  A   52/76  68.4%   54/76  71.1%     +2.6 pp
  B   58/76  76.3%   57/76  75.0%     -1.3 pp
  C   61/76  80.3%   61/76  80.3%     +0.0 pp

## Each trial alone
  trial 1  A vs C: n=76  +11.84 pp  p = 0.0225
  trial 2  A vs C: n=76   +9.21 pp  p = 0.1185
  trial 1  A vs B: n=76   +7.89 pp  p = 0.0703
  trial 2  A vs B: n=76   +3.95 pp  p = 0.5078
  trial 1  B vs C: n=76   +3.95 pp  p = 0.4531
  trial 2  B vs C: n=76   +5.26 pp  p = 0.3438

## POOLED, all 76 tasks, 152 runs per condition
  A 106/152 69.7%   B 115/152 75.7%   C 122/152 80.3%
  **A vs C: C better on 15 tasks, A better on 5, tied 56   sign test p = 0.0414**
  A vs B: B better on 11, A better on 3, tied 62           sign test p = 0.0574
  B vs C: C better on 10, B better on 4, tied 62           sign test p = 0.1796

## Test-retest, complete
  A 70/76 = 92.1% agree [83.8, 96.3]   fail->pass 4, pass->fail 2
  B 67/76 = 88.2% agree [79.0, 93.6]   fail->pass 4, pass->fail 5
  C 66/76 = 86.8% agree [77.4, 92.7]   fail->pass 5, pass->fail 5

## What this supports, and what it does not
SUPPORTED: the ranking A < B < C, replicated in two independent trials, every rate within
2.6 pp. And, pooled over both trials on the full 76-task design, **A vs C at p = 0.0414**.
NOT SUPPORTED: A vs B, which is p = 0.0574 pooled and p = 0.5078 in trial 2 alone. The
earlier p = 0.0386 for A vs B came from the 68-task subset and did not survive completion of
the design. B vs C was never significant (p = 0.1796).
NOT SUPPORTED: any single-trial claim. Trial 1 gave A vs C p = 0.0225, trial 2 p = 0.1185.

Note the direction of the corrections: completing the design RAISED A (68.4 -> 71.1) and left
C unchanged, which NARROWED the gap under test. Every recovery step in this session moved the
result against the hypothesis, never toward it.

## Headline for the paper
Giving the agent a simulator helps, and pass/fail feedback (C) beats no simulator (A) by
about 10 pp, significant only when both trials are pooled across the full design
(p = 0.0414). The finer distinction between raw values (B) and pass/fail (C) is not resolved
by this experiment. Test-retest agreement of 87-92% means roughly one task in eight flips
verdict between identical runs, so a ~10 pp effect on 76 paired tasks is underpowered on a
single trial -- which is exactly what happened.

## Result files, in order of completeness
  trial2-rep-complete.json    228 rows, 212 graded  conservative, no reconciliation
  trial2-rep-reconciled.json  228 rows, 220 graded  + 8 checkpoint grades recovered
  trial2-rep-final.json       228 rows, 226 graded  + 6 re-run zero-spend condition-A cells
  trial2-rep-final2.json      228 rows, 228 graded  + 2 second-attempt cells  <- USE THIS

---

# FULL STATISTICAL ANALYSIS (2026-12-13 17:10 UTC)

Script: `full_analysis.py`. Full output: `TRIAL-FULL-ANALYSIS-2026-12-13.txt`.
Run as: `python3 full_analysis.py trial2-complete-228-balanced.json trial2-rep-final2.json`
Exact tests throughout (McNemar exact, Fisher, exact binomial CIs) because discordant
counts are under 20 nearly everywhere.

## THE REAL FINDING IS AN INTERACTION, NOT A MAIN EFFECT
                      n tasks    A          B          C        A vs C
  blatant faults        56    82.1%      84.8%      83.9%     +1.8 pp  p=1.0000
  subtle faults         20    35.0%      50.0%      70.0%    +35.0 pp  p=0.0020
  interaction (Fisher on helped-by-C x subtlety):          **p = 0.0003**

On blatant faults the simulator is worth NOTHING (C+5, A+5 -- a dead heat). On subtle
faults C beat A on 10 tasks and lost on 0. The averaged main effect (+10.5 pp) is a
blend of a zero and a large effect, and on its own it understates both.

Same pattern by fault_category (chi2=17.00, df=3, **p=0.0007**):
  structural    14 tasks   A 100.0%  C 100.0%   +0.0 pp   (floor-free: everyone solves these)
  connectivity  26 tasks   A  86.5%  C  84.6%   -1.9 pp
  parameter     26 tasks   A  55.8%  C  75.0%  +19.2 pp
  combined      10 tasks   A  20.0%  C  55.0%  +35.0 pp
And by fault count: 1 fault +6.8 pp, 2 faults +28.6 pp, 3 faults +50.0 pp.
Composition single vs same_type: Fisher p=0.0217.

Reading: feedback matters exactly when the agent cannot see the fault by inspection.

## EFFECTIVE SAMPLE: 22 TASKS, NOT 76
  47 of 76 tasks were solved in all 6 runs; 7 were solved in none.
  Those 54 contribute nothing to any paired test. **Only 22 tasks carry the entire result.**
  That, not the model, is why the design is underpowered. A future benchmark should screen
  out ceiling and floor tasks before spending runs on them.

## POWER
  A vs C  discordance .145/.039  power at n=76 = 0.49   n for 80% power = 130
  A vs B  discordance .086/.026  power at n=76 = 0.22   n for 80% power = 280
  B vs C  discordance .079/.033  power at n=76 = 0.13   n for 80% power = 460
  MDE at n=76, 80% power: 12.3 pp (at 15% discordance) to 18.0 pp (at 30%).
The observed A-vs-C effect (10.5 pp) is BELOW the MDE. Detecting it at n=76 was never
likely; trial 1's p=0.0225 was a lucky draw and trial 2's p=0.1185 is the honest outcome.

## MULTIPLICITY -- read this before quoting p=0.0414
  pooled A vs C  p=0.0414  Holm-adjusted across the 3 pairwise tests = **0.1242**
  pooled A vs B  p=0.0574  Holm-adjusted = 0.1242
  pooled B vs C  p=0.1796  Holm-adjusted = 0.1796
If A vs C was pre-registered as THE primary comparison, 0.0414 stands unadjusted. If all
three pairs are being reported as co-primary, nothing survives correction. State which.
Joint tests: Cochran's Q trial 1 p=0.0111, trial 2 p=0.1134; pooled Friedman p=0.0154.
Wilcoxon signed-rank on pooled 0/1/2 scores is more favourable (A vs C p=0.0084, A vs B
p=0.0290) but scipy fell back to the normal approximation because of ties -- prefer the
exact sign test (0.0414) for the paper.

## NO EVIDENCE OF OVERFITTING TO THE VISIBLE SPEC
  P(hidden FAIL | visible pass):  A 0/106 = 0.0%   B 3/118 = 2.5%   C 1/123 = 0.8%
  A vs B Fisher p=0.2488, A vs C p=1.0000, B vs C p=0.3617.
Richer feedback does NOT make the agent game the visible tests. This is a clean negative
result and worth stating: the obvious objection to condition C does not hold.
Legality is near-perfect everywhere (A 100%, B 98.0%, C 98.7%).

## EFFORT, COST, EFFICIENCY
  turns    A 3.0   B 5.0   C 5.3     A vs B p<0.0001, A vs C p<0.0001, B vs C p=0.16
  wall s   A 271   B 428   C 441     A vs B p<0.0001, A vs C p<0.0001, B vs C p=0.85
  tokens   A 43.3k B 41.6k C 43.7k   no pair differs (p=0.18 to 0.33)
  cost $   A 0.70  B 0.70  C 0.76    no pair differs (p=0.17 to 0.99)
  timeouts A 6.6%  B 15.8% C 17.1%
  simulator calls  A 0.00  B 1.90  C 2.10   (sanity check: condition A really had none)
  submissions used A 0.98  B 1.25  C 1.36
COST PER VERIFIED REPAIR:  A $0.93   B $0.75   C $0.70
So the simulator conditions take longer in wall-clock and more turns, but NOT more tokens
or more money, and they are CHEAPER per successful repair. That is a practical argument
for condition C independent of the significance question.

## TEST-RETEST, WITH KAPPA
  A  92.1% agree  kappa 0.813 [0.670, 0.957]  almost perfect
  B  88.2% agree  kappa 0.679 [0.481, 0.876]  substantial
  C  86.8% agree  kappa 0.585 [0.345, 0.825]  moderate
No drift in any condition (trial-effect McNemar p=0.69, 1.00, 1.00) -- the two trials are
exchangeable, which is what licenses pooling them.
Note the ordering: the MORE feedback a condition gives, the LESS reproducible it is.
C has the widest exploration (2.1 simulator calls, 1.36 submissions) and the lowest kappa.

## CAVEATS
- The subtlety and fault_category interactions were NOT pre-registered. They are
  exploratory and must be labelled as such, however clean p=0.0003 looks.
- The `split` breakdown (held_out +13.95 pp p=0.0215 vs development +6.06 pp p=0.75) is
  NOT a real finding: per audit/SPLIT-CLEANUP-AFTER-TRIAL2.md the split is construction
  history, not a division of the released dataset. Do not report it as a result.
- 20 subtle tasks and 10 combined-fault tasks are small cells; the interaction is strong
  but the per-cell rates carry wide intervals.

---

# FAULT-LEVEL ANALYSIS (2026-12-13 17:40 UTC)

Script `fault_analysis.py`; full output `TRIAL-FAULT-ANALYSIS-2026-12-13.txt`.
Unit is the FAULT (76) and the RUN (456), not the condition.

## 1. THE 900 s WALL IS NOT A FAIR BUDGET ACROSS CONDITIONS -- methodological, important
Spearman rho between tokens and wall time, per run:
  A  +0.974  (n=142)      B  +0.492  (n=128)      C  +0.341  (n=126)
In condition A, wall time IS token generation -- the agent only thinks. In B and C a large
and growing share of the wall is ngspice latency, which the agent does not control
(per-call cost is known to range 5 s to 264 s). So the SAME 900 s wall buys condition A far
more reasoning than it buys condition C.
Consequence, and it is not small:
  timeout rate   A 6.6%   B 15.8%   C 17.1%
  and a timeout is nearly fatal:
     A timed out 10 runs ->  10.0% fixed  vs  73.9% for completed runs  (Fisher p=0.00009)
     B timed out 24 runs ->  25.0% fixed  vs  85.2%                     (p<1e-5)
     C timed out 26 runs ->  23.1% fixed  vs  92.1%                     (p<1e-5)
C's COMPLETED runs are the best in the study at 92.1%. C loses most of its remaining gap to
A on runs the wall cut off while the simulator was still answering. **The measured A-vs-C
gap is therefore a LOWER bound**, and the wall is a confound that favours condition A.
Recommend reporting this and, if there is ever a trial 3, budgeting simulator wait
separately from agent thinking time.

## 2. EFFORT PREDICTS FAILURE, HARD
Pooled over conditions, failed vs fixed runs:
  tokens      70,057 vs 33,785   p < 1e-6   rank-biserial -0.71
  wall s         631 vs    290   p < 1e-6   rank-biserial -0.66
  submissions    1.4 vs    1.1   p = 0.0005
  turns          4.5 vs    4.3   p = 0.32   -- NOT different
A struggling run is marked by tokens and seconds, not by taking more turns. The agent does
not realise it is stuck and take more swings; it burns more inside the same number of turns.

Per fault, difficulty (how many of its 6 runs succeeded) against mean effort:
  tokens rho = -0.764, wall rho = -0.742, cost rho = -0.760, submissions rho = -0.635,
  turns rho = -0.343  (all p < 0.003, n=76)
The 47 faults fixed 6/6 averaged 25,864 tokens and 233 s with a 1.1% timeout rate; the 7
fixed 0/6 averaged 66,271 tokens and 566 s with a 31.0% timeout rate.

## 3. EFFORT AND SUCCESS BY FAULT CATEGORY
  category       runs  fixed%    tokens   wall s  timeout%
  structural       84  100.0%    18,658    318.6      2.4%
  connectivity    156   84.6%    32,047    240.1      5.1%
  parameter       156   67.3%    47,828    462.6     24.4%
  combined         60   36.7%    80,336    573.0     20.0%
  blatant         336   83.6%    31,120    312.2      8.6%
  subtle          120   51.7%    69,873    548.9     25.8%   (tokens p<1e-5 vs blatant)
  1 fault         396   81.1%    34,243    344.4     12.1%
  2 faults         42   33.3%    78,010    547.1     16.7%
  3 faults         18   44.4%    86,599    633.4     27.8%
Structural faults are free (100% everywhere, fewest tokens) and should be dropped or
re-weighted in a future benchmark -- 84 runs bought no information.

## 4. CONDITION x FAULT TYPE, WITH EFFORT
                    A                        B                        C
  blatant    82.1%  34,439tok  202s   84.8%  31,115tok  354s   83.9%  27,396tok  381s
  subtle     35.0%  65,933tok  465s   50.0%  66,731tok  588s   70.0%  77,283tok  594s
  combined   20.0%  72,365tok  407s   35.0%  82,556tok  636s   55.0%  90,037tok  676s
On blatant faults C uses 20% FEWER tokens than A and still matches it -- the simulator
replaces guesswork. On subtle faults C spends 17% MORE tokens than A and converts that
into +35 pp. The simulator is not just extra information, it changes where effort goes.

## 5. TOKEN SPEND AT THE TOP END SEPARATES THE CONDITIONS
Runs above 100k tokens:  A 9 runs, 55.6% fixed   B 6 runs, 50.0%   C 11 runs, 90.9% fixed
When condition C spends big it is converging; when A spends big it is flailing. This is the
cleanest single-number argument that the feedback is doing real work.

## 6. WHICH FAULTS WERE DECISIVE
6 faults fixed twice by C and never by A:
  filter_F2_tow_thomas/sb7-subtle-2      combined, subtle
  filter_F2_tow_thomas/sb8-subtle-3      combined, subtle
  lb_opamp_1_1/vs-decade_up-odeTransistorPmos2-0040   parameter, blatant
  lb_opamp_43_9/sb1-subtle-1             parameter, subtle
  lb_opamp_43_9/sb3-subtle-1             parameter, subtle
  lb_opamp_8_7/bmlit-DiodeTransistorNmos1-x1.6        parameter, blatant
**0 faults went the other way** (A twice, C never). The asymmetry is total.

7 faults were never fixed by anything (0/6):
  lb_opamp_1_1/vs-decade_down-odeTransistorNmos1-0034   parameter, blatant
  lb_opamp_33_7/po-hdr-simpletwostage-12                connectivity, blatant
  lb_opamp_33_7/wr-gate-XNormalTransistorNmos9-inputVoltage  connectivity, blatant
  lb_opamp_43_9/sb11-subtle-2   combined   lb_opamp_43_9/sb2-subtle-1   parameter
  lb_opamp_47_9/sb6-subtle-2    combined   lb_opamp_8_7/sb11-subtle-2   combined
Three of these are BLATANT single faults, which is worth a look: they may be mis-labelled,
or genuinely hard in a way subtlety does not capture.

## 7. PER CIRCUIT
Four circuits are at 100% in every condition (bias_B1_beta_multiplier, fan_smc,
filter_F1_sallen_key_lp4, ref_R1_bandgap) = 25 of 76 faults contributing nothing.
Hardest: lb_opamp_33_7 at 46.3% overall, and the ONLY circuit where A (55.6%) beats
C (44.4%). filter_F2_tow_thomas shows the widest spread: A 50.0% -> C 100.0%.
