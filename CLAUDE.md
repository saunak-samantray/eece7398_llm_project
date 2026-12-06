# Working rules for this repository

EECE 7398 Topic 3. A circuit-debugging benchmark: 780 reversible faults injected into 10
analog circuits that were verified to pass every specification at nine supply-and-temperature
points first. Part 2 evaluates an agent under three feedback conditions (A no simulator,
B raw values, C pass/fail table) on the same tasks, paired.

Every number here ends up in a paper. A confident wrong claim is worse than no claim.

## Say it in plain words

No abbreviations, no back-references, no bluff. Explain things as if to someone who knows
circuits but not this codebase. If a thing is uncertain, say so and say how uncertain.

## Verify, never assert

Before telling anyone a dataset change is fine, run the repository's own checks:

```bash
python3 audit/verify_dataset.py
cd dataset-release && python3 -I verify.py
```

Measure their exit status directly, not through a pipe — `cmd | tail` reports `tail`'s status.

Do not write a new checker for something these already cover. On 2026-12-06 two hand-written
dataset checkers produced 14 and then 209 false mismatches (a SPICE value read as a node, a
quoted expression shattered by `split()`, instances counted twice), while the repository's own
verifier found the one real problem: ten `evaluator.py` checksums left stale in
`DATASET-MANIFEST.json` after the files were edited.

Every claim names a file and line, or a command and its output. "The conditions differ" is
worthless; the access line read out of the handed-out `TASK.md` is not.

## Watch progress, not liveness

A living process is not a working one. Check a number that must move — rows in the journal,
instances graded — not that a pid exists. A watcher that only proved the driver was alive let
the machine idle 3.5 hours on 2026-12-06 while the driver sat in a deadlock.

## Three traps that have each cost hours here

**Never edit a file a process is executing.** Bash reads a script by byte offset, so editing a
running `.sh` makes it resume mid-line on whatever text now sits at that offset. Write a new
file and hand over.

**Never `pgrep -f` or `pkill -f` a pattern that appears in the command doing the search.** The
searching shell's own command line contains it, so the pattern matches itself. Wait on a PID.
This caused the 3.5-hour deadlock and then killed the searching shell twice more.

**`--split` defaults to `development`, which is 4 circuits of 10.** Always pass `--split all`.
The development / held-out division is construction history and is not a division of the
released dataset; see `audit/SPLIT-CLEANUP-AFTER-TRIAL2.md`.

## Before anything that spends money or changes a result

Get an adversarial review of the change first, and make the reviewer read the code rather than
the comments. On 2026-12-06 a review found that a patch premised on "a rate-limited run costs
nothing" was wrong — `agents.py:197` sets `partial=bool(usage.get('tokens_total'))` precisely
because an agent can work, submit candidates, and only then be cut off. Three runs described
as empty had in fact spent $4.79 across 18 turns.

A `model-attempt.started` marker exists so a second paid attempt cannot silently replace a
first. The runner never deletes it. Never clear markers in bulk; a task with a `graded/`
directory holds a real measurement and must not be re-attempted.

## Running the experiment

`dataset-build/stage5-eval/TRIAL2-HANDOFF.md` holds the commands. One circuit per `--out` and
per `--run-root`; `--resume` means "continue this exact command after an interruption" and
nothing else. Do not merge circuits into one command: `--instances` filters by name across all
of them and names repeat between circuits. `audit/check_handoff.py` checks all of this.
