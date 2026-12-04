# Prospective decisions C1–C8 — draft for team approval

Drafted 4 December 2026 against `docs/harness-fixes/POLICY_DECISIONS.md` on
`jingshu/harness-fixes`, document SHA-256 `a6c20a45a05fa053b025ba348a8c0b9c7f0015fd0ee7dcb9e7e607b429aafb2f`.

**Nothing here is decided.** Each row is a proposed text for the experiment owner to approve,
amend or reject. Where the draft simply accepts Jingshu's recommendation it says so; where this
project's own data argues for something, the evidence is given.

Scope: the restarted subtlety experiment and anything after it. **Trial 1 stays as recorded.**

---

## C5 — Task wording · the one that cannot wait

**Proposed decision.** Replace the singular wording with neutral language that does not state how
many faults exist, and freeze it across all three conditions before any further run.

Current text, in `task_builder.py`:

> A fault was introduced into the circuit below. It still simulates, but it no longer meets its
> specification. **Find the fault and repair it.**

**Why this is not cosmetic.** 53 of the 69 new instances carry two or three faults (17 carry two,
36 carry three); 36 of them are held out. The task tells
the agent there is one. An agent that finds one fault and stops has followed its instructions and
still fails.

**The evidence, stated at its real strength.** Across the stopped run's **45 rows on multi-fault
instances** the agent made **one edit or fewer in 32 of them**, against a budget of five. (45 rows,
not 45 instances — an earlier draft of this file confused the two.) Recounted from
`dataset-build/stage5-eval/trial-subtle-2026-12-02.json.jsonl`: 6 rows with no edit, 26 with one,
12 with three, 1 with four. That is consistent with the singular wording,
but it is **not proof** — those runs are also the subtle ones, so difficulty and wording are
confounded. The restart with corrected wording is what separates them.

**Proposed replacement:** *"One or more faults were introduced into the circuit below. It still
simulates, but it no longer meets its specification. Find and repair every fault."*

Pilot on development circuits and freeze before the held-out run.

---

## C4 — Required diagnosis schema

**Proposed decision.** Add `combined` to the schema the agent is shown, enforce the schema at
submission, and keep electrical grading independent of whether the diagnosis parsed.

The agent is currently given:

```
"category": "connectivity|structural|parameter"
```

`combined` is missing, yet 16 of the original 84 instances and 53 of the 69 new ones are combined
faults. The agent cannot label them correctly because the vocabulary does not contain the right
word. This is the task-side half of the scorer bug Pratosh found, where combined faults always
scored zero on category.

Granting Pratosh's request. Incomplete diagnosis records should be reported, not silently dropped
from the diagnosis metrics.

---

## C8 — Which denominator is the headline

**Proposed decision.** Publish **both** the scheduled and the evaluable rate, with numerators and
the reasons for every missing row. Use **scheduled** as the primary endpoint.

**What this costs us, honestly.** The stopped subtlety run scheduled 135 and produced 60 rows, of
which 33 are valid measurements. On a scheduled denominator that reads far worse than on an
evaluable one. That is the point: a single percentage can hide differential missingness, and ours
is not evenly spread.

Accepting the recommendation, including the part that is unflattering.

---

## C1 — A timeout or model failure with no accepted edit

**Proposed decision.** Record the unedited baseline measurement separately, give no repair credit
for an unchanged circuit, and publish the attempted-slot count.

We have concrete cases: four timeouts in trial 1, and runs in the subtlety set that recorded zero
edits. Without this rule an unchanged circuit could be scored as if the agent had done something.

Accepting as recommended.

---

## C2 — Grader timeouts that depend on the candidate

**Proposed decision.** Regrade the identical stored bytes on an unloaded host. Preregister that a
timeout reproducible on an idle machine counts as a failure, and that a timeout under load stays
unresolved. **Never re-run the model to recover a grading failure.**

Relevant to us: `fan_smc` takes roughly 46 minutes for one grading and is where trial 1's timeouts
landed. This separates a genuinely hard submission from a loaded machine.

Accepting as recommended.

---

## C3 — A measurement reservation lost to infrastructure

**Proposed decision.** Keep the charge. Report infrastructure and interrupted calls separately.
No refunds until a symmetric rule is agreed.

A refund would quietly give B and C more information than the budget allows. Conservative and
right.

Accepting as recommended.

---

## C6 — Returning to an earlier candidate

**Proposed decision.** Allow explicit selection of a previous candidate only under a documented
edit cost, and never grant a fresh measurement of a candidate already measured.

Without the second half, an agent could buy extra measurements by resubmitting a comment-only
change.

Accepting as recommended.

---

## C7 — What the token threshold counts

**Proposed decision.** Count input, cache creation and output toward the 120,000 monitored
threshold. Report cache reads separately. Disclose rows where usage is missing. The threshold
stays monitored, not enforced.

**Disclosure we already owe:** trial 1's token data is incomplete — 51 of 52 rows in A and B, 50 of
52 in C. The report must say so rather than present medians as if coverage were complete.

Accepting as recommended, with that disclosure attached.

---

## Sign-off block to fill in

```
Decisions C1–C8 approved as drafted, with amendments noted above.
Source document : docs/harness-fixes/POLICY_DECISIONS.md
Document SHA-256: a6c20a45a05fa053b025ba348a8c0b9c7f0015fd0ee7dcb9e7e607b429aafb2f
Cohort          : restarted subtlety experiment, held-out, 45 instances x 3 conditions
Applies from    : ____________
Approved by     : ____________  date ____________
                  ____________  date ____________
Trial 1 counts are preserved as recorded and are not reinterpreted under these rules.
```

Also to be recorded at sign-off, per the source document: the exact model, effort and thinking
settings, CLI build, authentication route and edit whitelist.

---

## What changes if these are approved

**Before the restart:** the task wording changes (C5) and `combined` enters the schema (C4). Both
are code changes in Jingshu's files.

**In the report:** both denominators are published (C8), the incomplete token coverage is
disclosed (C7), and timeouts are accounted for explicitly (C1, C2).

**Not affected:** trial 1, which stays exactly as recorded.
