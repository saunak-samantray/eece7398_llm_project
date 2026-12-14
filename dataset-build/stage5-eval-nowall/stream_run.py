#!/usr/bin/env python3
"""Run the agent CLI and keep a timestamped record of everything it emits.

Why this exists
---------------
stage5-eval runs the CLI with `--output-format json`, which prints one object when the run
ENDS. A run killed at the wall therefore prints nothing, and its row is written with
turns=None, tokens=None, cost=None. In the 228-run trial that lost the accounting of all 25
timed-out runs: every one of them reports 0 turns, 0 tokens and $0.00 despite having worked
for the full 900 s. The recorded $142.27 total is an undercount by exactly those runs.

`--output-format stream-json --verbose` prints one JSON object per line as the run proceeds,
ending with the same `{"type":"result", ...}` envelope the json format emits. Reading that
stream line by line and writing it to disk as it arrives means a killed run still leaves:

  * every assistant turn it completed, with that turn's token usage,
  * the wall-clock offset of each line, so per-turn timing is recoverable,
  * the partial-usage total, so a cut run's spend is measured instead of lost.

This module only transports and timestamps. It does not interpret the CLI's schema beyond
`type` and `message.usage`; agents.py decides what a line means.

Process containment follows proc.run_contained: start_new_session so a timeout can signal the
whole group, because the CLI spawns simulate.py which spawns ngspice, and an orphaned ngspice
holds a core for the rest of the batch.
"""
import json
import os
import signal
import subprocess
import threading
import time
from pathlib import Path


def _killtree(p):
    """proc.py's _killtree. Duplicated rather than imported so this module stands alone."""
    try:
        os.killpg(p.pid, signal.SIGTERM)
        try:
            p.wait(timeout=2)
        except subprocess.TimeoutExpired:
            pass
        os.killpg(p.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _pump(stream, sink, t0, trace, lock):
    """Read one stream to EOF, recording each line with the offset at which it arrived."""
    try:
        for line in stream:
            at = round(time.monotonic() - t0, 3)
            sink.append((at, line.rstrip('\n')))
            if trace is not None:
                with lock:
                    trace.write(json.dumps({'at_s': at, 'line': line.rstrip('\n')}) + '\n')
                    trace.flush()        # a killed run must still leave a complete trace
    except (ValueError, OSError):
        pass                              # the pipe was closed under us by the kill


PAID_OPT_IN = 'NOWALL_ALLOW_PAID'


def from_completed(p, timed_out=False, wall_s=0.1):
    """Build a run_streaming() result from a subprocess.CompletedProcess.

    The unit tests fake the CLI by patching a seam and handing back a CompletedProcess.
    They patched agents.run_contained, which agents.py no longer calls; this is the
    replacement seam, so a test keeps faking the CLI instead of launching it.
    """
    return dict(returncode=p.returncode, timed_out=timed_out, wall_s=wall_s,
                stdout=[(0.0, line) for line in (p.stdout or '').splitlines()],
                stderr=p.stderr or '')


def run_streaming(cmd, cwd, env, timeout, trace_path=None):
    """Run cmd to completion or to `timeout` seconds, whichever comes first.

    Returns a dict with:
      returncode  the exit status, or None if the run was killed at the wall
      timed_out   True when the wall was reached
      wall_s      measured wall time, whatever the outcome
      stdout      list of (offset_seconds, line) for every stdout line that arrived
      stderr      the child's stderr as one string
    Never raises TimeoutExpired: a timeout is a measurement here, not an error.
    """
    # This is the only place a paid agent is launched. A test that patches this function
    # never reaches here; a test that forgets to is refused rather than billed. Five of the
    # suite's tests patched agents.run_contained, which agents.py no longer calls, and so
    # launched the real CLI against real credentials before this guard existed.
    if os.environ.get(PAID_OPT_IN) != '1':
        raise RuntimeError(
            f'refusing to launch the agent CLI: {PAID_OPT_IN} is not set to 1. '
            'run-nowall-pilot.sh sets it for a real run; tests must patch '
            'stream_run.run_streaming (see from_completed) instead of launching.')
    trace = open(trace_path, 'w') if trace_path else None
    lock = threading.Lock()
    out, err = [], []
    t0 = time.monotonic()
    p = subprocess.Popen(cmd, cwd=str(cwd), env=env, text=True, errors='replace',
                         stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         start_new_session=True)
    to = threading.Thread(target=_pump, args=(p.stdout, out, t0, trace, lock), daemon=True)
    te = threading.Thread(target=_pump, args=(p.stderr, err, t0, None, lock), daemon=True)
    to.start(); te.start()
    timed_out = False
    try:
        p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        _killtree(p)
        try:
            p.wait(timeout=30)
        except subprocess.TimeoutExpired:
            pass
    finally:
        # Give the readers a moment to drain whatever the kernel still holds in the pipes,
        # then stop waiting on them: after a SIGKILL the write ends are gone and they end.
        to.join(timeout=10); te.join(timeout=10)
        if not timed_out:
            _killtree(p)                  # same cleanup proc.run_contained does on success
        if trace is not None:
            trace.close()
    return dict(returncode=(None if timed_out else p.returncode),
                timed_out=timed_out,
                wall_s=round(time.monotonic() - t0, 1),
                stdout=out,
                stderr='\n'.join(line for _, line in err))


def parse_stream(lines):
    """Turn the recorded stdout lines into (result_envelope, turn_records).

    `result_envelope` is the CLI's final `type == "result"` object, or {} when the run was cut
    before it printed one. `turn_records` is one entry per assistant message that arrived,
    each carrying the offset at which it landed and that message's own usage counters, so a
    cut run still accounts for the work it did.
    """
    envelope, turns, seen_ids = {}, [], set()
    for at, line in lines:
        line = line.strip()
        if not line or not line.startswith('{'):
            continue
        try:
            j = json.loads(line)
        except Exception:
            continue
        if not isinstance(j, dict):
            continue
        kind = j.get('type')
        if kind == 'result':
            envelope = j                  # the last one wins; there is normally exactly one
        elif kind == 'assistant':
            msg = j.get('message') or {}
            # The CLI prints one assistant line per CONTENT BLOCK of a single API response,
            # and every one of those lines repeats that response's usage object. Counting per
            # line inflated tokens by 2.42x on a transcript measured here (266 lines carrying
            # usage, 161 distinct message.id). One record per message.id, at the offset of the
            # first line that carried it.
            mid = msg.get('id')
            if mid is not None and mid in seen_ids:
                continue
            if mid is not None:
                seen_ids.add(mid)
            u = msg.get('usage') or {}
            turns.append(dict(
                message_id=mid,
                at_s=at,
                input_tokens=u.get('input_tokens'),
                cache_creation_input_tokens=u.get('cache_creation_input_tokens'),
                cache_read_input_tokens=u.get('cache_read_input_tokens'),
                output_tokens=u.get('output_tokens'),
                model=(j.get('message') or {}).get('model'),
                stop_reason=(j.get('message') or {}).get('stop_reason'),
            ))
    return envelope, turns


def partial_usage(turns):
    """Token totals recoverable from the turns alone, for a run with no result envelope.

    Counts input + cache-creation + output, matching agents.py's rule that cache READS are
    reported separately because they are billed differently. Returns None for a total whose
    parts were not all reported, rather than a number that silently omits a turn.
    """
    def total(key):
        vals = [t.get(key) for t in turns]
        return sum(v for v in vals if isinstance(v, int)) if vals else 0
    if not turns:
        return dict(turns=0, tokens_in=None, tokens_out=None, tokens_total=None,
                    tokens_cache_read=None)
    tin = total('input_tokens') + total('cache_creation_input_tokens')
    tout = total('output_tokens')
    complete = all(isinstance(t.get('input_tokens'), int) and isinstance(t.get('output_tokens'), int)
                   for t in turns)
    return dict(turns=len(turns),
                tokens_in=tin if complete else None,
                tokens_out=tout if complete else None,
                tokens_total=(tin + tout) if complete else None,
                tokens_cache_read=total('cache_read_input_tokens') or None)
