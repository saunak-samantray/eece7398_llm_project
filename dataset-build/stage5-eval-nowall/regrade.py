#!/usr/bin/env python3
"""Re-grade finished runs whose GRADING changed, without paying for the agents again.

When a hidden limit is corrected, the agent's work is not invalidated - only the verdict on it
is. The final netlist, the diagnosis records and the agent's own usage record are all still on
disk under runs/<tag>/, so the honest repair is to re-run the grader over those same netlists
and replace the verdict, leaving every agent-side field byte-identical.

    python3 regrade.py <results.json> --circuit lb_opamp_47_9 --out <new.json>

Writes a new file; the original is never modified, so the before and after can be compared.
"""
import json,sys,argparse,threading,sqlite3
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import grader,runner,candidates
from task_ctx import Circuit

GRADED=('legal','visible_pass','hidden_pass','verified_repair','visible_detail','hidden_detail')

def tag_of(r):
    suffix='' if r.get('trial',1)==1 else f"__t{r['trial']}"
    return f"{r['circuit']}__{r['instance']}__{r['condition']}__{r['agent']}{suffix}"

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('results'); ap.add_argument('--circuit',required=True)
    ap.add_argument('--out',required=True); ap.add_argument('--workers',type=int,default=8)
    a=ap.parse_args()
    d=json.loads((HERE/a.results).read_text())
    cids=set(a.circuit.split(','))
    run_root = Path(d.get('run_root', HERE/'runs'))
    output_root = HERE/(a.out+'.grades')
    if (HERE/a.out).exists() or output_root.exists():
        raise ValueError('regrade requires unused output and evidence paths')
    todo=[r for r in d['rows'] if r['circuit'] in cids]
    print(f'{len(todo)} of {len(d["rows"])} rows to re-grade ({", ".join(sorted(cids))})')
    lock=threading.Lock(); done=[0]
    def work(r):
        w = run_root/tag_of(r)/'workspace'
        out = output_root/tag_of(r)
        if (r.get('status') in ('agent_failure','unresolved') or r.get('agent_status')=='not_completed'
                or (r.get('agent_status')=='agent_failure' and not r.get('candidate_id'))):
            return r, None
        if r.get('failure_stage') in ('configuration','broker','launch','service') or r.get('status') == 'invalid_submission':
            return r, None
        if 'candidate_sha256' in r:
            try:
                _, key, saved, _ = candidates.snapshot(w)
                if key != r['candidate_sha256'] or any(candidates.digest(p)!=key for p in (saved,candidates.files(w))):
                    raise candidates.Denied('ineligible final submission')
            except (OSError, sqlite3.Error) as exc:
                return r, grader.failure('infrastructure_failure',str(exc))
            except ValueError as exc:
                return r, grader.failure('infrastructure_failure', str(exc))
        if not w.is_dir():
            return r, grader.failure('infrastructure_failure','archived workspace unavailable')
        g=grader.grade(w,out,Circuit(r['circuit']))
        with lock: done[0]+=1
        print(f'  [{done[0]}/{len(todo)}] {r["instance"][:22]:23s} {r["condition"]} '
              f'{r["verified_repair"]} -> {g["verified_repair"]}',flush=True)
        return r,g
    with ThreadPoolExecutor(a.workers) as ex: out=list(ex.map(work,todo))
    changed=0
    for r,g in out:
        if g is None: continue
        if bool(r['verified_repair'])!=bool(g['verified_repair']): changed+=1
        for k in GRADED: r[k]=g.get(k)
        r.update(status=g['status'], reason=g.get('reason'),
                 infra_error=g.get('reason') if g['status'] in ('grader_timeout','infrastructure_failure') else None)
        r['regraded']=True
    d['accounting']=runner.accounting(d['rows'])
    d['accounting_by_condition']={c:runner.accounting([r for r in d['rows'] if r['condition']==c]) for c in d['conditions']}
    d['aggregate']=runner.aggregate(d['rows'])
    d['infra_failures']=[{k:r.get(k) for k in ('circuit','instance','condition','trial','infra_error')}
                         for r in d['rows'] if r.get('infra_error')]
    d['regrade_note']=(f'Rows for {", ".join(sorted(cids))} were re-graded against corrected '
                       f'hidden limits. Agent outputs are unchanged: the same final netlists '
                       f'were re-simulated. {changed} verdicts changed.')
    (HERE/a.out).write_text(json.dumps(d,indent=1))
    print(f'\n{changed} verdicts changed; wrote {HERE/a.out}')
if __name__=='__main__': main()
