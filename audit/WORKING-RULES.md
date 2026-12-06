# Working rules

Written 2026-12-06, from mistakes actually made on this project, not from general
caution. Each rule names the failure it prevents. `audit/preflight.py` enforces the
mechanical ones; the rest are habits.

## 1. Never state a cause you have not reproduced

I told a teammate that five failing tests were caused by a stale build folder, without
running the tests. Three of the five were a bug I had introduced an hour earlier. The
claim was confident, specific, and wrong, and it was sent to another person.

Before saying "X is caused by Y": run the thing, read the actual error, and quote it.
If there is no output to quote, the sentence starts with "I think" or it does not get
written.

## 2. After a merge, re-run everything the merge could reach

Resolving a merge is writing new code, and it gets tested like new code. Twice this
project merged a branch and shipped a break: once a deleted task template, once a leak
guard that fired on every deletion fault.

A merge is not finished when it has no conflict markers. It is finished when the test
suite has run on the merged result.

## 3. When something underneath changes, re-verify what sits on top

Commands for 76 benchmark tasks were generated, verified, and sent. A merge then
replaced the runner those commands targeted, adding three required flags. The commands
were already in other people's hands and would have failed on the first line.

Anything handed to another person is a dependency. When its foundation moves, check it
again or withdraw it.

## 4. Validate the untested case, not the convenient one

Of 76 sampled tasks, 65 came from code paths never exercised before. The first
validation run picked one of the other 11 - the only cohort already proven. It passed,
and proved nothing.

Pick the case most likely to fail. A green light on the easy path is not evidence.

## 5. Measure the filesystem; do not estimate from a log

A build looked stalled for 80 minutes because its log buffers. Counting result files
and directory timestamps gave a real throughput number and an ETA that was four hours
different from the guess.

When the machine can be asked, ask it.

## 6. Kill parents before children, then verify with ps

Killing a worker left its evaluator processes reparented to init, still spawning
simulators and still competing for the machine. An earlier mistake killed a queue
script in the wrong order and started two heavy jobs on top of each other.

Stop the supervisor first, then the workers, then confirm by listing processes - not by
assuming the signal worked. Beware `pgrep -f` matching your own command line.

## 7. Never write to files a background job is writing

The freeze step rewrites the same cohort files the build appends to. Those two must
never overlap, or hours of simulation are lost to a clobbered write.

Check what is running before writing anything it owns.

## 8. Generate artifacts from a seeded script, never by hand

The task sample, the per-person split and the handoff commands are all produced by one
script with a fixed seed. Anything typed by hand drifts from what it claims to be.

## 9. Destructive and outward-facing actions get confirmed

Pushing, deleting build output, sending messages, and spending someone's budget are not
reversible by me. They get asked about, with the specifics stated.
