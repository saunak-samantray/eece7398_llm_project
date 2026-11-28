#!/usr/bin/env python3
"""Orchestrate the three-condition evaluation over the fault instances.

For each (instance, condition): build an isolated workspace, run the agent, grade a clean copy of
its final netlist outside that workspace, and record the outcome. Conditions differ ONLY in
simulator access; the task set, budget and grader are identical.
"""
import json,sys,argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import task_builder,grader,agents
INST=json.loads((HERE.parent/'stage4-faults/instances/lb_opamp_1_1/instances.json').read_text())
RET=[i for i in INST['instances'] if i['status']=='retained']
def one(job):
    inst,cond,agent_name=job
    tag=f"{inst['name']}__{cond}__{agent_name}"
    w=HERE/'runs'/tag/'workspace'
    task_builder.build(inst,cond,w)
    task_builder.leak_check(w,inst)                  # re-check after build
    try: res=agents.AGENTS[agent_name](w,cond,inst)
    except Exception as e: res=dict(edits=0,sim_calls=0,error=str(e))
    g=grader.grade(w,HERE/'runs'/tag/'graded')
    b=json.loads((w/'.budget.json').read_text()) if (w/'.budget.json').exists() else {'calls':0}
    diag=[json.loads(l) for l in (w/'diagnosis.jsonl').read_text().splitlines() if l.strip()]
    return dict(instance=inst['name'],fault_category=inst['category'],condition=cond,agent=agent_name,
                agent_error=res.get('error'),agent_meta={k:v for k,v in res.items()
                    if k in ('turns','cost_usd','duration_ms','wall_s','exit_code','result')},
                edits=res.get('edits'),sim_calls=b.get('calls',0),budget_max=b.get('max',0),
                diagnoses=len(diag),**{k:g[k] for k in ('legal','visible_pass','hidden_pass','verified_repair')},
                visible_detail=g.get('visible_detail'),hidden_detail=g.get('hidden_detail'))
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--agents',default='oracle,noop,masking')
    ap.add_argument('--conditions',default='A,B,C'); ap.add_argument('--instances',default='')
    ap.add_argument('--workers',type=int,default=4); a=ap.parse_args()
    sel=[i for i in RET if not a.instances or i['name'] in a.instances.split(',')]
    jobs=[(i,c,g) for g in a.agents.split(',') for c in a.conditions.split(',') for i in sel]
    print(f'{len(jobs)} runs: {len(sel)} instances x {len(a.conditions.split(","))} conditions x {len(a.agents.split(","))} agents\n')
    with ThreadPoolExecutor(a.workers) as ex: rows=list(ex.map(one,jobs))
    (HERE/'results.json').write_text(json.dumps(dict(
        note='Stub agents prove the loop (isolation, feedback, budget, grader, metrics). They are NOT the experiment.',
        instances=len(sel),rows=rows),indent=1))
    print(f"{'agent':9s} {'cond':5s} {'instance':31s} {'legal':6s} {'vis':4s} {'hid':4s} {'VERIFIED':9s} calls")
    for r in sorted(rows,key=lambda x:(x['agent'],x['condition'],x['instance'])):
        print(f"{r['agent']:9s} {r['condition']:5s} {r['instance'][:30]:31s} "
              f"{str(r['legal']):6s} {str(r['visible_pass']):4s} {str(r['hidden_pass']):4s} "
              f"{str(r['verified_repair']):9s} {r['sim_calls']}/{r['budget_max']}")
    print()
    for g in a.agents.split(','):
        sub=[r for r in rows if r['agent']==g]
        for c in a.conditions.split(','):
            s=[r for r in sub if r['condition']==c]
            if not s: continue
            v=sum(r['verified_repair'] for r in s); vo=sum(r['visible_pass'] and not r['hidden_pass'] for r in s)
            err=sum(1 for r in s if r.get('agent_error'))
            line=(f"  {g:9s} cond {c}: verified repair {v}/{len(s)}   visible-pass-but-hidden-fail {vo}/{len(s)}"
                  f"   sim calls {sum(r['sim_calls'] for r in s)}")
            if err: line+=f"   [{err}/{len(s)} AGENT DID NOT RUN: {s[0]['agent_error']}]"
            print(line)
if __name__=='__main__': main()
