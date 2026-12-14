# Trial 2 is paused. How to continue it.

Paused 2026-12-10 ~19:15 UTC at the user's request, at a circuit boundary.

## What was done

The driver (`bash ./run-rep-t2.sh`, pid 29266) was killed. Its running child, the
`runner.py` for circuit 1 of 10 (`bias_B1_beta_multiplier`), was deliberately LEFT ALIVE so
it could finish and write its summary. Killing it would have destroyed up to 4 in-flight
agent runs, each of which would leave a `model-attempt.started` marker with no journal row,
and `runner.py:141` aborts a resume on exactly that (it must then be adjudicated by hand,
never cleared in bulk).

Nothing else was started. Circuits 2 to 10 never began.

## How to continue

```bash
cd /home/saunak/Coursework/EECE7398/circuit-debugging-project/dataset-build/stage5-eval
nohup ./run-rep-t2.sh > /dev/null 2>&1 &
```

That is all. The script is idempotent at the circuit level: `batch_state.py` asks
`runner._compromised()` whether `--resume` still has work, so a circuit that finished is
skipped and one that did not is resumed with the identical command. Re-running the whole
script is the correct and only action.

## Check the state first

```bash
cd /home/saunak/Coursework/EECE7398/circuit-debugging-project/dataset-build/stage5-eval && for f in trial2-rep-*.json; do case "$f" in *.jsonl|*.schedule.json|*.experiment.json) continue;; esac; printf '%-46s ' "$f"; python3 batch_state.py "$f" 2>&1 | tr '\n' ' '; echo; done
```

COMPLETE means skip, INCOMPLETE means it will resume, ABSENT means it never ran.

## Usage, measured not guessed

With this analysis session idle, the experiment alone moved the 5-hour window about
**14 percentage points per hour** at `--workers 4`, and completes about **21 runs/hour**, so
228 runs is roughly 11 hours. That rate is sustainable: it reaches about 69% of a full
five-hour window and never hits the cap.

With the analysis session active it was about **49 pp/hour**. The difference is this
session's context being re-sent every turn (~242k tokens a turn; 100% of the window is
roughly 2M tokens, so a single turn here costs 5-10 points).

**Monitor trial 2 from a FRESH session, not this one.** A new session with a small context
costs a fraction of a point per question. Asking in the long-running analysis session costs
5-10 points a turn purely from carried history.

## What is already finished and safe on disk

- `trial2-complete-228-balanced.json` - 228/228 graded, 76 tasks fully paired.
  A 52/76, B 58/76, C 61/76; A vs C -11.84 pp, CI [-23.53, -2.22], p = 0.0225.
- `trial2-complete-228-balanced-diagnosis.json` and `DIAGNOSIS-FINDING-2026-12-10.md`.
- `PART2-EXTENSION-PLAN-2026-12-10.md`, `compare_trials.py`, `batch_state.py`.

None of it depends on trial 2. Trial 2 only adds the replication.
