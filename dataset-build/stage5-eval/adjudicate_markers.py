"""Adjudicate model-attempt.started markers left by a usage-limit refusal.

A marker stops runner.py:141 from re-running a cell, so that a second PAID attempt can
never silently replace a first. After a 5-hour-limit event some markers sit on cells where
the CLI refused BEFORE the agent ran: no tokens, no cost, no candidate. Re-running one of
those is the FIRST real attempt, which is the case runner._compromised() (runner.py:373-382)
was written for. The runner never removes a marker itself, so this does it, one cell at a
time, with the evidence recorded.

The marker is RENAMED, never deleted: the first attempt's record stays on disk.

Gate (all must hold, read from the cell's own files):
  1 usage_limited true, api_error_status 429, partial false
  2 tokens_total / tokens_in / tokens_out / tokens_cache_read PRESENT and 0
  3 cost_usd PRESENT and 0, models null
  4 no 'raw' key  (an unparsed CLI envelope means spend is UNKNOWN, not zero -
    agents.py:150-168 falls back to raw, and absent must never read as zero)
  5 duration_ms present and under 2000
  6 graded/electrical-grade.json candidate_id == 0 and exactly one candidate in history

Default is a dry run. Pass --apply to rename.
"""
import json, os, glob, sys, argparse, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import runner

STAMP = datetime.date.today().isoformat()

def gate(cell):
    ev = {}
    try: a = json.load(open(os.path.join(cell, 'agent.json')))
    except Exception as e: return False, 'no agent.json (%s)' % e, ev
    if 'raw' in a: return False, 'unparsed CLI envelope: spend UNKNOWN, not zero', ev
    if not a.get('usage_limited'): return False, 'not usage_limited', ev
    if a.get('api_error_status') != 429: return False, 'api_error_status=%r' % a.get('api_error_status'), ev
    if a.get('partial'): return False, 'partial is true: agent had worked', ev
    for k in ('tokens_total', 'tokens_in', 'tokens_out', 'tokens_cache_read', 'cost_usd'):
        if k not in a: return False, '%s ABSENT (unknown, not zero)' % k, ev
        if a[k] != 0: return False, '%s=%r' % (k, a[k]), ev
        ev[k] = a[k]
    if a.get('models') is not None: return False, 'models=%r' % a.get('models'), ev
    dm = a.get('duration_ms')
    if dm is None or dm > 2000: return False, 'duration_ms=%r' % dm, ev
    ev.update(duration_ms=dm, api_error_status=a.get('api_error_status'),
              usage_limited=a.get('usage_limited'), partial=a.get('partial'),
              models=a.get('models'), result=a.get('result'))
    try: g = json.load(open(os.path.join(cell, 'graded', 'electrical-grade.json')))
    except Exception as e: return False, 'no electrical-grade.json (%s)' % e, ev
    if g.get('candidate_id') != 0: return False, 'graded candidate_id=%r' % g.get('candidate_id'), ev
    ev['graded_candidate_id'] = g.get('candidate_id')
    try: h = json.load(open(os.path.join(cell, 'candidate-history.json')))
    except Exception as e: return False, 'no candidate-history.json (%s)' % e, ev
    n = len(h.get('candidates', []))
    if n != 1: return False, '%d candidates in history' % n, ev
    ev['candidates_in_history'] = n
    return True, 'pass', ev

def dispatched_cells():
    """Exactly the cells runner --resume would dispatch, by its own rule."""
    out = {}
    for j in sorted(glob.glob(os.path.join(HERE, 'trial2-rep-*.json.jsonl'))):
        circ = os.path.basename(j)[len('trial2-rep-'):-len('.json.jsonl')]
        last = {}
        for ln in open(j):
            r = json.loads(ln); last[(r.get('instance'), r.get('condition'))] = r
        out[circ] = [k for k, v in last.items() if runner._compromised(v)]
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--apply', action='store_true', help='rename markers (default: dry run)')
    args = ap.parse_args()

    renamed = skipped = refused = 0
    for circ, cells in sorted(dispatched_cells().items()):
        root = '/var/tmp/trial2-rep-t2-%s-runs' % circ
        for inst, cond in sorted(cells):
            cell = os.path.join(root, '%s__%s__%s__claude__t2' % (circ, inst, cond))
            marker = os.path.join(cell, 'model-attempt.started')
            if not os.path.exists(marker):
                skipped += 1; continue
            ok, why, ev = gate(cell)
            tag = '%s/%s/%s' % (circ, inst, cond)
            if not ok:
                refused += 1
                print('REFUSE  %-70s %s' % (tag, why)); continue
            renamed += 1
            print('ADJUDGE %-70s zero spend, graded cand 0' % tag)
            if args.apply:
                rec = dict(cell=tag, adjudicated=STAMP, verdict='refused before the agent ran',
                           basis='runner._compromised retry branch (runner.py:373-382)',
                           evidence=ev)
                with open(os.path.join(cell, 'adjudication-record.json'), 'w') as fh:
                    json.dump(rec, fh, indent=1)
                os.rename(marker, marker + '.adjudicated-' + STAMP)
    print('\n%s: %d adjudicated, %d refused, %d dispatched cells had no marker'
          % ('APPLIED' if args.apply else 'DRY RUN', renamed, refused, skipped))
    if refused:
        print('REFUSALS ARE BLOCKING: one surviving marker aborts the whole batch '
              '(runner.py:141 -> STOPPED at runner.py:304) and burns a cell per pass.')
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
