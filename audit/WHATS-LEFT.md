# Checklist

Everything outstanding before **Dec 15**. Sources: `audit/AUDIT-REPORT.md`
(10 items still PARTIAL or FAIL), `audit/PROPOSAL-FIT.md`, and the proposal's
own deliverables list.

Last refreshed 4 December 2026. Rows marked ✅ or 🟡 were updated then; the rest date from
30 November and may themselves be stale — this list has been wrong by omission before.

## Done

| | item | evidence |
|---|---|---|
| ✅ | **Part 1 dataset** — 10 circuits, 84 instances, all verified | `84/84 patches apply and reverse exactly` |
| ✅ | **Schematics and explanations** — 96 drawings, per-fault reasoning | 242 + 376 prose checks pass |
| ✅ | **Split redrawn** — 32 development / 52 held out, before any held-out run | audit A20 PASS on the proposal's own rule |
| ✅ | **Audit rows A20 / A3 corrected** — the split check had the inverted rule in code | `split_evidence()` rewritten |
| ✅ | **LICENSE and NOTICE** — dataset is legally shareable | CC BY 4.0 + LOADBench attribution + AnalogGym BSD-3 text |
| ✅ | **Budgets measured and frozen** — 900 s / 120,000 tokens | `stage5-eval/BUDGET.md`, 12-task pilot |

## Done (continued)

| | item | evidence |
|---|---|---|
| ✅ | **Hidden checks** (`B7` now PASS) — every circuit carries a check beyond corner compliance; **52/52 held-out instances**, up from 22/52 | slew rate, PSRR, CMRR, filter DC offset, grid spread |
| ✅ | **`runner --trials`** — the proposal promises three; the runner had no way to repeat a job | trials are the outermost loop |
| ✅ | **`seeds` in the released record** | last missing proposal field |
| ✅ | **`setup.sh`** (`C3`) — check / ngspice / verify | `verify` simulates a reference over 9 points |
| ✅ | **Report draft** (`C5` now PARTIAL) — everything not needing results | 12 PENDING markers, never compiled |

## Must fix — the deliverable is wrong or missing without it

| | item | cost |
|---|---|---|
| 🟡 | **1. Run the held-out evaluation** (`B20`). **Trial 1 is done** — 156 runs, A 50/52 B 51/52 C 50/52, $139.29. Trials 2 and 3 are not run; the proposal allows skipping them if usage does not permit. The subtlety restart (135 runs, ~$205) is the open piece. | partly done |
| ☐ | **2. Write the IEEE report** (`C5`). Not started. Needs item 1 first. | large |
| ✅ | **3. Push to GitHub** (`C1`). Done 3 Dec: `saunak-samantray/eece7398_llm_project`, **private** for now. The proposal promises a public repo, so this is not closed until it is made public — and 886 tracked files carry an absolute home path, which is in the committed history and would need a rewrite first. | done, with a caveat |
| ☐ | **4. Correct three proposal sentences in the report.** Sources (only LOADBench of the four named delivered; AnalogGym added, unnamed). Budgets (10 min / 20,000 tokens → 900 s / 120,000; the 20k figure would have killed every pilot task). Split (say it was redrawn on 30 Nov and why). | one page |

## Should fix — real weaknesses, or disclose them

| | item | cost |
|---|---|---|
| ☐ | **5. Report results by difficulty tier, not pooled.** All three conditions scored 4/4 in the pilot. Held-out is still 29 easy / 13 medium / 10 hard, so a pooled number will be dominated by instances every condition solves and will read as "no difference" when the honest statement is "no difference on tasks this easy". | free, but decide before writing results |
| ☐ | **6. Explanation validity needs two human raters** (`B15`). Scoring code, stratified sample and the Cohen kappa calculation all exist; three of four diagnosis scores are automatic. The fourth is a human job the proposal assigns to two team members. | people, not code |
| ☐ | **7. Hidden suite shares one simulation run with the visible evaluator** (`B6`). Checks and extracted quantities are separate; the underlying simulation is not. Already disclosed in the docstring. Rewriting it to use its own deck is real work; disclosing it is a sentence. | sentence, or large |
| ☐ | **8. A stranger still needs 2.2 GB of PDKs by hand** (`C3`). `setup.sh` now reports and verifies, but the PDKs are deliberately not scripted. Paths are relative and the pipeline runs from a relocated copy, but ngspice 45.2 and both SKY130 PDKs must be built or fetched first — 2.2 GB, not vendored. | setup script |

## Tidy-ups

| | item | cost |
|---|---|---|
| ☐ | **10. Note the fuzzer drifts** (`A10`): no `duplicate` operator, stacks capped at two by design, scale factors drawn from four fixed values rather than log-uniform, nothing perturbs a model card. | one paragraph |
| ☐ | **11. Note the per-design fault spread**: four designs outside the stated band, bandgap has no combined fault. | one line |

## Cannot be fixed — disclose only

| | item | why |
|---|---|---|
| ⚠ | **Hidden suite freeze date** (`B5` FAIL). True as far as anyone knows, but there was no version control when it was written and timestamps were overwritten. Provable from here on, not backwards. | |
| ⚠ | **Authorship separation.** The proposal assigns the hidden suite and the visible specs to different team members. That is a claim about people, not files; no audit can settle it. Honour it or amend it. | |

## Order

1. Finish the hidden checks (in progress) — before the held-out run, not after.
   Adding checks once results exist looks like moving the goalposts.
2. Item 1, the held-out run.
3. Items 2 and 3, report and push.
4. Items 4, 5, 10, 11 while writing the report.
5. Items 6, 7, 8 as time allows; each is disclosable if not.

## A note on this list

It missed the licensing gap entirely until the question "can I share this?"
was asked directly — the dataset had been called shippable for days with no
LICENSE in it. Treat the list as incomplete by default.
