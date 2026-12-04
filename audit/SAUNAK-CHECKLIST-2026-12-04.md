# Everything outstanding, 4 December 2026

Merged from seven separate lists: the team chat, Jingshu's `POLICY_DECISIONS.md` and
`TEAM_HANDOFF.md`, Pratosh's open questions, `audit/WHATS-LEFT.md` (30 Nov, partly stale),
`audit/SELF-AUDIT-2026-12-03.md` section 4, and the report's own markers.

**Deadlines: presentation 9 or 11 December. Report and repository 15 December. Today is the 4th.**

---

## A. Only you can do these

### A1. Sign off the eight prospective decisions — **blocks the restart**

`docs/harness-fixes/POLICY_DECISIONS.md` on Jingshu's branch. Each already carries a
recommendation, so this is ratifying, not deliberating. Record the chosen text, date and cohort.

Four change the restart directly:

| | what it decides | why it cannot wait |
|---|---|---|
| **C5** | task wording | current wording may imply one fault; our subtle tasks have 1, 2 and 3. Must be frozen **before** the run, not after |
| **C8** | which denominator is the headline rate | changes every success number in the report |
| **C1** | a timeout with no accepted edit | we already have timeouts; decides whether they count |
| **C7** | what the token threshold includes | changes the reported budget |

C2, C3, C4, C6 can be ratified at the same sitting.

### A2. Decide: merge the two pull requests

Both are additive — **zero files deleted** between them. Reversible with one `git revert`.
The merged code has been run on your machine and passed. The twelve remaining test failures are
documented and none is a defect.

### A3. ~~Run the remaining 52-task oracle cohort~~ — DONE overnight, 4 December

Ran 01:37–03:45 at 12 gradings at once, about 2 h 8 min rather than the 19 hours estimated
serially. **Perfect repairer 52/52, do-nothing 0/52, 104/104 rows accepted, zero infrastructure
errors.** All 97 catalogued tasks are now covered. Evidence committed under
`dataset-build/stage5-eval/oracle-check-2026-12-04/original/`. No model calls were made.

The circuit that was unpassable, `lb_opamp_47_9`, verifies 11 of 11 — its supply current reads
0.00920212 A against the recalibrated 0.0184 A limit.

### A4. Restart the subtlety experiment — **the long pole**

135 runs, about **$205** at the measured rate of $1.53 a run, across roughly four usage windows.
60 rows are banked and `--resume` will not pay for them twice.

Do a **6–9 run pilot first** (about $14) to confirm the model actually uses the restored feedback.
Nothing so far proves that; the oracle check proves only that the plumbing works.

### A5. Decide on trials 2 and 3

The proposal says "if usage permits". Three trials would be roughly $600 more. If skipped, the
report must say so.

### A6. Fix the stale claim in `README.md`

"Honest status" still says **"Part 2 is not run."** Trial 1 ran — 156 runs. A reader of the public
repository is being told something untrue. One paragraph.

### A7. Push the oracle evidence

Staged and ready at `dataset-build/stage5-eval/oracle-check-2026-12-04/`, 25 files. Push **after**
the merge so it sits beside the code it tested.

---

## B. You and the team together

### B1. Name the two human raters — **the only item with no code path**

The proposal promises explanation validity rated independently by two people, with Cohen's kappa.
The scoring code, the stratified sample and the kappa calculation all exist. The rating does not.
Jingshu has volunteered as one. **You need a second, today** — it needs hours, not minutes.

### B2. Decide the subtle-fault story

Trial 1 ran with the leaky titles and the deletion markers. After the merge those are gone, so
post-fix results cannot be pooled with trial 1. Decide now whether trial 1 is a baseline to
contrast against or is re-run.

### B3. Answer Pratosh's open questions

Two remain: add `combined` to the task diagnosis schema before the subtle run (Jingshu's area),
and who rates R1/R2 — the same as B1.

### B4. ~~Check the thin hidden margin on `filter_F2`~~ — CLOSED 4 December, it was my error

There is no thin margin. The healthy filter measures **0.000245 V** against a 0.02 V limit and
clears it by a factor of 80. I had read the *margin* figure (0.019755) out of the acceptance log
as if it were the measurement.

The limit also does follow a stated rule. `hidden_tests.FLOOR` sets an absolute 20 mV floor for
`vo_dc_offset_V`, with the reasoning written beside it: doubling is meaningless for a quantity
whose ideal value is zero, so twice this reference's worst value would be a 0.49 mV hair trigger
that a sound repair trips on simulator noise. 20 mV is about 1% of a 1.8 V rail — and that "1%"
is almost certainly where my figure came from.

The real, much smaller point: this check is **lenient**, not tight. It will probably never catch a
repair that the visible specifications do not already reject. Disclosed in `report/disclosures.tex`.
Nobody needs to chase this.

---

## C. The report — 15 December

### C1. Make it build, before anything else

**No LaTeX toolchain is installed here and nobody has ever compiled it.** Use Overleaf or install
one. Finding out on the 14th that it will not build is the avoidable disaster.

### C2. Wire in the results

`main.tex` includes `numbers.tex` but not `results.tex`, which lives on Pratosh's branch.
Reconcile it with Jingshu's hand-typed `ieee-final-report.tex` — one source for every number.

### C3. Fill the 13 blanks

Abstract headline, introduction, results by condition, the per-tier tables, overfitting rate,
diagnosis scores, kappa, discussion, conclusion.

### C4. Report by difficulty tier, not pooled

Pooled numbers are dominated by instances every condition solves. The honest statement is
"no difference **on tasks this easy**", not "no difference".

### C5. Explain the ceiling

Faults are visible on the page and cued by the task title. That is the finding, not an
embarrassment.

### C6. Write the disclosures

- Three proposal sentences to correct: data sources (AnalogGym added and unnamed), budgets
  (10 min / 20,000 tokens became 900 s / 120,000), split (redrawn 30 Nov, say why)
- The H3 limit was corrected **after** results existed
- Task titles and deletion comments leaked the fault
- The nominal-point defect, which circuits, and how many rows it cost
- One model, and possibly one trial
- The hidden suite shares a simulation run with the visible evaluator
- The hidden-suite freeze date cannot be evidenced before version control
- Authorship separation is a claim about people, not files
- The fuzzer drifted from the proposal: no duplicate operator, stacks capped at two, four fixed
  scale factors rather than log-uniform, nothing perturbs a model card
- Four designs sit outside the stated per-design fault spread; the bandgap has no combined fault
- A stranger needs 2.2 GB of process files by hand
- No process-corner or Monte Carlo verification

---

## D. Presentation — 9 or 11 December

- **D1.** Put the audit findings in: the ceiling explanation, the broken-feedback defect, the cost
  reversal, and **"no detectable difference"** rather than "no difference"
- **D2.** Fill `[Team N]` and `[member names]` on five cover slides
- **D3.** Decide who presents what
- **D4.** The five decks are private artifacts — share them, or present from the exported
  PowerPoint files in `ppt/`

---

## E. Already done — so nothing here looks dropped

| | |
|---|---|
| Part 1 dataset, 84 instances, all reversible | ✅ |
| Extension: 45 subtle + 24 three-fault instances | ✅ |
| Every one oracle-verified, 69/69 and 0/69 | ✅ |
| Trial 1, 156 runs, complete and valid | ✅ |
| Repository pushed to GitHub, private | ✅ |
| Trial 1 run evidence committed for the team | ✅ |
| Licence and attribution notices | ✅ |
| Budgets measured and frozen | ✅ |
| Self-audit of every claim | ✅ |
| Oracle check on the fixed harness, 45 tasks | ✅ |

---

## F. Not covered by anything so far

- Any live agent run on the fixed harness (A4's pilot)
- The optional masking and sabotage edit controls
- CLI and deployment acceptance, which needs an approved model configuration
- Whether the agent can reach outside its workspace — no transcripts were retained, so this
  cannot be reconstructed for trial 1

---

## The order I would take it

**Today:** A1 the eight decisions, B1 the second rater, A2 merge, C1 make the report build.
**Tonight:** A3 the long oracle cohort.
**This weekend:** A4 pilot then restart. D1–D3 before the 9th.
**Next week:** the report, alongside the run.

A1 and B1 are the two that block other people. Everything else can proceed in parallel.
