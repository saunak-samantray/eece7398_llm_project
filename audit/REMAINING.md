# What is left

Three sources: the audit's own PARTIAL/FAIL rows (`AUDIT-REPORT.md`), the
proposal-fit findings (`PROPOSAL-FIT.md`), and the budget pilot's conclusion
(`../dataset-build/stage5-eval/BUDGET.md`).

Part 1 is done. Everything below is Part 2, the write-up, or a decision that
locks the moment held-out runs begin.

---

## 0. The thing that decides the others

**The held-out set is probably too easy to answer the research question.**

The pilot solved 4/4 in every condition — a ceiling. It could not tell A, B and
C apart. The reason is difficulty: three of four pilot instances were easy tier.

The current held-out set has the same problem, worse:

| | easy | medium | hard |
|---|---|---|---|
| whole dataset (84) | 42 | 23 | 19 |
| held-out now (33) | **21** | 9 | **3** |

**16 of the 19 hard instances sit in development.** Six of them are in
`bias_B1_beta_multiplier` alone — which is also the only bias reference, and
the family absent from held-out entirely.

So redrawing the split is not bookkeeping. It is the difference between an
experiment that can produce a result and one that probably repeats the pilot's
ceiling at nine times the cost.

| option | held-out | dev share | hard | runs | ~cost |
|---|---|---|---|---|---|
| leave as is | 33 | 61% | 3 | 297 | $267 |
| move `bias_B1` + `lb_opamp_47_9` | 52 | 38% | 10 | 468 | $420 |
| move `bias_B1` + `47_9` + `33_7` | 59 | 30% | 12 | 531 | $477 |

Cost from the pilot's measured $0.90/task. `lb_opamp_1_1` and `lb_opamp_8_7`
are locked to development — 14 real agent runs touched `1_1`, and the two are
complementary duals in one ancestry group. `filter_F1` is locked to it too, as
it embeds `1_1`.

Middle row is the recommendation: it hits the proposal's ratio, triples the
hard instances, and puts a bias reference in the test set.

**Decide before any held-out run. After one, none of this is available.**

---

## 1. Blocking — the project is incomplete without these

| | what | state |
|---|---|---|
| 1.1 | **Held-out three-condition evaluation.** The entire Part 2 result. | not run (`B20`) |
| 1.2 | **IEEE-format report.** Due Dec 15. | not started (`C5`) |
| 1.3 | **Push to GitHub.** No remote is configured. | local only (`C1`) |

Nothing else on this page matters if these three don't happen. Proposal window
for 1.1 was Dec 1–8, which starts tomorrow.

## 2. Must be frozen before the held-out run

| | what | why |
|---|---|---|
| 2.1 | The split decision above. | Locks the moment a held-out task runs. |
| 2.2 | **Hidden checks for the four circuits that have none.** 22 of 33 held-out instances are graded on corner compliance alone. Slew rate, PSRR, CMRR and ICMR are already measured by the op-amp decks and used by nothing. | A hidden suite changed after seeing results is not a hidden suite. |

## 3. Needs people, not code

| | what |
|---|---|
| 3.1 | **Explanation validity + Cohen kappa.** Two raters, stratified sample. `diagnosis.py` produces the sheet and computes kappa; the ratings themselves cannot be generated (`B15`). |

## 4. Corrections the report must carry

| | what |
|---|---|
| 4.1 | **Sources.** Rewrite to LOADBench + AnalogGym + project-authored. SGAnalog, Analog Design Bench and the HF set were screened and dropped — they contributed zero circuits (`A3`, `F3`). |
| 4.2 | **Split ratio**, if not redrawn: the proposal says one-third development; state what was built and why. |
| 4.3 | **Fuzzer scope.** No `duplicate` operator; stacks reach two, not three (`F7`). |
| 4.4 | **Per-design fault counts.** Four designs sit outside the stated band; `ref_R1_bandgap` has no combined fault (`F8`). |
| 4.5 | **Hidden-suite independence.** It shares one simulation run with the visible evaluator rather than using its own deck (`B6`). |
| 4.6 | **Two claims that cannot be evidenced:** that the hidden suite was frozen before any agent run (no version control existed then, `B5`), and that a different team member authored it (a statement about people, not files). |
| 4.7 | **Family coverage.** Half the dataset is two-stage op-amps; the multi-stage family has one circuit; no MFB band-pass, no Wilson or cascode mirror as standalone circuits (`F2`). |

## 5. Cheap

| | what |
|---|---|
| 5.1 | Carry `seed` into `dataset-release/dataset.json`. It is recorded during the build and dropped on release (`F11`). |
| 5.2 | Fix `AUDIT-PROMPT.md` rows A20 and A3 to quote the proposal rather than the Nov-27 status doc, and re-run `audit/report.py`. A20 currently passes a claim the proposal fails. |
| 5.3 | Decide whether to vendor or document ngspice 45.2 and the two SKY130 PDKs — 2.2 GB, not in the repo, nothing runs without them (`C3`). |

---

## Order

1. Decide the split (§0) — everything downstream depends on it
2. Add the missing hidden checks (§2.2)
3. Push to GitHub (§1.3) — cheap, and it starts the provenance trail
4. Run the held-out evaluation (§1.1) — the long pole, Dec 1–8
5. Rate explanations while runs are in flight (§3.1)
6. Write the report (§1.2), carrying §4
7. §5 whenever
