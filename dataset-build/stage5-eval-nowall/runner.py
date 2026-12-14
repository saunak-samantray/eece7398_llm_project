#!/usr/bin/env python3
"""Orchestrate the three-condition evaluation over the fault instances.

For each (instance, condition): build an isolated workspace, run the agent, grade a clean copy of
its final netlist outside that workspace, and record the outcome. Conditions differ ONLY in
simulator access; the task set, budget and grader are identical.

Selection:  --circuit a,b   explicit circuits
            --split all (the default) runs every circuit.

The development / held-out division was part of building the benchmark, not a property of the
released dataset, and results are reported over all 780 instances. This option used to default
to "development", which silently resolved to 4 circuits out of 10: a run that forgot the flag
looked complete and covered 40 % of the dataset. The two subset values are kept only so that
a command written against the old default still runs and still says what it selected.
"""
import json,os,sys,argparse,platform,subprocess,time,collections,threading
from tempfile import TemporaryDirectory, NamedTemporaryFile, mkdtemp
from contextlib import ExitStack
import fcntl
import shutil
import traceback
from contextlib import contextmanager
import experiment
from datetime import datetime,timezone
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent


def repo_state():
    """Which commit of this repository produced a run, and whether it was edited.

    A dirty tree means the commit does not fully describe the code that ran, so say so
    rather than record a commit that is only approximately true.
    """
    def git(*args):
        try:
            r = subprocess.run(['git',*args],cwd=HERE,capture_output=True,text=True,timeout=10)
            return r.stdout.strip() if r.returncode==0 else None
        except Exception:
            return None
    return dict(commit=git('rev-parse','HEAD'),
                dirty=bool(git('status','--porcelain')),
                at=datetime.now(timezone.utc).isoformat(timespec='seconds'))
sys.path.insert(0,str(HERE))
import task_builder,grader,agents,task_ctx,candidates
from grade_io import save_json

class FatalRunError(Exception):
    """Stop dispatch and record remaining scheduled rows when the batch cannot proceed."""

RUN_ROOT = None
LIVE_ROOT = None
EXPERIMENT = None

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
        if EXPERIMENT:
            env.update(cli_preflight=EXPERIMENT, model=EXPERIMENT['pins']['model'],
                       claude_code=EXPERIMENT['cli_version'])
        env['prompt']=agents.AGENT_PROMPT             # B19: the exact prompt every agent received
    return env

def diagnoses(path):
    records, errors = [], []
    try:
        if path.is_symlink() or not path.is_file():
            raise OSError('diagnosis log missing or not a regular file')
        with path.open('rb') as stream:
            for line_no, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                    json.dumps(record, allow_nan=False)
                    if (not isinstance(record, dict) or not isinstance(record.get('suspected'), list)
                            or not all(isinstance(item, str) for item in record['suspected'])
                            or record.get('category') not in ('parameter','connectivity','structural','combined')
                            or any(k in record and not isinstance(record[k], str)
                                   for k in ('explanation','intended_edit'))):
                        raise ValueError('invalid diagnosis object')
                    if not {'explanation','intended_edit'} <= record.keys():
                        errors.append(f'line {line_no}: incomplete explanation or intended edit')
                    records.append(record)
                except (ValueError, RecursionError) as exc:
                    errors.append(f'line {line_no}: {exc}')
    except OSError as exc:
        errors.append(str(exc))
    return records, errors


@contextmanager
def evidence_workspace(active, archive):
    active.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = Path(mkdtemp(prefix='task-', dir=active))
    try:
        yield tmp
    except BaseException:
        # Leave the original intact if even the archive transfer fails.
        error = traceback.format_exc()
        archive.mkdir(parents=True, exist_ok=True)
        dest = archive/('failed-'+tmp.name)
        save_json(archive/('failure-'+tmp.name+'.json'), dict(error=error,spool=str(tmp),archive=str(dest)))
        shutil.move(str(tmp), str(dest))
        raise
    else:
        shutil.rmtree(tmp)


def _one(job):
    inst,cond,agent_name,trial=job
    circ=Circuit(inst['circuit_id'])
    # trial 1 keeps the original directory name, so a single-trial run is byte-for-byte the
    # same job it was before --trials existed and the pilot stays comparable.
    suffix='' if trial==1 else f'__t{trial}'
    tag=f"{inst['circuit_id']}__{inst['name']}__{cond}__{agent_name}{suffix}"
    if STOPPED.is_set():
        raise RunStopped('not attempted after batch stop')
    w=(RUN_ROOT or HERE/'runs')/tag/'workspace'
    # Keep the actual cwd opaque. Only the protected archive uses the scorer's
    # historical run key, after the agent process and its tools have exited.
    active = LIVE_ROOT if agent_name in agents.REAL_AGENTS else HERE / '.local' / 'workspaces'
    if agent_name in agents.REAL_AGENTS and (not EXPERIMENT or not active):
        raise FatalRunError('real agent requires a preflighted experiment configuration')
    if agent_name in agents.REAL_AGENTS and (w.parent/'model-attempt.started').exists():
        raise FatalRunError('incomplete model attempt already recorded; preserve and adjudicate offline')
    active.mkdir(parents=True, exist_ok=True)
    invalid = None
    with evidence_workspace(active,w.parent) as tmp:
        live = Path(tmp) / 'workspace'
        task_builder.build(inst, cond, live, circ)
        w.parent.mkdir(parents=True, exist_ok=True)
        artifacts = [w, candidates.db_path(w), *(w.parent/name for name in
                     ('graded','agent.json','candidate-history.json','broker-errors.log',
                      'agent-stream.jsonl'))]
        if any(path.exists() for path in artifacts):
            previous = Path(mkdtemp(prefix='previous-', dir=w.parent))
            for artifact in artifacts:
                if artifact.exists():
                    artifact.rename(previous/artifact.name)
        t0 = time.time()
        try:
            if agent_name in agents.REAL_AGENTS:
                # Exclusive durable marker also covers a crash before the journal append.
                with (w.parent/'model-attempt.started').open('x') as marker:
                    marker.write(str(tmp))
                pins = EXPERIMENT['pins']
                (tmp/'cli-home').mkdir(mode=0o700)
                res = agents.AGENTS[agent_name](live, cond, inst, model=pins['model'], pins=pins)
            else:
                res = agents.AGENTS[agent_name](live, cond, inst)
        except Exception as exc:
            res = dict(edits=0, sim_calls=0, error=f'{type(exc).__name__}: {exc}', launch_failure=isinstance(exc,OSError), service_failure=agent_name in agents.REAL_AGENTS)
        wall = round(time.time() - t0, 2)
        save_json(w.parent/'agent.json', res)
        try:
            if agent_name in ('oracle','masking','sabotage','noop'):
                pair = candidates.files(live)
                if candidates.digest(pair) != candidates.snapshot(live)[1]:
                    candidates.submit(live, pair)
        except candidates.Denied as exc:
            invalid = str(exc)
        candidates.close_task(live)
        try:
            candidates.final_submission(live)
        except candidates.Denied as exc:
            invalid = str(exc)
        number, key, pair, calls = candidates.snapshot(live)
        history = candidates.history(live)
        save_json(w.parent/'candidate-history.json', history)
        broker_error = (tmp/'broker-errors.log').exists()
        if broker_error:
            shutil.move(str(tmp/'broker-errors.log'), str(w.parent/'broker-errors.log'))
        # The timestamped agent stream is written into the task temp directory while the run
        # is live, so that a killed run still leaves a complete trace. Rescue it before
        # evidence_workspace deletes that directory.
        if (tmp/'agent-stream.jsonl').exists():
            shutil.move(str(tmp/'agent-stream.jsonl'), str(w.parent/'agent-stream.jsonl'))
        shutil.move(str(candidates.db_path(live)), str(candidates.db_path(w)))
        shutil.move(str(live), str(w))
    if res.get('usage_limited'):
        # Count them as they arrive. One is bad luck; a run of them means the account is out
        # for the next few hours, and continuing just fills the result file with null rows -
        # trial 1 spent an hour doing exactly that for 79 of its 156 runs.
        with LIMIT_LOCK:
            LIMIT_RUN[0]+=1; n=LIMIT_RUN[0]
        if n>=LIMIT_ABORT:
            STOPPED.set()
    else:
        with LIMIT_LOCK: LIMIT_RUN[0]=0
    # The agent's own record - tokens, cost, turns - used to live only in this variable, so
    # when the run of 30 Nov died every completed run lost it. Write it beside the workspace
    # before anything slow happens.

    # Grading re-simulates nine points of a circuit that can need 46 min of CPU. Agent calls
    # wait on the network and may run wide; simulators may not, or they all overrun their cap
    # together - which is exactly how the first held-out attempt died.
    out = w.parent / 'graded'
    if invalid:
        g = grader.failure('invalid_submission', invalid)
    else:
        with TemporaryDirectory(dir=w.parent) as tmp:
            source = Path(tmp)
            for name, data in zip(candidates.FILES, pair):
                (source/name).write_bytes(data)
            with GRADE_SEM:
                g = grader.grade(source, out, circ)
    for field in ('legal','visible_pass','hidden_pass','verified_repair'):
        if field not in g:
            g = grader.failure('infrastructure_failure', f'grader omitted {field}')
            break
    if g['verified_repair'] is True and not all(g[k] is True for k in ('legal','visible_pass','hidden_pass')):
        g = grader.failure('infrastructure_failure', 'inconsistent positive grade')
    g['circuit'] = circ.cid
    g['candidate_id'], g['candidate_sha256'] = number, key
    save_json(out/'electrical-grade.json', g)
    diag, diagnosis_errors = diagnoses(w/'diagnosis.jsonl')
    status = g.get('status', 'verified' if g['verified_repair'] else 'electrical_failure')
    # agent_budget_exhausted sits beside agent_timeout deliberately: both are limits this
    # harness imposes, so neither may be graded as "the agent could not repair the circuit".
    agent_status = ('agent_timeout' if res.get('timed_out') else
                    'agent_budget_exhausted' if res.get('budget_exhausted') else
                    'agent_failure'
                    if res.get('error') or res.get('exit_code') else 'completed')
    infra = res.get('launch_failure') or res.get('usage_limited') or res.get('configuration_failure') or res.get('service_failure') or broker_error
    if infra or (agent_status == 'agent_failure' and number == 0):
        # Preserve the electrical checkpoint even if this scheduled agent never ran.
        g = grader.failure('infrastructure_failure' if infra else 'agent_failure',
                           res.get('error') or ('broker request failed' if broker_error else None) or f"agent exit {res.get('exit_code')} before first submission")
        status = g['status']
    failure_stage = ('configuration' if res.get('configuration_failure') else 'broker' if broker_error else
                     'service' if res.get('usage_limited') or res.get('service_failure') else
                     'launch' if res.get('launch_failure') else 'grader' if status in ('grader_timeout','infrastructure_failure')
                     else 'submission' if status=='invalid_submission' else 'agent' if status=='agent_failure' else None)
    return dict(failure_stage=failure_stage,circuit=inst['circuit_id'],family=inst['family'],split=inst['split'],
                instance=inst['name'],fault_category=inst['category'],
                generation_method=inst['generation_method'],difficulty=inst.get('difficulty'),
                subtlety=inst.get('subtlety'),subtlety_grade=inst.get('subtlety_grade'),
                n_faults=inst.get('n_faults'),
                composition=inst.get('composition'),cell=inst.get('cell'),
                condition=cond,agent=agent_name,trial=trial,infra_error=g.get('reason') if status in ('infrastructure_failure','grader_timeout') else None,
                status=status, agent_status=agent_status,
                agent_outcome=(failure_stage+'_failure' if failure_stage in ('service','launch','configuration') else agent_status),
                usage_limited=bool(res.get('usage_limited')),
                sim_infra_failures=sum(call['state']=='infra_failed' or
                    (call.get('result') or {}).get('failure_kind')=='infrastructure' for call in history['calls']),
                sim_interrupted=sum(call['state']=='interrupted' for call in history['calls']),reason=g.get('reason'),agent_error=res.get('error'),
                agent_meta={k:v for k,v in res.items()
                    if k in ('turns','cost_usd','duration_ms','wall_s','exit_code','result','applied','note',
                             'tokens_in','tokens_out','tokens_total','tokens_cache_read','models','over_token_budget',
                             'timed_out','timeout_s','diagnoses','subtype','is_error','api_error_status',
                             # added for the no-wall pilot: per-turn timing and, for a run cut
                             # at the wall, the usage recovered from its stream
                             'time_budget_s','wall_ceiling_s','usage_recovered','budget_exhausted',
                             'turn_count_stream','first_turn_at_s','last_turn_at_s')},
                wall_seconds=wall,
                edits=number, edits_source='harness candidate ledger',
                submission_source='invalid' if invalid else ('candidate' if number else 'initial_fallback'),candidate_id=number,candidate_sha256=key,
                sim_calls=calls,budget_max=0 if cond=='A' else 5, diagnoses=len(diag),
                diagnosis_records=diag,diagnosis_errors=diagnosis_errors,
                **{k:g[k] for k in ('legal','visible_pass','hidden_pass','verified_repair')},
                visible_detail=g.get('visible_detail'),hidden_detail=g.get('hidden_detail'))

GRADE_SEM=threading.Semaphore(8)      # replaced in main() once --grade-workers is known
LIMIT_LOCK=threading.Lock(); LIMIT_RUN=[0]
LIMIT_ABORT=5                         # consecutive refusals before the run is called off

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

class RunStopped(Exception):
    pass


def unresolved(job, status, reason):
    inst,cond,agent,trial = job
    return dict(circuit=inst['circuit_id'], family=inst['family'], split=inst['split'],
                instance=inst['name'], fault_category=inst['category'], trial=trial,
                condition=cond, agent=agent, generation_method=inst['generation_method'],
                difficulty=inst.get('difficulty'), agent_meta={}, agent_error=None,
                agent_status='not_completed', infra_error=reason if status=='infrastructure_failure' else None,
                edits=None, edits_source=None, sim_calls=0, budget_max=0 if cond=='A' else 5,
                wall_seconds=None, diagnoses=None, diagnosis_records=[], diagnosis_errors=[],
                **grader.failure(status, reason))


def one(job):
    try:
        row = _one(job)
    except RunStopped as exc:
        row = unresolved(job, 'unresolved', str(exc))
    except (FatalRunError, task_builder.LeakError) as exc:
        STOPPED.set()
        row = unresolved(job, 'infrastructure_failure', f'{type(exc).__name__}: {exc}')
    except (Exception, SystemExit) as exc:
        row = unresolved(job, 'infrastructure_failure', f'{type(exc).__name__}: {exc}')
    _record(row)
    return row


def accounting(rows):
    scheduled = len(rows)
    evaluable = sum(type(r.get('verified_repair')) is bool for r in rows)
    verified = sum(r.get('verified_repair') is True for r in rows)
    return dict(scheduled=scheduled, evaluable=evaluable, verified_repair=verified,
                infrastructure_failure=sum(bool(r.get('infra_error')) for r in rows),
                infrastructure_failure_excluding_grader_timeout=sum(r.get('status')=='infrastructure_failure' for r in rows),
                unresolved=scheduled-evaluable, agent_failure=sum(
                    r.get('agent_outcome',r.get('agent_status'))=='agent_failure' for r in rows),
                agent_timeout=sum(r.get('agent_status')=='agent_timeout' for r in rows),
                agent_budget_exhausted=sum(r.get('agent_status')=='agent_budget_exhausted' for r in rows),
                grader_timeout=sum(r.get('status')=='grader_timeout' for r in rows),
                invalid_submission=sum(r.get('status')=='invalid_submission' for r in rows),
                rate_scheduled=verified/scheduled if scheduled else None,
                rate_evaluable=verified/evaluable if evaluable else None)


def row_key(row):
    return (row['circuit'], row['instance'], row['condition'], row['agent'], row.get('trial', 1))


def aggregate(rows,keys=('family','fault_category','generation_method','difficulty',
                         'subtlety','subtlety_grade','n_faults','composition','cell')):
    """B18: verified repair rate broken out by each dimension, with numerators and denominators."""
    out={}
    for k in keys:
        d=collections.defaultdict(lambda:collections.defaultdict(lambda:[0,0]))
        for r in rows:
            if type(r.get('verified_repair')) is not bool: continue    # harness failure, not an agent result
            cell=d[r.get(k)][r['condition']]
            cell[0]+=bool(r['verified_repair']); cell[1]+=1
        out[k]={str(kk):{c:{'verified':v[0],'tasks':v[1],
                            'rate':round(v[0]/v[1],3) if v[1] else None}
                         for c,v in sorted(vv.items())} for kk,vv in sorted(d.items(),key=lambda x:str(x[0]))}
    return out

def _compromised(r):
    """Eligibility for another agent invocation. Grader recovery uses archived bytes."""
    status = r.get('status')
    if status == 'unresolved' and r.get('agent_status') == 'not_completed':
        return True
    # A quota limit refused before the agent ran leaves nothing to protect: no turns, no
    # tokens, no candidate. Re-running that is the FIRST attempt at the task, not a second
    # one, and without this branch --resume never retries it - the real-agent guard below
    # returns False and the row stays an infrastructure failure for good.
    #
    # But a limit can also arrive AFTER the agent has worked. agents.py:197 sets
    # partial=bool(tokens_total) for exactly that case, and on 2026-12-06 three runs
    # written off as empty had in fact spent $4.79 across 18 turns. Re-running one of
    # those would pay twice and overwrite a real measurement, which is what the
    # model-attempt.started marker exists to prevent. So retry only a row that shows no
    # work was done. Tested in audit/test_compromised.py.
    if r.get('usage_limited'):
        # Test SPEND, not turns. A refusal is itself reported as turns=1 with zero tokens
        # and zero cost, so counting turns as work left those tasks stuck as permanent
        # infrastructure failures - the opposite of what this branch is for. Seen on
        # 2026-12-06: three rows with turns=1, tokens_total=0, cost_usd=0, no candidate,
        # beside three real ones that had spent $0.78, $1.31 and $0.34.
        meta = r.get('agent_meta') or {}
        spent = bool(meta.get('tokens_total') or meta.get('cost_usd')
                     or r.get('edits') or r.get('candidate_id'))
        return not spent
    if r.get('agent') in agents.REAL_AGENTS or r.get('agent_status') in ('agent_failure','agent_timeout'):
        return False
    return status == 'infrastructure_failure'


def read_journal(path):
    """Preserve a torn final append for inspection and resume from complete records."""
    rows = []
    with path.open('rb+') as stream:
        while True:
            offset = stream.tell()
            line = stream.readline()
            if not line:
                break
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except ValueError:
                if line.endswith(b'\n'):
                    raise
                with NamedTemporaryFile(dir=path.parent, prefix=path.name+'.partial-',delete=False) as partial:
                    partial.write(line)
                stream.truncate(offset)
                break
            if not line.endswith(b'\n'):
                stream.write(b'\n')
    return rows


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--agents',default='oracle,noop,masking')
    ap.add_argument('--conditions',default='A,B,C')
    ap.add_argument('--circuit',default='')
    ap.add_argument('--split',default='all',choices=['all','development','held_out'],
                    help='which circuits to run (default: all 10; the subsets are build history)')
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
    ap.add_argument('--point-workers',type=int,default=0,
                    help='how many of a grading\'s nine grid points re-simulate at once. '
                         '0 means pick one so that grade-workers x point-workers stays '
                         'inside the core count. The points are independent, so this '
                         'changes speed only, never a grade.')
    ap.add_argument('--out',default='results.json')
    ap.add_argument('--run-root',type=Path,help='per-job evidence directory (default: stage5-eval/runs)')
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
    ap.add_argument('--experiment-config',type=Path,help='approved CLI version, exact model, effort and thinking JSON')
    ap.add_argument('--model',help='optional cross-check against the pinned model')
    ap.add_argument('--live-root',type=Path,help='clean, external, non-Git directory for model sessions')
    a=ap.parse_args()
    out = HERE/a.out
    run_root = a.run_root.resolve() if a.run_root else HERE/'runs'
    out.parent.mkdir(parents=True, exist_ok=True)
    run_root.mkdir(parents=True, exist_ok=True)
    with ExitStack() as locks:
        for path in (out.with_name(out.name+'.lock'), run_root/'.batch.lock'):
            lock = locks.enter_context(path.open('a'))
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise SystemExit(f'another batch owns {path}')
        if not a.resume and (out.exists() or Path(str(out)+'.jsonl').exists() or
                             any(p.name!='.batch.lock' for p in run_root.iterdir())):
            raise ValueError('fresh batch requires unused output and archive paths')
        owner = run_root/'.batch-owner.json'
        if a.resume:
            if (not Path(str(out)+'.schedule.json').is_file() or not Path(str(out)+'.jsonl').is_file()
                    or not owner.is_file() or json.loads(owner.read_text()) != str(out.resolve())):
                raise ValueError('resume requires the original owned archive, schedule and journal')
        run_batch(a)


def run_batch(a):
    global RUN_ROOT, LIVE_ROOT, EXPERIMENT
    EXPERIMENT = LIVE_ROOT = None
    RUN_ROOT = a.run_root.resolve() if a.run_root else None
    # The ceiling lives in agents.py and is 2700 here, not 900. stage5-eval is unchanged;
    # this directory is a separate experiment and its rows may not be pooled with the 228.
    if a.time_budget is not None and not 0 < a.time_budget <= agents.WALL_CEILING_S:
        raise ValueError(f'time budget must be positive and at most {agents.WALL_CEILING_S} seconds')
    agents.TIME_BUDGET_S = a.time_budget or agents.TIME_BUDGET_S
    if a.token_budget not in (None,120000):
        raise ValueError('the frozen monitored token threshold is 120000')
    agents.TOKEN_BUDGET = 120000
    cids=(a.circuit.split(',') if a.circuit else
          task_ctx.all_circuits() if a.split=='all' else task_ctx.circuits_for(a.split))
    sel=[i for c in cids for i in Circuit(c).instances(source=a.faults)]
    if a.instances: sel=[i for i in sel if i['name'] in a.instances.split(',')]
    agl=a.agents.split(','); cnd=a.conditions.split(',')
    if set(agl) & agents.REAL_AGENTS:
        if not a.live_root or not a.run_root:
            raise ValueError('real-agent experiments require --live-root and --run-root')
        pins = experiment.config(a.experiment_config)
        if a.model and a.model != pins['model']:
            raise ValueError('--model conflicts with experiment config')
        LIVE_ROOT = experiment.outside_project(a.live_root)
        EXPERIMENT = experiment.preflight(agents.CLAUDE,pins,LIVE_ROOT)
        record = HERE/(a.out+'.experiment.json')
        identity = dict(preflight=EXPERIMENT,run_root=str(RUN_ROOT),time_budget=agents.TIME_BUDGET_S,
                        token_threshold=agents.TOKEN_BUDGET,faults=a.faults,split=a.split,
                        max_turns=30, prompt=agents.AGENT_PROMPT)
        # The agent's prompt, the grading code and the dataset all live in this repository,
        # so the commit is part of what produced a number. Three people on three machines
        # can be on three commits and nothing would say so. Recorded, never enforced: a
        # resume must not break because somebody pulled a fix to the instructions, so a
        # commit that changes mid-batch is appended and visible rather than fatal.
        stamp = dict(identity=identity, repo=[repo_state()])
        if a.resume:
            prev = json.loads(record.read_text()) if record.exists() else None
            if not isinstance(prev,dict) or prev.get('identity') != identity:
                raise ValueError('resume requires the identical recorded experiment configuration')
            here = repo_state()
            if not prev.get('repo') or prev['repo'][-1]['commit'] != here['commit']:
                prev.setdefault('repo',[]).append(here)
                save_json(record,prev)
        else:
            save_json(record,stamp)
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
    gw = a.grade_workers or min(8,a.workers)
    GRADE_SEM=threading.Semaphore(gw)
    # ngspice is single-threaded and the nine grid points of one grading are independent,
    # so a grading may run several of its own points at once. Both halves multiply: the
    # machine sees gw * point_workers simulators. Oversubscribing makes every point slower
    # and pushes the slow ones into the evaluator's own 600 s per-point timeout, which the
    # runner would then record as a grader timeout - a fake infrastructure failure. So the
    # budget is set here, from the core count, instead of being left to whoever types the
    # command.
    budget = max(1, (os.cpu_count() or 4) * 5 // 6)
    pw = a.point_workers or max(1, min(9, budget // gw))
    if gw * pw > (os.cpu_count() or 4):
        raise ValueError(f'{gw} gradings x {pw} points = {gw*pw} simulators on '
                         f'{os.cpu_count()} cores; lower --grade-workers or --point-workers')
    os.environ['EVALUATOR_POINT_WORKERS'] = str(pw)
    print(f'grading: {gw} at once x {pw} points each = up to {gw*pw} simulators '
          f'on {os.cpu_count()} cores')
    ROWFILE[0]=HERE/(a.out+'.jsonl')
    STOPPED.clear()
    LIMIT_RUN[0] = DONE[0] = 0
    schedule = {row_key(row): row for row in
                (unresolved(job, 'unresolved', 'scheduled; no final row yet') for job in jobs)}
    if len(schedule) != len(jobs):
        raise ValueError('duplicate scheduled job identifiers')
    manifest = HERE/(a.out+'.schedule.json')
    if a.resume and manifest.exists() and set(schedule) != {row_key(r) for r in json.loads(manifest.read_text())}:
        raise ValueError('resume schedule differs from the original manifest')
    carried = {}
    if a.resume and ROWFILE[0].exists():
        for row in read_journal(ROWFILE[0]):
            if row_key(row) not in schedule:
                raise ValueError('resume output belongs to a different schedule')
            carried[row_key(row)] = row
        carried = {key: row for key,row in carried.items() if not _compromised(row)}
    # On resume the journal stays append-only, with the last record per key authoritative.
    if not a.resume:
        save_json((RUN_ROOT or HERE/'runs')/'.batch-owner.json',str((HERE/a.out).resolve()))
    save_json(manifest, list(schedule.values()))
    if not a.resume:
        ROWFILE[0].write_text('')
    jobs = [job for job,key in zip(jobs,schedule) if key not in carried]
    NJOBS[0] = len(jobs)
    schedule.update(carried)
    interrupted = False
    executor = ThreadPoolExecutor(a.workers)
    try:
        for row in executor.map(one, jobs):
            schedule[row_key(row)] = row
    except KeyboardInterrupt:
        STOPPED.set()
        interrupted = True
    finally:
        executor.shutdown(wait=True, cancel_futures=True)
    if interrupted and ROWFILE[0].exists():
        for row in read_journal(ROWFILE[0]):
            schedule[row_key(row)] = row
    rows = list(schedule.values())
    env=environment(agl)
    # B19 says the model is logged. Each run records what served it; the summary field was
    # left null unless --model was passed, so fill it from what actually ran. A list here
    # means the runs did not all use one model, which the report must say rather than hide.
    seen=sorted({m for r in rows for m in (r.get('agent_meta',{}).get('models') or [])})
    env['observed_models']=seen or None
    if not env.get('model') and seen: env['model']=seen[0] if len(seen)==1 else seen
    note=('Contains STUB agents, which prove the loop (isolation, feedback, budget, grader, '
          'metrics) and are NOT the experiment.') if stub else 'Agent evaluation run.'
    save_json(HERE/a.out, dict(
        note=note,environment=env,faults=a.faults,split=a.split,run_root=str(RUN_ROOT or HERE/'runs'),
        budgets=dict(candidate_edits=5,
                     time_budget_s=getattr(agents,'TIME_BUDGET_S',None),
                     token_budget=getattr(agents,'TOKEN_BUDGET',None),
                     token_budget_enforced=False,
                     note='time is a hard cap; tokens are monitored and reported, not enforced'),
        infra_failures=[{k:r.get(k) for k in ('circuit','instance','condition','trial','infra_error')}
                        for r in rows if r.get('infra_error')],
        circuits=cids,instances=len(sel),
        conditions=cnd,agents=agl,aggregate=aggregate(rows),accounting=accounting(rows),
        accounting_by_condition={c:accounting([r for r in rows if r['condition']==c]) for c in cnd},rows=rows))
    print(f"{'agent':9s} {'cond':5s} {'circuit':20s} {'instance':24s} "
          f"{'legal':6s} {'vis':6s} {'hid':6s} {'VERIFIED':9s} calls")
    for r in sorted(rows,key=lambda x:(x['agent'],x['condition'],x['circuit'],x['instance'])):
        print(f"{r['agent']:9s} {r['condition']:5s} {r['circuit'][:19]:20s} {r['instance'][:23]:24s} "
              f"{str(r['legal']):6s} {str(r['visible_pass']):6s} {str(r['hidden_pass']):6s} "
              f"{str(r['verified_repair']):9s} {r['sim_calls']}/{r['budget_max']}")
    print()
    for g in agl:
        for c in cnd:
            s=[r for r in rows if r['agent']==g and r['condition']==c and type(r.get('verified_repair')) is bool]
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
    print(f"\nwrote {HERE/a.out}: {accounting(rows)}")
    if STOPPED.is_set():
        raise SystemExit('batch stopped; scheduled and completed rows saved')
if __name__=='__main__': main()
