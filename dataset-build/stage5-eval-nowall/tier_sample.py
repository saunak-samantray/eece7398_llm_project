#!/usr/bin/env python3
"""Draw an additional, seeded task sample by difficulty tier, for the by-tier comparison.

The trial-2 sample in `trial2-hard-sample.json` is 76 hard-tier tasks and MUST NOT be
regenerated or extended: the audit refuses a dataset that has lost any of those names, and the
numbers we report are theirs. This script never touches it. It draws a DIFFERENT sample, from
the instances that sample did not take, and writes its own file.

Why a separate sample rather than a bigger one. The hard-tier result is already in hand. Adding
hard tasks now, after seeing it, would be choosing a stopping point with the answer in view -
the p-value would stop meaning what it claims. Drawing easy and medium tasks asks a question
nobody has looked at yet, so there is no stopping problem, and it fills the one hole the report
currently admits to: every task evaluated so far is hard tier.

Hold the circuit constant. A tier drawn from one circuit and compared against another circuit's
tier confounds "how loud is the fault" with "how hard is this circuit" - and our circuits differ
enormously, three of five sitting at the ceiling in every condition. Drawing from a circuit we
already have hard-tier results for means the comparison is within one design.

  python3 tier_sample.py --circuit lb_opamp_43_9 --easy 6 --seed 11 --out trial2-tier-sample.json
"""
import argparse, json, random, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PROTECTED = HERE / 'trial2-hard-sample.json'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--circuit', required=True)
    ap.add_argument('--easy', type=int, default=0)
    ap.add_argument('--medium', type=int, default=0)
    ap.add_argument('--hard', type=int, default=0,
                    help='allowed, but see the docstring: extending the hard tier after seeing '
                         'the hard-tier result is optional stopping unless the team has already '
                         'committed to running all of it')
    ap.add_argument('--seed', type=int, required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()

    ds = json.loads((ROOT / 'dataset-release/dataset.json').read_text())
    prot = json.loads(PROTECTED.read_text())['sample']
    protected = {(c, n) for c, ns in prot.items() for n in ns}

    pool = {}
    for i in ds['instances']:
        if i['circuit'] != a.circuit:
            continue
        if (i['circuit'], i['name']) in protected:
            continue
        pool.setdefault(i['difficulty'], []).append(i['name'])
    for t in pool:
        pool[t].sort()                      # deterministic before shuffling

    rng = random.Random(a.seed)
    picked, want = {}, dict(easy=a.easy, medium=a.medium, hard=a.hard)
    for tier, n in want.items():
        if not n:
            continue
        have = pool.get(tier, [])
        if len(have) < n:
            sys.exit(f'{a.circuit}: asked for {n} {tier}, only {len(have)} available outside '
                     f'the protected sample')
        picked[tier] = sorted(rng.sample(have, n))

    names = [n for v in picked.values() for n in v]
    assert len(set(names)) == len(names), 'a name was drawn twice'
    assert not (set((a.circuit, n) for n in names) & protected), 'drew a protected task'

    out = dict(note='additional by-tier sample; the 76-task hard sample is untouched',
               seed=a.seed, circuit=a.circuit, requested=want,
               protected_sample_size=len(protected),
               pool_sizes={t: len(v) for t, v in sorted(pool.items())},
               sample=picked, instances=names)
    Path(HERE / a.out).write_text(json.dumps(out, indent=1) + '\n')
    print(f'circuit        : {a.circuit}')
    for t, v in sorted(picked.items()):
        print(f'  {t:8s} {len(v)} of {len(pool.get(t, []))} available: {", ".join(v)}')
    print(f'seed           : {a.seed}')
    print(f'protected tasks untouched: {len(protected)}')
    print(f'\nwrote {a.out}')
    print('--instances ' + ','.join(names))
    return 0


if __name__ == '__main__':
    sys.exit(main())
