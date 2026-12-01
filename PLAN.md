# Plan to Dec 15

Written 30 November 2026. Fifteen days. The proposal's own schedule said
Dec 1–8 experiments, Dec 9 or 11 presentation, Dec 15 report and repository —
this keeps that shape.

## The critical path

Only one chain is sequential. Everything else fits around it.

```
hidden checks  ->  held-out run  ->  scoring  ->  analysis  ->  report
   (today)         (Dec 2-5)       (Dec 5-7)    (Dec 7-8)    (Dec 9-14)
```

Nothing downstream can start early. If the held-out run slips past Dec 8, the
report has no results in it, so that date is the one to defend.

## Two things missing from the build

Both small, both blocking, neither was on the checklist until now.

- **The runner has no `--trials` flag.** The proposal promises three trials per
  task; `runner.py` has no trial index in its row schema and no way to repeat a
  job. Three runs into three files and a merge would work, but a `--trials`
  argument that stamps each row is cleaner and half an hour.
- **A presentation is due Dec 9 or 11.** It is in the proposal's work plan and
  on no list of ours.

## Schedule

### Nov 30 — today
- [ ] Calibration finishes; freeze the hidden limits from measurement
- [ ] Verify **10/10 references pass** the hidden suite (audit `B7`)
- [ ] Re-run the audit; `B7` should move off PARTIAL
- [ ] **Push to GitHub** (`C1`) — back the work up before any multi-hour job

### Dec 1 — de-risk
- [ ] Add `--trials` to the runner
- [ ] Carry `seed` into the released record (`#9`)
- [ ] **Smoke test:** one development instance x three conditions with the real
      agent, end to end, with the new hidden checks live. Confirms grading
      works and **measures what a graded run actually costs in wall time** —
      the pilot only timed the agent, not the nine-point re-simulation the
      grader runs on top

### Dec 2–3 — held-out, trial 1
- [ ] 52 instances x 3 conditions = **156 runs**, roughly $140
- [ ] One circuit at a time, checkpointing after each, so a crash costs one
      circuit and not the set

**Run trial 1 across everything before running trial 2 anywhere.** A complete
one-trial picture of every instance in every condition is worth far more than
three trials on a third of them, and it means that from Dec 3 onward there is
always a reportable result. Trials 2 and 3 improve the error bars; trial 1
decides whether there is anything to put bars on.

### Dec 4–5 — held-out, trials 2 and 3
- [ ] 312 further runs, roughly $280
- [ ] **This is the cut line.** If time or quota is short, drop trial 3, then
      trial 2 on the easy tier. Never drop instances

### Dec 5–7 — scoring
- [ ] Automatic diagnosis scoring: localization, category, diagnosis-edit
      consistency (three of the four, already built)
- [ ] Generate the stratified rating sheet
- [ ] **Two team members** rate explanation validity; compute Cohen's kappa
      (`B15`). This needs two people and a calendar slot, not code

### Dec 7–8 — analysis
- [ ] Results **by difficulty tier**, by family, by category, by method
- [ ] Numerators and denominators everywhere; failures stay in the denominator
- [ ] Visible-pass / hidden-fail rate — the specification-overfitting measure

### Dec 9 or 11 — presentation

### Dec 9–14 — report
- [ ] IEEE format (`C5`)
- [ ] Correct the three proposal sentences: sources, budgets, split (`#4`)
- [ ] Disclose: `B5` freeze date, `B6` shared simulation run, `A10` fuzzer
      drifts, per-design fault spread, and the authorship-separation claim
- [ ] Limitations: the ceiling, n=1 circuit per family in three of four
      held-out families, development down to two families

### Dec 15 — submit
- [ ] Final push; `C3` setup instructions so a stranger can run it

## The risk that matters

**The experiment may return no difference between conditions.** All three
scored 4/4 in the pilot. The held-out set is better now — 10 of 19 hard faults
instead of 3 — but it is still 29 easy / 13 medium / 10 hard.

Decide the analysis before seeing the results, so a null is a finding and not
a scramble:

1. **Report by tier.** A pooled number will be dominated by instances every
   condition solves and will read as "no difference" when the honest statement
   is "no difference on tasks this easy."
2. **Cost is a result.** In the pilot, condition C reached the same answers in
   about two-thirds the wall time and tokens of A and B. If success rates tie,
   that is still a measured difference in what structured feedback buys, and
   the proposal already lists tokens and simulator calls as secondary metrics.
3. **Say so in advance.** Writing this down now is what separates a negative
   finding from a post-hoc excuse. The proposal says negative findings are a
   deliverable; this is how that promise gets kept.

## Other risks

| risk | mitigation |
|---|---|
| Usage quota over 468 Opus runs | trial-1-first ordering means a cut costs precision, not coverage |
| Grading time dominates the schedule | measure it on the Dec 1 smoke test before committing |
| Held-out run slips past Dec 8 | cut trials, not instances; trial 1 alone supports a report |
| Two raters cannot be scheduled | three of four diagnosis scores are automatic; disclose the fourth as not done |

## What can be done any time

Not on the critical path, so fill gaps with these: `seed` into the record,
fuzzer-drift and fault-spread notes, the `C3` setup script, and the GitHub
push if it has not happened yet.
