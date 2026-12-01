# What is left

Everything outstanding before **Dec 15**, from `audit/AUDIT-REPORT.md`,
`audit/PROPOSAL-FIT.md` and the proposal's own deliverables list. Items
already done are not here.

> **Updated 30 November.** Items 4 and 12 are done: the split was redrawn to
> 32 development / 52 held-out before any held-out run, and the audit rows
> that had the split backwards now quote the proposal. Item 1 grew as a
> result — 468 runs instead of 297.

Part 1 is finished and verified. Everything below is Part 2, the report, or a
sentence in the proposal that the data has overtaken.

---

## Must fix — the deliverable is wrong or missing without it

### 1. The held-out evaluation has not been run
`B20 PARTIAL`. A 12-task development pilot ran all three conditions end to end
with the real agent and graded every run. The held-out experiment — the thing
the project exists to produce — has not started.

Size, after the redraw: 52 instances x 3 conditions x 3 trials = **468 runs**.
Pilot cost was $10.78 for 12 runs, so roughly **$420** and, at the 900 s cap,
about a day of wall time if run in parallel. The redraw added 171 runs and
roughly $150; it also put 10 of the 19 hard faults on the measured side, which
is the only place the three conditions might separate.

This is now the long pole. If budget or time forces a cut, cut **trials**
before cutting instances — two trials across 52 instances discriminates better
than three across 33.

### 2. The IEEE report is not started
`C5 FAIL`. Dec 15 deliverable. Everything it needs exists except the held-out
results.

### 3. Nothing is pushed to GitHub
`C1 PARTIAL`. The repository is local. The proposal promises a GitHub repo.
Minutes of work, but it gates the deliverable.

### ~~4. Decide the split~~ — done 30 November
`F12`. Redrawn before any held-out run. `lb_opamp_47_9` and
`bias_B1_beta_multiplier` moved to held-out: 32 development / 52 held-out
(38% / 62%), hard faults held out up from 3 to 10, and a bias reference in
the test set for the first time. Nothing re-simulated; all 84 patches still
reverse byte-for-byte and the audit's split check now passes on the rule the
proposal actually states.

One consequence to carry into the report: development is now two families
wide, so the multi-stage amplifier, bias reference and voltage reference
cannot be piloted on. That was the trade.

### 5. Correct the proposal's factual claims in the report
Three sentences the data has overtaken:

| proposal says | truth |
|---|---|
| candidates from LOADBench, SGAnalog, Analog Design Bench, HF `schematic_images` | LOADBench 5, AnalogGym 1, project-authored 4. The other three named sources gave nothing. |
| "ten minutes and 20,000 input-plus-output tokens per task" | 900 s and 120,000 tokens, measured. 20,000 would have killed every pilot task. |
| development about one-third | now 38% — fixed, but the report should say it was redrawn on 30 Nov and why |

---

## Should fix — real weaknesses we could instead disclose

### 6. 30 of 52 held-out instances have no hidden check beyond corners
`B7 PARTIAL`, `F14`. `filter_F2`, `bias_B1`, `fan_smc` and `ref_R1_bandgap`
are graded on H1 corner compliance alone. The redraw helped the proportion —
22 of 52 now carry a second check, against 11 of 33 before — but the majority
still do not. Meanwhile the five op-amp decks already compute
slew rate, PSRR, CMRR and ICMR, and nothing uses any of them — and the
proposal specifically names transient step response as hidden stimulus when
visible checks are AC or DC, which all of ours are.

Cheapest real strengthening available: the measurements already exist.

### 7. The ceiling effect
All three conditions scored 4/4 in the pilot. Item 4 was the main fix: the
held-out set now carries 10 of the 19 hard faults instead of 3. It is still
29 easy / 13 medium / 10 hard, so a ceiling on the easy tier remains likely.
Report results **by difficulty tier**, not pooled — a pooled number will be
dominated by instances that every condition solves, and will read as "no
difference" when the right statement is "no difference on tasks this easy".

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
| ~~12~~ | ~~Fix `audit/AUDIT-PROMPT.md` rows A20 and A3.~~ **Done 30 Nov.** Both quote the proposal now; `split_evidence()` had the inverted rule written into code as `dev/tot >= 0.55` and now tests the right one. | done |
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

1. ~~Item 4~~ — done.
2. **Item 6 next**, before the held-out run: the measurements are already in
   the logs, and adding hidden checks after results exist looks like moving
   the goalposts.
3. Item 1, the held-out run. The long pole — 468 runs, roughly $420.
4. Items 2 and 3, report and push.
5. Item 5 while writing the report; items 11, 13 and 14 alongside.
