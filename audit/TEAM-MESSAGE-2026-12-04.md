# Team message — 4 December 2026

Paste-ready for the group chat. Everything in it is checked against the repo; the figures are
recomputed from `dataset-build/stage5-eval/oracle-check-2026-12-04/`, not copied from notes.

---

Jingshu — the oracle check is done, including the 52-task cohort we'd been putting off. It ran
overnight and came back clean.

**All 97 tasks now pass.** Perfect repairer 97/97, do-nothing 0/97, 194 rows, zero infrastructure
errors. Broken out:

| cohort | tasks | perfect repairer | do-nothing |
|---|---:|---:|---:|
| subtle | 29 | 29 / 29 | 0 / 29 |
| blatant3 | 16 | 16 / 16 | 0 / 16 |
| original (the held-out 52 from trial 1) | 52 | 52 / 52 | 0 / 52 |
| **total** | **97** | **97 / 97** | **0 / 97** |

The 52-task run took about 2 hours, not the 19 I'd estimated — the slow circuit parallelises much
better than I expected. No model calls, so it cost nothing from the account.

**Your fix is confirmed on the circuit that was unpassable.** `lb_opamp_47_9` verifies 11 of 11.
Its supply current reads 0.00920212 A against the recalibrated 0.0184 A limit. That means the
9.2 mA number we're putting in the report is backed by a live grading now, not carried forward
from an old note.

I ran the counts off the raw per-row files rather than trusting the runner's own "accepted" line.
They agree.

Everything is pushed to `main`. The evidence is in
`dataset-build/stage5-eval/oracle-check-2026-12-04/`, with a README recording the exact commit
tested, the environment, and where the run deviated from the written procedure.

**One correction, and it's mine.** I flagged the Tow-Thomas filter a couple of days ago as passing
its hidden offset check by about 1%, and said it looked like the same defect that made
`lb_opamp_47_9` unpassable. That was wrong in both halves, so please drop it:

- It measures **0.000245 V** against a 0.02 V limit — it clears by a factor of 80. The 0.019755 I
  quoted is the *margin* the log prints, not the measurement. I read the summary line and never
  opened the number under it.
- I also said the limit didn't follow our stated rule. It follows a rule I hadn't read:
  `hidden_tests.FLOOR` sets an absolute 20 mV floor for this quantity, because doubling a
  near-zero worst value gives a hair trigger a sound repair would trip on simulator noise.

Nobody needs to chase it. What's left is smaller and points the other way — that check is lenient,
not tight, so it probably catches nothing the visible specs don't already reject. I've written it
up in the report's disclosures section and logged the retraction in the self-audit rather than
editing it out.

**What I need back, in rough order of urgency:**

1. **A second human rater — today.** The proposal promises explanation validity rated independently
   by two people with Cohen's kappa. The scoring code, the stratified sample and the kappa
   calculation all exist; the rating itself doesn't. Jingshu has volunteered as one. Pratosh, can
   you take the second? It's hours of work, not minutes, and nothing else is blocked on code.
2. **Sign-off on the task wording (C5).** The task says "find *the* fault", singular, while 53 of
   the 69 new instances carry two or three. An agent that finds one and stops has followed its
   instructions and still fails. Proposed replacement is in
   `audit/DECISIONS-DRAFT-2026-12-04.md`. This one gates the experiment restart — nothing else can
   start until it's frozen.
3. **The other seven decisions** in that same file (C1–C4, C6–C8). They're drafted with the
   reasoning; they need agreement, not authorship.
4. **PR #3.** PR #2 is merged — thanks Pratosh, `results.tex` and the stats/failure-analysis code
   are on `main` now. PR #3 (the harness fixes) is the one still open; it merges cleanly and the
   merged code has been run here and passed. It is additive — zero files deleted — so one
   `git revert` undoes it.
5. **Pratosh:** `combined` still needs adding to the task diagnosis schema before the subtle run.
   The category list shown to the agent has no word for a combined fault.

**Pratosh — `results.tex` is not wired into `main.tex` yet.** The macros and the seven tables are
all there, but nothing `\input`s them, so none of it reaches the PDF. I left that alone rather than
guess where the tables belong and what prose goes around them. Say the word and I'll wire it, or
take it yourself.

**One thing we should decide together:** trial 1 ran with the leaky task titles and the
`* removed <component>` markers still in the netlists. After the merge those are gone, so post-fix
results can't be pooled with trial 1. Do we treat trial 1 as a baseline to contrast against, or
re-run it? That changes what goes in the results section.
