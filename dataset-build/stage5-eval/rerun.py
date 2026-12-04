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
import json,sys,argparse,threading,fcntl
from contextlib import ExitStack
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import runner,agents
from task_ctx import Circuit

def compromised(r):
    """True when the harness, not the agent, is why this row looks the way it does."""
    return runner._compromised(r)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('results'); ap.add_argument('--out',required=True)
    ap.add_argument('--workers',type=int,default=6)
    ap.add_argument('--grade-workers',type=int,default=0)
    ap.add_argument('--dry-run',action='store_true')
    a=ap.parse_args()
    d=json.loads((HERE/a.results).read_text())
    runner.RUN_ROOT = Path(d['run_root']) if d.get('run_root') else None
    rows=d['rows']
    todo=[r for r in rows if compromised(r)]
    keep=[r for r in rows if not compromised(r)]
    print(f'{len(todo)} compromised, {len(keep)} intact and kept as they are')
    by={}
    for r in todo: by.setdefault(r['circuit'],[]).append(f"{r['instance']}/{r['condition']}")
    for k in sorted(by): print(f'  {k:26s} {len(by[k])}')
    if a.dry_run: return 0
    if any(r['agent'] in agents.REAL_AGENTS for r in todo):
        raise SystemExit('use the original configured batch with --resume for unattempted model slots')
    run_root = runner.RUN_ROOT or HERE/'runs'
    owner = run_root/'.batch-owner.json'
    if not owner.is_file() or json.loads(owner.read_text()) != str((HERE/a.results).resolve()):
        raise ValueError('rerun requires the original owned archive; historical archives are read-only')
    run_root.mkdir(parents=True, exist_ok=True)
    out = HERE/a.out
    out.parent.mkdir(parents=True,exist_ok=True)
    with ExitStack() as locks:
        for path in (out.with_name(out.name+'.lock'),run_root/'.batch.lock'):
            lock = locks.enter_context(path.open('a'))
            fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        if out.exists() or Path(str(out)+'.jsonl').exists():
            raise ValueError('rerun requires an unused output file')
        return rerun_rows(a,d,todo,keep)


def rerun_rows(a,d,todo,keep):
    insts={c:{i['name']:i for i in Circuit(c).instances(source='all')} for c in {r['circuit'] for r in todo}}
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
    with ThreadPoolExecutor(a.workers) as ex:
        fresh=list(ex.map(runner.one,jobs))
    done={(r['circuit'],r['instance'],r['condition'],r['agent'],r.get('trial',1)) for r in fresh}
    still=[r for r in todo if (r['circuit'],r['instance'],r['condition'],r['agent'],r.get('trial',1)) not in done]
    d['rows']=keep+fresh+still
    d['aggregate']=runner.aggregate(d['rows'])
    d['accounting']=runner.accounting(d['rows'])
    d['accounting_by_condition']={c:runner.accounting([r for r in d['rows'] if r['condition']==c]) for c in d['conditions']}
    d['infra_failures']=[{k:r.get(k) for k in ('circuit','instance','condition','trial','infra_error')}
                         for r in d['rows'] if r.get('infra_error')]
    d['rerun_note']=(f'{len(fresh)} runs lost to infrastructure were re-run and merged; '
                     f'{len(keep)} intact runs were carried over untouched; '
                     f'{len(still)} are still outstanding.')
    (HERE/a.out).write_text(json.dumps(d,indent=1))
    print(f'\n{d["rerun_note"]}\nwrote {HERE/a.out}')
    return 0
if __name__=='__main__': sys.exit(main())
