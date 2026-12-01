#!/usr/bin/env python3
"""Re-run exactly the runs an earlier results file lost to infrastructure, and merge them back.

Trial 1 lost 79 of 156 runs to an account usage limit: the CLI refused them, and they were
recorded as agent failures worth 0/1 on tasks no agent ever saw. Those runs need redoing, but
the 77 that did execute do not - they cost real money and are perfectly good. This selects the
compromised rows by what the record says about them, re-runs only those, and writes a merged
file, leaving every intact row byte-identical.

    python3 rerun.py trial1.json --out trial1-complete.json --workers 6

Selection is on the record, never on the outcome: a run is redone because the harness failed
it, never because of what the agent scored.
"""
import json,sys,argparse,threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import runner,agents
from task_ctx import Circuit

def compromised(r):
    """True when the harness, not the agent, is why this row looks the way it does."""
    m=r.get('agent_meta') or {}
    if r.get('infra_error'): return True
    res=str(m.get('result') or '').lower()
    if m.get('exit_code')==1 and ('limit' in res or 'rate limit' in res): return True
    return bool(r.get('agent_error'))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('results'); ap.add_argument('--out',required=True)
    ap.add_argument('--workers',type=int,default=6)
    ap.add_argument('--grade-workers',type=int,default=0)
    ap.add_argument('--dry-run',action='store_true')
    a=ap.parse_args()
    d=json.loads((HERE/a.results).read_text())
    rows=d['rows']
    todo=[r for r in rows if compromised(r)]
    keep=[r for r in rows if not compromised(r)]
    print(f'{len(todo)} compromised, {len(keep)} intact and kept as they are')
    by={}
    for r in todo: by.setdefault(r['circuit'],[]).append(f"{r['instance']}/{r['condition']}")
    for k in sorted(by): print(f'  {k:26s} {len(by[k])}')
    if a.dry_run: return 0
    insts={c:{i['name']:i for i in Circuit(c).instances()} for c in {r['circuit'] for r in todo}}
    jobs=[(insts[r['circuit']][r['instance']],r['condition'],r['agent'],r.get('trial',1))
          for r in todo]
    # longest first, as the runner does, so the slow circuits are not left as a tail
    try:
        cost=json.loads((HERE.parent.parent/'audit/results/circuits.json').read_text())
        secs={k:v.get('ref_seconds',0) for k,v in cost.items()}
        jobs.sort(key=lambda j:-secs.get(j[0]['circuit_id'],0))
    except Exception: pass
    runner.GRADE_SEM=threading.Semaphore(a.grade_workers or min(8,a.workers))
    runner.NJOBS[0]=len(jobs)
    runner.ROWFILE[0]=HERE/(a.out+'.jsonl'); runner.ROWFILE[0].write_text('')
    print(f'\nworkers {a.workers}; rows appended to {runner.ROWFILE[0].name} as they finish\n',
          flush=True)
    try:
        with ThreadPoolExecutor(a.workers) as ex: fresh=list(ex.map(runner.one,jobs))
    except runner.FatalRunError as e:
        print(f'\nABORTED: {e}\n')
        fresh=[json.loads(l) for l in runner.ROWFILE[0].read_text().splitlines() if l.strip()]
        print(f'{len(fresh)} runs completed before the abort; merging those and keeping the rest '
              f'as they were')
    done={(r['circuit'],r['instance'],r['condition'],r.get('trial',1)) for r in fresh}
    still=[r for r in todo if (r['circuit'],r['instance'],r['condition'],r.get('trial',1)) not in done]
    d['rows']=keep+fresh+still
    d['aggregate']=runner.aggregate(d['rows'])
    d['infra_failures']=[{k:r.get(k) for k in ('circuit','instance','condition','trial','infra_error')}
                         for r in d['rows'] if r.get('infra_error')]
    d['rerun_note']=(f'{len(fresh)} runs lost to infrastructure were re-run and merged; '
                     f'{len(keep)} intact runs were carried over untouched; '
                     f'{len(still)} are still outstanding.')
    (HERE/a.out).write_text(json.dumps(d,indent=1))
    print(f'\n{d["rerun_note"]}\nwrote {HERE/a.out}')
    return 0
if __name__=='__main__': sys.exit(main())
