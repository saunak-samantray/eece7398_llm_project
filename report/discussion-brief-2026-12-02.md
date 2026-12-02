# Project discussion brief — 2 Dec 2026

12 minutes. Order is reversed, so later teams go first; be ready early.

## What you have

| | what it is | when to use it |
|---|---|---|
| **Short deck**, 9 slides | the 12-minute talk | present from this |
| **Full deck**, 33 slides | every design decision, with schematics | questions you can't answer from the short deck; source material for the report |
| **Reference page** | all 10 circuits, all 4 fault types, the code map | your own understanding; hand to a teammate who needs to come up to speed |

All three are private until you share them from each page's Share menu.

---

## The one sentence

> A frontier agent verifiably repairs **97% of these faults**, and simulator access changes
> neither the rate nor the error profile — because every fault in the dataset is visible by
> reading the netlist. We can say precisely what would change that, and we have shown it is
> buildable.

If you say nothing else, say that.

---

## Timing

| min | slide | what lands |
|---|---|---|
| 0:00 | cover | the question, in one line |
| 0:45 | status | **both deliverables built**, report is what remains |
| 2:15 | benchmark | 84 faults, guaranteed reversible, guaranteed to break something |
| 3:45 | experiment | one task set, one budget, only feedback differs |
| 5:00 | **result** | 96 / 98 / 96 — no separation |
| 6:30 | **validity** | the oracle; three "findings" that were artefacts |
| 8:30 | why | the faults are blatant; complexity is irrelevant |
| 10:30 | fix | subtle distributed faults, with the measurement |
| 11:30 | next | 14 days, what we will claim |
| 12:00 | — | questions |

The two slides that carry the talk are **result** and **validity**. If you fall behind, compress
`benchmark` and `experiment` — they are setup, and the audience has seen them before.

---

## Numbers to have cold

| | |
|---|---|
| circuits / fault instances | 10 / 84 |
| candidates generated → accepted | 131 → 84 |
| split | 4 circuits (32) development, 6 circuits (52) held-out |
| trial 1 | 156 runs, **0** infrastructure failures, $139.29 |
| verified | A 50/52 · B 51/52 · C 50/52 |
| by tier | easy 82/87 · medium **39/39** · hard **30/30** |
| the 5 failures | 3 timeouts, 2 genuine wrong repairs |
| budget headroom | median 186 s of 900 · median 41k tokens of 120k |
| cost by condition | A $40.03 · B $51.60 · C $47.65 |
| oracle | **52/52** held-out instances provably solvable |
| complexity correlation | **r = +0.10** (device count vs success) |
| one vs two faults | 123/126 (98%) vs 28/30 (93%) |
| subtle probe | 3 × 1.5× changes, each harmless alone → fails phase margin |

---

## Questions you will get

**"Isn't a null result a problem?"**
No — an *unexplained* null would be. We have a mechanism (the faults are readable), we measured
the obvious confound (complexity, r = +0.10), and we proved the instrument works (oracle 52/52).
The result is that this benchmark cannot separate the conditions, and we know exactly why.

**"Why did you only test 52 of your 84 instances?"**
The other 32 are the development split. The time and token budgets were derived from a pilot on
one of them, so scoring there would be circular — we would be measuring on data we fitted to.

**"Why not just use harder or bigger circuits?"**
We checked. Device count does not predict success: r = +0.10, and it is *positive*. Our
39-device bandgap scored 15/15; our 10-device bias circuit scored 24/24. Complexity is not
difficulty. The lever is findability, not size.

**"How do you know your grader is correct?"**
The oracle test: apply the exact inverse patch, which is a perfect repair by construction, and
confirm it verifies. It passes 52/52. It failed 11/11 on one circuit last week, which is how we
found that a hidden limit was unreachable.

**"What changed since the last review?"**
We ran the experiment end to end, discovered six defects in our own harness, found that three
apparent findings were artefacts of them, fixed everything, and re-ran. Trial 1 is now complete
and valid.

**"Three of your findings were wrong — how do we trust the rest?"**
Because of how they were caught. The oracle is an independent check that does not depend on
agent behaviour at all, and it is now run over every instance. The three artefacts were found by
that check, not by us noticing something looked odd.

**"Is 97% just because Claude is good, or because the tasks are easy?"**
Both, and they are separable. The agent used a fifth of its time budget and a third of its token
threshold — it was never strained. That is evidence about the tasks, not the model.

**"What would you do with more time?"**
The subtle-fault experiment, first. It is the only remaining work that could change the
scientific answer rather than tighten an error bar.

---

## Say it this way, not that way

| avoid | say |
|---|---|
| "the experiment didn't work" | "the conditions did not separate, and we know why" |
| "we had a lot of bugs" | "we validated the instrument and it caught three false findings" |
| "we ran out of credits" | "the agent CLI hit an account rate limit mid-run; the harness now detects and excludes those" |
| "we think the faults are too easy" | "the faults are large perturbations — 4× to 10× — so reading beats measuring" |
| "we might add harder circuits" | "complexity does not predict difficulty; we measured it" |

---

## Before you walk in

- [ ] Fill `[Team N]` and member names on the cover slide
- [ ] Decide who presents which section; `validity` needs your most confident speaker
- [ ] Share the deck link with your team — **it is private until you share it** from the
      page's Share menu
- [ ] Oakland members on Zoom: confirm they can see the shared screen before you start
