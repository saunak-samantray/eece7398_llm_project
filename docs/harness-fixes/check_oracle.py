"""Read-only acceptance checks for Saunak's fresh Task 8 oracle evidence."""
import argparse
import math
import json
import tempfile
import importlib.util
from pathlib import Path
import sys

STAGE = Path(__file__).resolve().parents[2]/'dataset-build/stage5-eval'
sys.path.insert(0, str(STAGE))
import candidates
import hidden_tests
import task_builder
import broker_probe
from task_builder import public_netlist, starting_netlist
from grade_io import finite, read_result, validate_grid
from task_ctx import Circuit, circuits_for


def require(ok, message):
    if not ok:
        raise ValueError(message)


def compare_feedback(left, right, tag):
    require(left.keys() == right.keys(), tag+' metric names')
    for name, a in left.items():
        b = right[name]
        if a is None or b is None:
            require(a is b, tag+' missing measurement '+name)
        else:
            require(finite(a) and finite(b) and math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12),
                    tag+' B/C disagreement '+name)


SOURCES = {'original':'blatant','subtle':'subtle','blatant3':'blatant3'}


def catalogue(source):
    tasks = {(cid, inst['name']):inst for cid in circuits_for('held_out')
             for inst in Circuit(cid).instances(source=source)}
    require(tasks, 'empty held-out catalog')
    return tasks


def inspect_catalog(source):
    tasks = catalogue(source)
    for cid in sorted({key[0] for key in tasks}):
        circuit = Circuit(cid)
        spec = importlib.util.spec_from_file_location('oracle_evaluator',circuit.evaluator)
        evaluator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(evaluator)
        keys = [f'{v}_{t}' for v,t in evaluator.FULL]
        require(len(keys)==len(circuit.grid) and set(keys)==circuit.grid and
                circuit.nominal in keys and circuit.nominal_point in evaluator.FULL, cid+' evaluator grid')
        reference=candidates.files(circuit.ref)
        candidates.validate(reference)
        for (task_cid,name),inst in tasks.items():
            if task_cid!=cid:
                continue
            raw=tuple(starting_netlist(inst,circuit,f) for f in candidates.FILES)
            initial=tuple(map(public_netlist,raw))
            candidates.validate(initial)
            directory=list(initial)
            index=candidates.FILES.index(inst['target_file'])
            directory[index]=public_netlist(task_builder.apply_any(raw[index],inst['patch'],reverse=True))
            require(tuple(directory)==reference, name+' inverse bytes')
    print(f'{source}: inspected {len(tasks)} held-out instances')


def check(path, smoke=False, source='blatant', controls=False):
    batch = read_result(path)
    require(batch.get('faults', 'blatant')==source and batch.get('split','held_out')=='held_out','batch cohort')
    tasks = catalogue(source)
    conditions = 'BC' if smoke else 'A'
    rows = batch['rows']
    manifest = read_result(Path(str(path)+'.schedule.json'))
    agents = ['oracle','noop'] if controls else ['oracle']
    # Compatibility for archived, explicitly selected stub smoke runs. The full
    # release gate uses broker_smoke below, with one task per catalog circuit.
    if smoke:
        subset={(r['circuit'],r['instance']) for r in rows}
        require(subset and subset<=tasks.keys(), 'unknown smoke task')
    else:
        subset=tasks.keys()
    expected = {(cid,name,cond,agent) for cid,name in subset for cond in conditions for agent in agents}
    count = len(expected)
    require(len(expected)==len(rows)==count, 'missing or duplicate scheduled tasks')
    require({(r['circuit'],r['instance'],r['condition'],r['agent']) for r in rows}==expected, 'cohort differs')
    manifest_keys={(r['circuit'],r['instance'],r['condition'],r['agent']) for r in manifest}
    require(len(manifest)==count and manifest_keys==expected and all(r['trial']==1 for r in manifest),'schedule differs')
    accounting = batch['accounting']
    for key, value in dict(scheduled=count,evaluable=count,verified_repair=count//len(agents),
                           unresolved=0,infrastructure_failure=0,grader_timeout=0,invalid_submission=0).items():
        require(accounting[key]==value,f'accounting.{key}: expected {value}, got {accounting[key]}')
    feedback = {}
    for row in rows:
        cid, name, cond = (row[k] for k in ('circuit','instance','condition'))
        agent=row['agent']
        tag=f'{cid}__{name}__{cond}__{agent}'
        run=Path(batch['run_root'])/tag
        require(agent in agents and row['trial']==1,tag+' agent/trial')
        require(row['agent_status']=='completed' and row['status']==('verified' if agent=='oracle' else 'electrical_failure'),tag+' status')
        require(not row['diagnosis_errors'] and not row.get('agent_error'),tag+' diagnostics')
        circuit=Circuit(cid)
        grade=read_result(run/'graded/electrical-grade.json')
        inst=tasks[cid,name]
        initial=tuple(public_netlist(starting_netlist(inst,circuit,f)) for f in candidates.FILES)
        if agent=='noop':
            payload=read_result(run/'graded/visible.json')
            validate_grid(circuit,payload)
            history=read_result(run/'candidate-history.json')
            key=candidates.digest(initial)
            require(grade['status']==row['status'] and grade['verified_repair'] is False and
                    row['verified_repair'] is False and candidates.files(run/'graded')==initial and
                    grade['candidate_sha256']==row['candidate_sha256']==key and
                    history['candidates']==[{'id':0,'hash':key}] and history['last_accepted']==0 and
                    row['candidate_id']==grade['candidate_id']==0 and row['sim_calls']==0 and
                    not history['calls'],tag+' unrepaired evidence')
            raw_visible = payload['simulation_ok'] and all(
                not hidden_tests._fails(p['metrics'][k],v) for p in payload['conditions'].values()
                for k,v in circuit.vis.items())
            require(raw_visible is grade['visible_pass'] and grade['legal'] is payload['simulation_ok'],tag+' raw verdict')
            if payload['simulation_ok']:
                with tempfile.TemporaryDirectory() as tmp:
                    raw_hidden=hidden_tests.run(None,None,tmp,circuit,precomputed=payload,case_dir=run/'graded/vis')
                require(raw_hidden['all_passed'] is grade['hidden_pass'], tag+' hidden log verdict')
            require(any(row[k] is False for k in ('visible_pass','hidden_pass')) and
                    all(type(row[k]) is bool and row[k] is grade[k] for k in
                        ('legal','visible_pass','hidden_pass')), tag+' negative verdict')
            print(f"{tag} visible={grade['visible_pass']} hidden={grade['hidden_pass']}")
            continue
        for k in ('legal','visible_pass','hidden_pass','verified_repair'):
            require(grade[k] is True and row[k] is True,tag+' '+k)
        payload = read_result(run/'graded/visible.json')
        validate_grid(circuit, payload)
        require(payload['simulation_ok'] and all(not hidden_tests._fails(p['metrics'][key], spec)
                for p in payload['conditions'].values() for key, spec in circuit.vis.items()), tag+' raw visible values')
        require(set(grade['visible_detail'])==circuit.grid and not any(grade['visible_detail'].values()),tag+' visible grid')
        hid=grade['hidden_detail']
        require(hid['all_passed'] is True and hid['H1_corners']['passed'] is True and
                set(hid['H1_corners']['detail'])==circuit.grid-{circuit.nominal},tag+' H1')
        probes = set(circuit.probes)
        require(set(hid['H4_probes']) == probes-{'offset_abs_V','idd_abs_A'}, tag+' H4 probe set')
        for label, applies in [('H2_offset', 'offset_abs_V' in probes), ('H3_supply_current', 'idd_abs_A' in probes),
                               ('H5_grid_spread', cid in hidden_tests.HIDDEN_SPREAD)]:
            require(hid[label]['applicable'] is applies, tag+' applicability '+label)
        require(all(x['applicable'] is True for x in hid['H4_probes'].values()), tag+' H4 applicability')
        extra=[hid[k] for k in ('H2_offset','H3_supply_current','H5_grid_spread')]+list(hid['H4_probes'].values())
        require(all(x['passed'] is True for x in extra if x['applicable']),tag+' applicable hidden probe')
        if controls:
            for item in extra:
                if item['applicable']:
                    op=item.get('op','<')
                    margin=(item['limit']-item['value']) if op=='<' else (item['value']-item['limit'])
                    require(finite(margin) and margin>0,tag+' hidden margin')
            margins = {k: (v['value']-v['limit'] if v.get('op')=='>' else v['limit']-v['value'])
                       for k,v in {**hid['H4_probes'],**{k:hid[k] for k in
                         ('H2_offset','H3_supply_current','H5_grid_spread')}}.items() if v['applicable']}
            print(f'{tag} hidden margins (native units) {margins}')
        pair=candidates.files(run/'graded')
        require(pair==candidates.files(circuit.ref),tag+' inverse did not restore frozen reference bytes')
        history=read_result(run/'candidate-history.json')
        require(history['condition'] == cond and history['max_candidates'] == 5 and
                history['max_simulations'] == (5 if smoke else 0), tag+' budget')
        require(history['candidates'] == [{'id':0, 'hash':candidates.digest(initial)},
                                          {'id':1, 'hash':candidates.digest(pair)}], tag+' ledger snapshots')
        require(row['candidate_id']==grade['candidate_id']==history['last_accepted']==1,tag+' candidate')
        require(candidates.digest(pair)==grade['candidate_sha256']==row['candidate_sha256']==
                history['candidates'][-1]['hash'],tag+' hash')
        require(len(history['calls'])==row['sim_calls']==int(smoke),tag+' call count')
        require(not any(e['action']=='denied' for e in history['events']),tag+' refused operation')
        if smoke:
            call,=history['calls']
            require(call['candidate']==0 and call['state']=='completed' and
                    call['result']['ok'] is True and call['result']['nominal']==circuit.nominal,tag+' nominal call')
            require(set(call['result']['metrics'])==set(circuit.vis),tag+' feedback metric keys')
            feedback[cid,name,cond] = call['result']['metrics']
    if smoke:
        for cid,name in subset:
            compare_feedback(feedback[cid,name,'B'],feedback[cid,name,'C'],cid)
    print(f'Accepted {count}/{count} fresh oracle rows in {path}')


def printed_metrics(message, names, condition):
    values={}
    for line in message.splitlines():
        fields=line.split()
        if not fields or fields[0] not in names:
            continue
        name=fields[0]
        require(name not in values, 'duplicate printed metric '+name)
        token=fields[2] if condition=='B' else fields[1]
        values[name]=None if token in ('(no','not') else float(token)
    require(values.keys()==names, 'printed metric set')
    return values


def broker_smoke(source, output):
    output.mkdir(parents=True,exist_ok=False)
    selected={}
    for (cid,name),inst in sorted(catalogue(source).items()):
        selected.setdefault(cid,inst)
    for cid,inst in selected.items():
        circ=Circuit(cid)
        observed={}
        hashes=set()
        for cond in 'BC':
            run=output/cid/cond
            work=run/'public'
            task_builder.build(inst,cond,work,circ)
            listing,read,measurement,repeat=broker_probe.requests(work,['read_task','simulate','simulate'],timeout=2100)
            text=measurement['content'][0]['text']
            (run/'feedback.txt').write_text(text)
            history=candidates.close_task(work)
            (run/'history.json').write_text(json.dumps(history,indent=2))
            require({t['name'] for t in listing['tools']}=={'read_task','submit_candidate','simulate'} and
                    not read['isError'] and not measurement['isError'] and repeat['isError'],cid+' broker operations')
            public=json.loads(read['content'][0]['text'])
            require(set(public)=={'TASK.md','spec.json',*candidates.FILES}, cid+' read surface')
            key=candidates.digest(tuple(public[f].encode() for f in candidates.FILES))
            hashes.add(key)
            require(history['candidates']==[{'id':0,'hash':key}] and len(history['calls'])==1 and
                    f'candidate 0 ({key})' in text,cid+' reservation')
            call,=history['calls']
            require(call['candidate']==0 and call['state']=='completed' and
                    call['result']['ok'] is True and call['result']['nominal']==circ.nominal,cid+' nominal')
            observed[cond]=printed_metrics(text,circ.vis.keys(),cond)
            compare_feedback(observed[cond],call['result']['metrics'],cid+' printed/ledger')
        compare_feedback(observed['B'],observed['C'],cid)
        require(len(hashes)==1,cid+' paired bytes')
    print(f'{source}: accepted broker feedback on {len(selected)} circuits')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results',type=Path,nargs='?')
    parser.add_argument('--faults',choices=SOURCES,default='original')
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--smoke',action='store_true',help='read a legacy selected stub smoke batch')
    mode.add_argument('--inspect',action='store_true')
    mode.add_argument('--broker-smoke',type=Path,metavar='NEW_DIRECTORY')
    args=parser.parse_args()
    source=SOURCES[args.faults]
    if args.inspect:
        inspect_catalog(source)
    elif args.broker_smoke:
        broker_smoke(source,args.broker_smoke)
    elif args.results:
        check(args.results,smoke=args.smoke,source=source,controls=not args.smoke)
    else:
        parser.error('provide a results file, --inspect, or --broker-smoke')
