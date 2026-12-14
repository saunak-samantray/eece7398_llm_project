#!/usr/bin/env python3
"""Is a runner batch finished, or would --resume still have work to do?

A driver script cannot gate on `test -e <out>`. runner.py:613 writes <out> unconditionally
and only then raises SystemExit at :650, so <out> exists after a usage-limit abort
(LIMIT_ABORT=5 at runner.py:268), after Ctrl-C (:595) and after any FatalRunError (:314) --
every one of them with stub rows for the jobs that never ran. Gating on the file's existence
marks a half-finished circuit "done" and abandons paid work silently.

The question that actually matters is whether --resume would retry anything, and runner
already answers it: runner._compromised(). This calls that predicate rather than restating
its rules, because they are subtle (a usage-limited row counts as retryable only when it
shows no SPEND -- see runner.py and audit/test_compromised.py).

Prints one word and exits 0:
  ABSENT      no output and no journal: this is a fresh batch
  INCOMPLETE  rows are missing, or some row --resume would retry
  COMPLETE    every scheduled job has a row and none is retryable

COMPLETE does not mean every row is gradable. A run that spent money and was then cut off by
a 429 is NOT retryable by design, so a circuit holding one is COMPLETE here and needs a
deliberate second paid attempt instead. That is what run-balance-t1.sh is for.

  python3 batch_state.py trial2-rep-fan_smc.json
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import runner


def state(out):
    out = Path(out)
    journal = Path(str(out) + '.jsonl')
    sched = Path(str(out) + '.schedule.json')
    if not out.exists() and not journal.exists():
        return 'ABSENT', 'no output and no journal'
    if not out.exists():
        return 'INCOMPLETE', 'journal exists but no summary: batch died before writing it'
    rows = json.loads(out.read_text()).get('rows') or []
    retry = [r for r in rows if runner._compromised(r)]
    expected = len(json.loads(sched.read_text())) if sched.is_file() else len(rows)
    if len(rows) < expected:
        return 'INCOMPLETE', f'{len(rows)} rows of {expected} scheduled'
    if retry:
        return 'INCOMPLETE', f'{len(retry)} of {len(rows)} rows are retryable by --resume'
    ungraded = sum(type(r.get('verified_repair')) is not bool for r in rows)
    note = f'{len(rows)} rows, all scheduled jobs recorded'
    if ungraded:
        note += f'; {ungraded} not gradable and NOT retryable (needs a deliberate re-attempt)'
    return 'COMPLETE', note


if __name__ == '__main__':
    verdict, why = state(sys.argv[1])
    print(verdict)
    print(why, file=sys.stderr)
