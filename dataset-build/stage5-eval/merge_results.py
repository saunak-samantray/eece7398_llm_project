#!/usr/bin/env python3
"""Merge trial 2's per-circuit results files into one, so every analysis script runs unchanged.

Trial 2 writes one runner summary per circuit (trial2-p<N>-<circuit>.json, or trial2-p1.json for
the first batch). diagnosis.py, diagnosis_tables.py, failure_analysis.py, stats.py and
report/results_tables.py each take ONE results file. This concatenates the summaries' rows into
trial2-all.json and checks the merge before anything is computed from it:

  - a run (circuit, instance, condition, agent, trial) appearing in two files is an error,
    because pooling would count it twice;
  - every task in trial2-hard-sample.json should be present under every condition found; what is
    missing, and any task that is not in the sample, is printed. Tasks outside the sample are
    dropped (the sample is the reported population), missing ones are reported, never invented.

Only the summaries' `rows` are read: on a resumed batch the summary holds the final row per run,
while the .jsonl journal can also hold superseded ones. Standard library only.

  python3 merge_results.py                       # every trial2-p*.json here
  python3 merge_results.py a.json b.json --out trial2-all.json
"""
import argparse,collections,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent

def key(r): return (r['circuit'],r['instance'],r['condition'],r['agent'],r.get('trial',1))

def main():
    ap=argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('files',nargs='*',help='default: trial2-p*.json in this folder')
    ap.add_argument('--sample',default=str(HERE/'trial2-hard-sample.json'))
    ap.add_argument('--out',default='trial2-all.json')
    a=ap.parse_args()
    out=Path(a.out); out=out if out.is_absolute() else HERE/out
    # the runner leaves sidecars beside each summary (x.json.experiment.json, x.json.schedule.json)
    files=[Path(f) for f in a.files] or sorted(f for f in HERE.glob('trial2-p*.json')
                                               if f.name.count('.json')==1)
    files=[f for f in files if f.resolve()!=out.resolve()]
    if not files: sys.exit('no trial 2 results files found')

    rows={}; origin={}; circuits=[]; dup=[]
    for f in files:
        d=json.loads(f.read_text())
        if 'rows' not in d: sys.exit(f'{f.name}: not a runner summary (no "rows")')
        for c in d.get('circuits') or []:
            if c not in circuits: circuits.append(c)
        for r in d['rows']:
            k=key(r)
            if k in rows: dup.append((k,origin[k],f.name)); continue
            rows[k]=r; origin[k]=f.name
    if dup:
        for k,x,y in dup[:20]: print(f'  DUPLICATE {"/".join(map(str,k))}: in {x} and {y}')
        sys.exit(f'{len(dup)} runs appear in more than one file; refusing to merge')

    sample=json.loads(Path(a.sample).read_text())['sample']
    want={(c,i) for c,insts in sample.items() for i in insts}
    conds=sorted({k[2] for k in rows})
    outside=sorted({(k[0],k[1]) for k in rows}-want)
    kept=[r for k,r in rows.items() if (k[0],k[1]) in want]
    have=collections.defaultdict(set)
    for r in kept: have[(r['circuit'],r['instance'])].add(r['condition'])
    missing=[(c,i,x) for c,i in sorted(want) for x in conds if x not in have[(c,i)]]

    merged=dict(note=f'merged by merge_results.py from {len(files)} files',
                sources=[f.name for f in files],circuits=[c for c in circuits if c in sample],
                conditions=conds,rows=sorted(kept,key=key))
    out.write_text(json.dumps(merged,indent=1,default=str))

    infra=sum(bool(r.get('infra_error')) for r in kept)
    print(f'{len(files)} files, {len(rows)} runs read, {len(kept)} kept, conditions {",".join(conds)}')
    print(f'sample: {len(want)} tasks x {len(conds)} conditions = {len(want)*len(conds)} runs expected; '
          f'{len(missing)} missing; {infra} with an infrastructure error (excluded by every script)')
    if outside: print(f'  dropped {len(outside)} tasks not in the sample, e.g. {"/".join(outside[0])}')
    for c,i,x in missing[:30]: print(f'  missing {c}/{i} cond {x}')
    if len(missing)>30: print(f'  ... and {len(missing)-30} more')
    print(f'wrote {out}')
if __name__=='__main__': main()
