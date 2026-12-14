# Trial 2: 33 attempt markers adjudicated, resume under way (2026-12-12 16:04 UTC)

## What was blocking
A usage-limit cut-off left 33 `model-attempt.started` markers (runner.py:160) on cells whose
agent never ran. `batch_state.py` asks `runner._compromised()`, which calls a usage-limited
row with no spend retryable, so the driver resumed; the runner then hit the marker guard at
`runner.py:141`, raised `FatalRunError`, set STOPPED (runner.py:304) and locked one more cell
per pass. **The completion gate greenlights a resume the runner always refuses.** Worth a
sentence in the methods section.

## What was done
`adjudicate_markers.py --apply` renamed (never deleted) 33 markers to
`model-attempt.started.adjudicated-2026-12-12` and wrote an `adjudication-record.json` beside
each. Six-point gate, every field read from the cell's own files:

1. `usage_limited` true, `api_error_status == 429`, `partial` false
2. tokens_total / in / out / **cache_read** PRESENT and 0
3. `cost_usd` PRESENT and 0, `models` null
4. no `raw` key — `agents.py:150-168` falls back to a raw blob when stdout will not parse,
   and an unparsed envelope means spend is UNKNOWN, not zero
5. `duration_ms` present and < 2000
6. `graded/electrical-grade.json` `candidate_id == 0`, exactly one candidate in history

Result: **33 adjudicated, 0 refused, 94 dispatched cells had no marker.**
101 markers remain on disk, all on cells `--resume` does not dispatch. `check_blocking.py`
confirms blocking = 0.

## Two corrections to earlier notes
- **`graded/` does NOT prove a measurement.** `runner.py:208` computes it for every job past
  the workspace build and `runner.py:226` writes it unconditionally on
  `candidates.snapshot(live)` — candidate 0, the untouched faulty netlist, when the agent
  never submitted. All 134 evidence dirs have `graded/`. The usable test is zero spend plus
  `candidate_id == 0`.
- **Empty `calls`/`events` in `candidate-history.json` proves nothing.** `read_task` leaves no
  row, so an agent could read, think expensively, submit nothing and leave both empty. The
  proof is the parsed CLI envelope with zero input, output and cache-read tokens.

## Ceiling: 219 of 228, not 228
- **3 cells lost to real spend** (rows not compromised, so carried at runner.py:580, never
  re-dispatched): lb_opamp_43_9/wr-rail-bulk-XNormalTransistorNmos12-sourcePmos/C ($0.567);
  lb_opamp_47_9/sb5-subtle-3/B ($2.153); lb_opamp_47_9/sb7-subtle-3/B ($1.400).
- **6 cells abort-locked** by three blind relaunches on 2026-12-11 before the real error was
  read out of `infra_error`. `runner.py:302-317` writes the abort row with `agent='claude'`,
  and `_compromised` then returns False via the real-agent guard (runner.py:383). Clearing the
  marker does not free them. Recovering them needs a change to `_compromised` plus its own
  adversarial review and a new case in `audit/test_compromised.py`. Recommend reporting them
  as infrastructure failures: trial 1's published 228 is untouched (those rows are all trial 1).
  `filter_F1_sallen_key_lp4/{rb5-param-passive-cap,rb6-param-passive-res,sb3-subtle-1}/A`
  `ref_R1_bandgap/{fz2-structural,np-xmp1,np-xmp2}/A`
- So `merge_trial2.py --expect 228` will need reconsidering.

## Caveat for the writeup
The 127 cells being run now skew hard by condition — **A 23, B 9, C 1** among the 33 blocked —
because the limit landed in a condition-A block. Per-condition numbers taken from the current
`trial2-rep-*` files before this run finishes are biased. Also: these cells were attempted in a
different 5-hour window from their pair-mates.

## Running now
`supervise-t2.sh` (pid 75818, 20 h deadline) loops: probe CLI -> adjudicate zero-spend markers
-> `check_blocking.py` (abort 4 if a PAID marker blocks a dispatched cell) -> `run-rep-t2.sh`.
Sleeps 900 s and retries when the CLI refuses, so a usage cap pauses rather than ends the run.
Watch `python3 progress.py` (banked rows, 101 at launch, 228 ceiling 219), not a pid.

Known bug in the superseded `run-rep-t2-six.sh`: its verbatim `grep` extraction never adds
`--resume`. Use `run-rep-t2.sh`, which appends it at line 47.
