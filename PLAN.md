# Plan

Rewritten 30 November 2026, after the question "what is actually stopping us?"

The honest answer was: **not much.** The first version of this plan spread work across a
calendar because the proposal had a calendar. The real dependency graph is much flatter.
Most of what was scheduled for Dec 1–8 had no reason to wait, and has now been done.

## What genuinely blocks us

Four things. Everything else was ours to do today.

| blocker | why it is real | when it clears |
|---|---|---|
| **Hidden-check calibration** | Simulating 10 references over 9 points each. Compute-bound; cannot be hurried. | running now |
| **The held-out run** | 156–468 real agent runs. Wall-clock and money, ~$140 for one trial, ~$420 for three. | after calibration |
| **Two human raters** | Explanation validity is rated correct / partial / incorrect by two people. No code supplies it. | needs a calendar slot |
| **The presentation date** | Dec 9 or 11, fixed by the course. | fixed |

That is the whole list. Nothing else is waiting on anything.

## Done today, because nothing was stopping it

- **`runner --trials`** — the proposal promises three trials and the runner had no way to
  repeat a job. Trials are now the outermost loop, so trial 1 completes across every
  instance before trial 2 begins anywhere.
- **`seeds` in the released record** — the last field the proposal listed and the release
  did not carry.
- **`setup.sh`** — audit `C3`. `check` reports what a fresh machine is missing, `ngspice`
  builds the simulator, `verify` simulates a reference over all nine points. Verified
  passing.
- **`report/main.tex`** — everything that does not depend on results: introduction, related
  work, all of benchmark construction, all of evaluation design, limitations, and the three
  corrections the data forced on the proposal. Twelve `\PENDING{}` markers for the rest.
  `numbers.tex` is generated from `dataset.json`, so the text cannot drift from the artefact.
- Earlier today: the split redraw, the audit fix, `LICENSE` and `NOTICE.md`.

## What is left, and what it waits on

| | item | waits on |
|---|---|---|
| ☐ | Freeze hidden limits; verify 10/10 references pass; re-run audit | calibration |
| ☐ | Smoke test: one development instance x 3 conditions, real agent, new checks live | hidden limits |
| ☐ | Held-out trial 1 — 156 runs, ~$140 | smoke test |
| ☐ | Held-out trials 2 and 3 — 312 runs, ~$280 | trial 1; **this is the cut line** |
| ☐ | Automatic diagnosis scoring | results |
| ☐ | Explanation rating, Cohen's kappa | results + two people |
| ☐ | Fill the 12 `\PENDING{}` markers | results |
| ☐ | Compile the report — no LaTeX toolchain here, use Overleaf | the markers |
| ☐ | Presentation | Dec 9 or 11 |
| ☐ | Push to GitHub | nothing — deferred by choice |

## The sequencing decision that still matters

**Trial 1 everywhere before trial 2 anywhere.** The runner now enforces it. A complete
one-trial picture of all 52 instances in all 3 conditions is worth more than three trials on
a third of them, and it means that from the moment trial 1 finishes there is always a
reportable result. Trials 2 and 3 buy error bars; trial 1 decides whether there is anything
to put bars on.

If quota or time runs short, drop trial 3, then trial 2 on the easy tier. Never drop
instances.

## The risk that is not a schedule risk

The experiment may return no difference between conditions. All three scored 4/4 in the
development pilot. The held-out set is better now — 10 of 19 hard faults instead of 3 — but
it is still mostly easy.

The analysis is therefore fixed in advance, and already written into the report:

1. **Report by difficulty tier, never pooled.** A pooled number is dominated by instances
   every condition solves and reads as "no difference" when the honest statement is "no
   difference on tasks this easy."
2. **Cost is a result.** In the pilot, condition C reached the same outcomes in about
   two-thirds the wall time and tokens. If success rates tie, that is still a measured
   difference in what structured feedback buys.
3. **It is written down now, before the data exists.** That is the only thing separating a
   negative finding from an excuse.

## A note on the first version of this plan

It had four days of work that needed no waiting, and it omitted two things entirely: that
`runner.py` could not do repeated trials at all, and that a presentation is due. A schedule
is not a dependency analysis, and it is worth asking of any remaining date what would break
if it were today.
