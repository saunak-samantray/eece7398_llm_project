# What is left

Everything outstanding before **Dec 15**, from `audit/AUDIT-REPORT.md`,
`audit/PROPOSAL-FIT.md` and the proposal's own deliverables list. Items
already done are not here.

Part 1 is finished and verified. Everything below is Part 2, the report, or a
sentence in the proposal that the data has overtaken.

---

## Must fix — the deliverable is wrong or missing without it

### 1. The held-out evaluation has not been run
`B20 PARTIAL`. A 12-task development pilot ran all three conditions end to end
with the real agent and graded every run. The held-out experiment — the thing
the project exists to produce — has not started.

Size, as the split stands: 33 instances x 3 conditions x 3 trials = **297
runs**. Pilot cost was $10.78 for 12 runs, so roughly **$270** and, at the
900 s cap, under a day of wall time if run in parallel.

### 2. The IEEE report is not started
`C5 FAIL`. Dec 15 deliverable. Everything it needs exists except the held-out
results.

### 3. Nothing is pushed to GitHub
`C1 PARTIAL`. The repository is local. The proposal promises a GitHub repo.
Minutes of work, but it gates the deliverable.

### 4. Decide the split before any held-out run starts
`F12`. The proposal says about one-third development; we built 61%. And the
held-out set holds 3 of the dataset's 19 hard faults, while the pilot's own
conclusion was that the hard tier is where a difference between conditions
could appear. Redrawing — moving `lb_opamp_47_9` and `bias_B1_beta_multiplier`
across — gives 38% development, lifts held-out hard faults from 3 to 10, and
puts a bias reference in the test set. Both circuits are legal to move and
untouched by any real agent run.

**This is the only item with a deadline inside the project.** After the first
held-out run, neither option is available and the split is whatever it was.

### 5. Correct the proposal's factual claims in the report
Three sentences the data has overtaken:

| proposal says | truth |
|---|---|
| candidates from LOADBench, SGAnalog, Analog Design Bench, HF `schematic_images` | LOADBench 5, AnalogGym 1, project-authored 4. The other three named sources gave nothing. |
| "ten minutes and 20,000 input-plus-output tokens per task" | 900 s and 120,000 tokens, measured. 20,000 would have killed every pilot task. |
| development about one-third | 61% — unless item 4 fixes it |

---

## Should fix — real weaknesses we could instead disclose

### 6. 22 of 33 held-out instances have no hidden check beyond corners
`B7 PARTIAL`, `F14`. `filter_F2`, `fan_smc` and `ref_R1_bandgap` are graded on
H1 corner compliance alone. Meanwhile the five op-amp decks already compute
slew rate, PSRR, CMRR and ICMR, and nothing uses any of them — and the
proposal specifically names transient step response as hidden stimulus when
visible checks are AC or DC, which all of ours are.

Cheapest real strengthening available: the measurements already exist.

### 7. The ceiling effect
All three conditions scored 4/4 in the pilot. If the held-out set is mostly
easy — 21 of 33 as drawn — the headline comparison may return no difference
for want of discriminating tasks rather than because none exists. Item 4 is
the fix; otherwise this must be stated as a limitation before results, not
after.

### 8. Explanation validity needs two human raters
`B15 PARTIAL`. The scoring code, the stratified sample and the Cohen kappa
calculation all exist. Three of four diagnosis scores are automatic.
Explanation validity rated correct / partial / incorrect is a human job, and
the proposal commits two team members to it.

### 9. The hidden suite shares one simulation run with the visible evaluator
`B6 PARTIAL`. The checks and the quantities are separate; the underlying
simulation is not. Already disclosed in the docstring of `hidden_tests.py`.
Rewriting it to use its own deck is real work; disclosing it is a sentence.

### 10. A stranger cannot run this today
`C3 PARTIAL`. Paths are relative and the pipeline runs from a relocated copy,
but ngspice 45.2 and both SKY130 PDKs must be built or fetched first and are
not vendored — 2.2 GB. Needs a setup script or exact instructions.

---

## Optional — tidy-ups

| | item | cost |
|---|---|---|
| 11 | Carry `seed` into the released instance record. It exists in `stage4-faults/instances/*/instances.json` and is a field the proposal lists. | trivial |
| 12 | Fix `audit/AUDIT-PROMPT.md` rows A20 and A3 to quote the proposal, and re-run the audit. A20 currently passes a claim the proposal fails. | small |
| 13 | Note the fuzzer drifts: no `duplicate` operator, stacks capped at two by design, discrete scale factors rather than log-uniform, no model-card perturbation. | one paragraph |
| 14 | Note the per-design fault spread: four designs outside the stated band, bandgap has no combined fault. | one line |

---

## Cannot be fixed, only disclosed

- **`B5`** — that the hidden suite was frozen before any agent run. True as far
  as anyone knows, but there was no version control when it was written and
  timestamps were overwritten. Provable from here on; not provable backwards.
- **Authorship separation** — the proposal assigns the hidden suite and the
  visible specs to different team members. That is a claim about people, not
  about files, and no audit can settle it. The report should either honour it
  or amend it.

---

## Order of work

1. **Item 4 now** — it expires the moment a held-out run starts.
2. Item 6 while deciding; the measurements are already in the logs.
3. Item 1, the held-out run. The long pole.
4. Items 2 and 3, report and push.
5. Item 5 while writing the report; items 11–14 alongside.
