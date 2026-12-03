#!/usr/bin/env python3
"""Orchestrate the three-condition evaluation over the fault instances.

For each (instance, condition): build an isolated workspace, run the agent, grade a clean copy of
its final netlist outside that workspace, and record the outcome. Conditions differ ONLY in
simulator access; the task set, budget and grader are identical.

Selection:  --circuit a,b   explicit circuits
            --split held_out | development
            (default: development, so held-out is never touched by accident)
"""
import json,sys,argparse,platform,subprocess,time,collections,threading
from datetime import datetime,timezone
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import task_builder,grader,agents,task_ctx

class FatalRunError(Exception):
    """Invalidates the experiment rather than one job, so one() never swallows it.

    A leak is systematic: the workspace is built the same way for every instance, so a leak in
    one is a leak in all of that circuit's. Recorded as an ordinary job failure it would be
    excluded from the rates like any other, and the contaminated circuit would simply vanish
    from the results with nothing to show it had ever been there."""

from task_ctx import Circuit

def environment(agent_names):
    """B19: record what produced these numbers. Anything unavailable is recorded as null,
    never guessed."""
    env=dict(utc=datetime.now(timezone.utc).isoformat(timespec='seconds'),
             python=platform.python_version(),platform=platform.platform(),
             ngspice=None,claude_code=None,model=None,prompt=None,
             time_budget_s=getattr(agents,'TIME_BUDGET_S',None),
             token_budget=getattr(agents,'TOKEN_BUDGET',None))
    try:
        ng=next(d for d in HERE.resolve().parents if (d/'tools/ngspice-45.2/bin/ngspice').exists())
        out=subprocess.run([str(ng/'tools/ngspice-45.2/bin/ngspice'),'--version'],
                           capture_output=True,text=True,timeout=30).stdout
        env['ngspice']=next((l.strip() for l in out.splitlines() if 'ngspice-' in l),None)
    except Exception: pass
    if set(agent_names) & agents.REAL_AGENTS:
        try:
            env['claude_code']=subprocess.run([agents.CLAUDE,'--version'],capture_output=True,
                                              text=True,timeout=60).stdout.strip() or None
        except Exception: pass
        env['model']=getattr(agents,'MODEL',None)     # set only when --model was passed
        env['prompt']=agents.AGENT_PROMPT             # B19: the exact prompt every agent received
    return env

def _one(job):
    inst,cond,agent_name,trial=job
    circ=Circuit(inst['circuit_id'])
    # trial 1 keeps the original directory name, so a single-trial run is byte-for-byte the
    # same job it was before --trials existed and the pilot stays comparable.
    suffix='' if trial==1 else f'__t{trial}'
    tag=f"{inst['circuit_id']}__{inst['name']}__{cond}__{agent_name}{suffix}"
    if STOPPED.is_set():
        raise UsageLimited('the run was already stopped on a usage limit; not attempted')
    w=HERE/'runs'/tag/'workspace'
    task_builder.build(inst,cond,w,circ)              # calls leak_check itself
    task_builder.leak_check(w,inst,circ)              # re-check after build
    t0=time.time()
    try: res=agents.AGENTS[agent_name](w,cond,inst)
    except Exception as e: res=dict(edits=0,sim_calls=0,error=str(e))
    wall=round(time.time()-t0,2)
    if res.get('usage_limited'):
        # Count them as they arrive. One is bad luck; a run of them means the account is out
        # for the next few hours, and continuing just fills the result file with null rows -
        # trial 1 spent an hour doing exactly that for 79 of its 156 runs.
        with LIMIT_LOCK:
            LIMIT_RUN[0]+=1; n=LIMIT_RUN[0]
        if n>=LIMIT_ABORT:
            STOPPED.set()
            raise FatalRunError(
                f'the CLI refused {n} runs in a row on a usage limit. Stopping: every further '
                f'run would be recorded as a failure the agent never got to attempt. Rows '
                f'already finished are on disk and are unaffected. Last message: '
                f'{res.get("error")}')
        raise UsageLimited(res.get('error') or 'usage limit')
    with LIMIT_LOCK: LIMIT_RUN[0]=0
    # The agent's own record - tokens, cost, turns - used to live only in this variable, so
    # when the run of 30 Nov died every completed run lost it. Write it beside the workspace
    # before anything slow happens.
    (HERE/'runs'/tag/'agent.json').write_text(json.dumps(res,indent=1,default=str))
    # Grading re-simulates nine points of a circuit that can need 46 min of CPU. Agent calls
    # wait on the network and may run wide; simulators may not, or they all overrun their cap
    # together - which is exactly how the first held-out attempt died.
    with GRADE_SEM:
        g=grader.grade(w,HERE/'runs'/tag/'graded',circ)
    b=json.loads((w/'.budget.json').read_text()) if (w/'.budget.json').exists() else {'calls':0}
    diag=[json.loads(l) for l in (w/'diagnosis.jsonl').read_text().splitlines() if l.strip()]
    return dict(circuit=inst['circuit_id'],family=inst['family'],split=inst['split'],
                instance=inst['name'],fault_category=inst['category'],
                generation_method=inst['generation_method'],difficulty=inst.get('difficulty'),
                subtlety=inst.get('subtlety'),subtlety_grade=inst.get('subtlety_grade'),
                n_faults=inst.get('n_faults'),
                composition=inst.get('composition'),cell=inst.get('cell'),
                condition=cond,agent=agent_name,trial=trial,infra_error=None,agent_error=res.get('error'),
                agent_meta={k:v for k,v in res.items()
                    if k in ('turns','cost_usd','duration_ms','wall_s','exit_code','result','applied','note',
                             'tokens_in','tokens_out','tokens_total','tokens_cache_read','models',
                             'timed_out','timeout_s','diagnoses')},
                wall_seconds=wall,
                edits=res.get('edits') if res.get('edits') is not None else len(diag),
                edits_source=('agent' if res.get('edits') is not None else
                              'diagnosis records; TASK.md requires one per candidate edit'),
                sim_calls=b.get('calls',0),
                budget_max=b.get('max',0),diagnoses=len(diag),diagnosis_records=diag,
                **{k:g[k] for k in ('legal','visible_pass','hidden_pass','verified_repair')},
                visible_detail=g.get('visible_detail'),hidden_detail=g.get('hidden_detail'))

GRADE_SEM=threading.Semaphore(8)      # replaced in main() once --grade-workers is known
LIMIT_LOCK=threading.Lock(); LIMIT_RUN=[0]
LIMIT_ABORT=5                         # consecutive refusals before the run is called off

class UsageLimited(Exception):
    """The CLI refused this run on an account usage limit. Infrastructure, not a result."""

ROWLOCK=threading.Lock(); ROWFILE=[None]; DONE=[0]; NJOBS=[0]
# Set once the account is out. The executor consumes results lazily, so the FatalRunError that
# ends the run is not seen by the main thread until it reaches that job's result - meanwhile the
# pool happily starts the rest. On 2 Dec that let 92 jobs be attempted after the 5th refusal.
# They cost nothing (a refusal is not billed) and none was scored, but they muddy the log and
# delay the stop, so queued jobs now bail out before touching the CLI.
STOPPED=threading.Event()

def _record(r):
    """Append one finished row to disk the moment it exists. The whole 156-run result set used
    to be held in memory until the last job returned, so a single failure anywhere threw all of
    it away."""
    with ROWLOCK:
        DONE[0]+=1
        if ROWFILE[0] is not None:
            with ROWFILE[0].open('a') as f: f.write(json.dumps(r,default=str)+'\n')
        flag=('USAGE-LIMIT' if 'usage limit' in str(r.get('infra_error') or '').lower() else
              'INFRA-FAIL' if r.get('infra_error') else
              'verified' if r.get('verified_repair') else '-')
        print(f"[{DONE[0]}/{NJOBS[0]}] {str(r['circuit'])[:18]:19s} "
              f"{str(r['instance'])[:22]:23s} {r['condition']} {flag}",flush=True)

def one(job):
    """Never raises. A job that dies records itself as an infrastructure failure and the other
    155 carry on; previously one grading timeout propagated out of ex.map and destroyed a
    two-hour run that had nothing written to disk."""
    inst,cond,agent_name,trial=job
    try:
        r=_one(job)
    except (FatalRunError,task_builder.LeakError):
        raise                                  # stop everything; rows already on disk survive
    except Exception as e:
        r=dict(circuit=inst['circuit_id'],family=inst['family'],split=inst['split'],
               instance=inst['name'],fault_category=inst['category'],
               generation_method=inst['generation_method'],difficulty=inst.get('difficulty'),
               condition=cond,agent=agent_name,trial=trial,
               infra_error=f'{type(e).__name__}: {e}'[:600],agent_error=None,agent_meta={},
               wall_seconds=None,edits=None,edits_source=None,sim_calls=0,budget_max=0,
               diagnoses=0,diagnosis_records=[],legal=None,visible_pass=None,hidden_pass=None,
               verified_repair=None,visible_detail=None,hidden_detail=None)
    _record(r)
    return r

def aggregate(rows,keys=('family','fault_category','generation_method','difficulty',
                         'subtlety','subtlety_grade','n_faults','composition','cell')):
    """B18: verified repair rate broken out by each dimension, with numerators and denominators."""
    out={}
    for k in keys:
        d=collections.defaultdict(lambda:collections.defaultdict(lambda:[0,0]))
        for r in rows:
            if r.get('infra_error'): continue    # harness failure, not an agent result
            cell=d[r.get(k)][r['condition']]
            cell[0]+=bool(r['verified_repair']); cell[1]+=1
        out[k]={str(kk):{c:{'verified':v[0],'tasks':v[1],
                            'rate':round(v[0]/v[1],3) if v[1] else None}
                         for c,v in sorted(vv.items())} for kk,vv in sorted(d.items(),key=lambda x:str(x[0]))}
    return out

def _compromised(r):
    """True when the harness or the account, not the agent, is why this row looks the way it
    does. Such a row is not a measurement and must be re-run, never reported."""
    m=r.get('agent_meta') or {}
    if r.get('infra_error'): return True
    res=str(m.get('result') or '').lower()
    if m.get('exit_code')==1 and ('limit' in res or 'rate limit' in res): return True
    return bool(r.get('agent_error'))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--agents',default='oracle,noop,masking')
    ap.add_argument('--conditions',default='A,B,C')
    ap.add_argument('--circuit',default='')
    ap.add_argument('--split',default='development',choices=['development','held_out','all'])
    ap.add_argument('--instances',default='')
    ap.add_argument('--faults',default='blatant',
                    help='which parts of the dataset to run, comma separated, or "all": '
                         '"blatant" is the frozen set trial 1 used, "blatant3" its three-fault '
                         'extension, "subtle" the distributed-subtle extension where no single '
                         'line of the netlist reads as wrong.')
    ap.add_argument('--workers',type=int,default=4)
    ap.add_argument('--trial-start',type=int,default=1,
                    help='first trial number to run. Trial 1 writes the original directory '
                         'names, so --trial-start 2 is how trials 2 and 3 are added to a '
                         'finished trial 1 without overwriting any of it.')
    ap.add_argument('--trials',type=int,default=1,
                    help='repeat every (instance, condition, agent) this many times. The proposal '
                         'targets 3. Trials are the outermost loop on purpose: trial 1 completes '
                         'across EVERY instance before trial 2 starts anywhere, so an interrupted '
                         'run leaves full coverage at lower precision rather than part of the '
                         'task set at full precision.')
    ap.add_argument('--grade-workers',type=int,default=0,
                    help='how many gradings may re-simulate at once. 0 means min(8, workers). '
                         'This is the CPU-bound half of the job: ngspice is single-threaded and '
                         'one nine-point grading of fan_smc is ~46 min of CPU, so letting all '
                         'the workers grade at once makes every one of them miss its cap.')
    ap.add_argument('--out',default='results.json')
    ap.add_argument('--resume',action='store_true',
                    help='keep the rows already in <out>.jsonl and run only the jobs that have '
                         'no row yet, plus any whose row is compromised (an infrastructure '
                         'failure, or a usage-limit refusal the agent never got to attempt). '
                         'A finished, uncompromised run is never repeated: it is the same '
                         'measurement and re-running it would only cost money.')
    ap.add_argument('--time-budget',type=float,default=None,
                    help='hard per-task wall cap in seconds (enforced)')
    ap.add_argument('--token-budget',type=int,default=None,
                    help='per-task token threshold (monitored and reported, NOT enforced)')
    a=ap.parse_args()
    if a.time_budget: agents.TIME_BUDGET_S=a.time_budget
    if a.token_budget: agents.TOKEN_BUDGET=a.token_budget
    cids=(a.circuit.split(',') if a.circuit else
          task_ctx.all_circuits() if a.split=='all' else task_ctx.circuits_for(a.split))
    sel=[i for c in cids for i in Circuit(c).instances(source=a.faults)]
    if a.instances: sel=[i for i in sel if i['name'] in a.instances.split(',')]
    agl=a.agents.split(','); cnd=a.conditions.split(',')
    jobs=[(i,c,g,tr) for tr in range(a.trial_start,a.trials+1)
          for g in agl for c in cnd for i in sel]
    if not jobs: sys.exit(f'nothing to do: --trial-start {a.trial_start} > --trials {a.trials}')
    # Longest job first. Grading cost differs by two orders of magnitude between circuits
    # (fan_smc re-simulates for ~46 min, the Tow-Thomas filter for ~6 s), so leaving the slow
    # ones until last means idle workers waiting on a single straggler. Starting them first
    # costs nothing and removes that tail. Trial order is preserved: trial 1 still finishes
    # everywhere before trial 2 begins.
    try:
        cost=json.loads((HERE.parent.parent/'audit/results/circuits.json').read_text())
        secs={k:v.get('ref_seconds',0) for k,v in cost.items()}
        jobs.sort(key=lambda j:(j[3],-secs.get(j[0]['circuit_id'],0)))
    except Exception:
        pass                       # no measurements on disk: run in natural order
    stub=[g for g in agl if g not in agents.REAL_AGENTS]
    print(f'circuits: {len(cids)}  instances: {len(sel)}  conditions: {len(cnd)}  '
          f'agents: {len(agl)}  trials: {a.trials}')
    print(f'{len(jobs)} runs\n')
    global GRADE_SEM
    GRADE_SEM=threading.Semaphore(a.grade_workers or min(8,a.workers))
    ROWFILE[0]=HERE/(a.out+'.jsonl')
    carried=[]
    if a.resume and ROWFILE[0].exists():
        for line in ROWFILE[0].read_text().splitlines():
            if line.strip(): carried.append(json.loads(line))
        bad=[r for r in carried if _compromised(r)]
        keep={(r['circuit'],r['instance'],r['condition'],r['agent'],r.get('trial',1))
              for r in carried if not _compromised(r)}
        before=len(jobs)
        jobs=[j for j in jobs
              if (j[0]['circuit_id'],j[0]['name'],j[1],j[2],j[3]) not in keep]
        # the compromised rows stay in the file but are dropped from the result set, so the
        # re-run's row is the only one for that job
        carried=[r for r in carried if not _compromised(r)]
        ROWFILE[0].write_text(''.join(json.dumps(r,default=str)+'\n' for r in carried))
        print(f'resuming: {len(carried)} finished runs kept, {len(bad)} compromised rows '
              f'discarded, {len(jobs)} of {before} runs still to do')
        if not jobs: sys.exit('nothing left to run')
    else:
        ROWFILE[0].write_text('')
    NJOBS[0]=len(jobs)
    print(f'workers {a.workers}, of which at most '
          f'{a.grade_workers or min(8,a.workers)} grading at once')
    print(f'rows are appended to {ROWFILE[0].name} as they finish\n',flush=True)
    with ThreadPoolExecutor(a.workers) as ex: rows=carried+list(ex.map(one,jobs))
    env=environment(agl)
    # B19 says the model is logged. Each run records what served it; the summary field was
    # left null unless --model was passed, so fill it from what actually ran. A list here
    # means the runs did not all use one model, which the report must say rather than hide.
    seen=sorted({m for r in rows for m in (r.get('agent_meta',{}).get('models') or [])})
    if seen: env['model']=seen[0] if len(seen)==1 else seen
    note=('Contains STUB agents, which prove the loop (isolation, feedback, budget, grader, '
          'metrics) and are NOT the experiment.') if stub else 'Agent evaluation run.'
    (HERE/a.out).write_text(json.dumps(dict(
        note=note,environment=env,
        budgets=dict(candidate_edits=5,
                     time_budget_s=getattr(agents,'TIME_BUDGET_S',None),
                     token_budget=getattr(agents,'TOKEN_BUDGET',None),
                     token_budget_enforced=False,
                     note='time is a hard cap; tokens are monitored and reported, not enforced'),
        infra_failures=[{k:r.get(k) for k in ('circuit','instance','condition','trial','infra_error')}
                        for r in rows if r.get('infra_error')],
        circuits=cids,instances=len(sel),
        conditions=cnd,agents=agl,aggregate=aggregate(rows),rows=rows),indent=1))
    print(f"{'agent':9s} {'cond':5s} {'circuit':20s} {'instance':24s} "
          f"{'legal':6s} {'vis':6s} {'hid':6s} {'VERIFIED':9s} calls")
    for r in sorted(rows,key=lambda x:(x['agent'],x['condition'],x['circuit'],x['instance'])):
        print(f"{r['agent']:9s} {r['condition']:5s} {r['circuit'][:19]:20s} {r['instance'][:23]:24s} "
              f"{str(r['legal']):6s} {str(r['visible_pass']):6s} {str(r['hidden_pass']):6s} "
              f"{str(r['verified_repair']):9s} {r['sim_calls']}/{r['budget_max']}")
    print()
    for g in agl:
        for c in cnd:
            s=[r for r in rows if r['agent']==g and r['condition']==c and not r.get('infra_error')]
            infra=[r for r in rows if r['agent']==g and r['condition']==c and r.get('infra_error')]
            if not s:
                if infra: print(f'  {g:11s} cond {c}: ALL {len(infra)} runs failed in the harness')
                continue
            v=sum(r['verified_repair'] for r in s)
            vo=sum(r['visible_pass'] and not r['hidden_pass'] for r in s)
            err=sum(1 for r in s if r.get('agent_error'))
            line=(f"  {g:11s} cond {c}: verified {v}/{len(s)}   visible-pass/hidden-fail {vo}/{len(s)}"
                  f"   sim calls {sum(r['sim_calls'] for r in s)}"
                  f"   median wall {sorted(r['wall_seconds'] for r in s)[len(s)//2]}s")
            if err: line+=f"   [{err}/{len(s)} AGENT DID NOT RUN: {s[0]['agent_error']}]"
            if infra: line+=f"   [{len(infra)} HARNESS FAILURES, excluded from the rates above]"
            print(line)
    print(f"\nwrote {HERE/a.out}  (per-dimension breakdown under 'aggregate')")
if __name__=='__main__': main()
