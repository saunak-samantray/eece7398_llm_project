#!/usr/bin/env python3
"""Compare two trials of the same 76-task sample: does the condition effect reproduce?

Trial 1 measured each (task, condition) once. A single Bernoulli draw per cell cannot tell
a condition effect from run-to-run noise, and the no-wall pilot flipped 4 of 6 per-task
verdicts on a repeat. This reports, per condition:

  rate in each trial                 the headline, computed separately so neither borrows
                                     strength from the other
  test-retest agreement              of the tasks graded in BOTH trials, how often the same
                                     task got the same verdict. This is the reliability of a
                                     single measurement, and it bounds how much of the
                                     between-condition gap can be real.
  paired A/C in each trial           the study's headline comparison, repeated independently
  pooled per-task score              0, 1 or 2 successes out of 2, then a paired sign test on
                                     the per-task difference. Runs of the same task are NOT
                                     independent, so the two trials are never pooled as if
                                     they were 152 separate observations.

Imports stats.py rather than reimplementing its tests.

  python3 compare_trials.py trial2-complete-228.json rep-t2-complete.json
"""
import argparse, collections, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stats import mcnemar_exact, wilson

CONDS = ('A', 'B', 'C')


def load(path):
    """(circuit, instance, condition) -> bool, for gradable rows only.

    runner.py:349 is the inclusion predicate for the whole study: a row counts when
    verified_repair is literally a bool. Anything else is an infrastructure failure or an
    unresolved run and is not a measurement.
    """
    rows = json.loads(Path(path).read_text())['rows']
    out = {}
    for r in rows:
        if type(r.get('verified_repair')) is not bool:
            continue
        out[(r['circuit'], r['instance'], r['condition'])] = r['verified_repair']
    return out


def rate(d, c):
    v = [x for k, x in d.items() if k[2] == c]
    return sum(v), len(v)


def paired(d, a, b):
    tasks = {(c, i) for c, i, x in d if x == a} & {(c, i) for c, i, x in d if x == b}
    n01 = n10 = 0
    for c, i in tasks:
        p, q = d[(c, i, a)], d[(c, i, b)]
        if p and not q: n10 += 1
        elif q and not p: n01 += 1
    n = len(tasks)
    return n, (n01 - n10) / n * 100 if n else float('nan'), mcnemar_exact(n01, n10)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('trial1')
    ap.add_argument('trial2')
    a = ap.parse_args()
    t1, t2 = load(a.trial1), load(a.trial2)

    print(f'trial 1: {a.trial1}   {len(t1)} gradable rows')
    print(f'trial 2: {a.trial2}   {len(t2)} gradable rows')

    print('\nREPAIR RATE, each trial computed on its own')
    print(f"{'cond':5} {'trial 1':>16} {'trial 2':>16} {'change':>9}")
    for c in CONDS:
        k1, n1 = rate(t1, c); k2, n2 = rate(t2, c)
        r1 = k1 / n1 * 100 if n1 else float('nan')
        r2 = k2 / n2 * 100 if n2 else float('nan')
        print(f'{c:5} {k1:4d}/{n1:<3d} {r1:5.1f}% {k2:4d}/{n2:<3d} {r2:5.1f}% {r2-r1:+8.1f} pp')

    print('\nTEST-RETEST: tasks graded in both trials, same verdict both times')
    for c in CONDS:
        both = [k for k in t1 if k[2] == c and k in t2]
        agree = sum(t1[k] == t2[k] for k in both)
        flip_up = sum((not t1[k]) and t2[k] for k in both)
        flip_dn = sum(t1[k] and (not t2[k]) for k in both)
        if not both:
            print(f'  {c}: no overlap'); continue
        lo, hi = wilson(agree, len(both))
        print(f'  {c}: {agree}/{len(both)} = {agree/len(both)*100:.1f}% agree '
              f'[{lo*100:.1f}, {hi*100:.1f}]   fail->pass {flip_up}, pass->fail {flip_dn}')

    print('\nPAIRED COMPARISON, repeated independently in each trial')
    for label, d in (('trial 1', t1), ('trial 2', t2)):
        for x, y in (('A', 'B'), ('A', 'C'), ('B', 'C')):
            n, diff, p = paired(d, x, y)
            print(f'  {label}  {x} vs {y}: n={n:3d}  {diff:+6.2f} pp  p = {p:.4f}')

    print('\nPOOLED PER-TASK SCORE (0, 1 or 2 of 2) and a paired sign test on the difference')
    tasks = sorted({(c, i) for c, i, _ in t1} & {(c, i) for c, i, _ in t2})
    usable = [t for t in tasks if all((t[0], t[1], c) in t1 and (t[0], t[1], c) in t2 for c in CONDS)]
    print(f'  tasks with all three conditions graded in BOTH trials: {len(usable)} of {len(tasks)}')
    if usable:
        for c in CONDS:
            s = sum(t1[(x, y, c)] + t2[(x, y, c)] for x, y in usable)
            print(f'   {c}: {s}/{2*len(usable)} = {s/(2*len(usable))*100:.1f}% of runs repaired')
        for x, y in (('A', 'B'), ('A', 'C'), ('B', 'C')):
            up = dn = 0
            for c, i in usable:
                sx = t1[(c, i, x)] + t2[(c, i, x)]
                sy = t1[(c, i, y)] + t2[(c, i, y)]
                if sy > sx: up += 1
                elif sx > sy: dn += 1
            print(f'   {x} vs {y}: {y} better on {up} tasks, {x} better on {dn}, '
                  f'tied on {len(usable)-up-dn}   sign test p = {mcnemar_exact(up, dn):.4f}')
    print('\nNOTE: the two trials are the SAME tasks, so they are never treated as 152')
    print('independent observations. Each trial stands alone; the pooled block is paired.')


if __name__ == '__main__':
    main()
