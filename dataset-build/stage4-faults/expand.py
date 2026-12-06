#!/usr/bin/env python3
"""Widen the fault space: enumerate every site the new operators can reach, screen, confirm.

Built to audit/DATASET-EXPANSION-PROMPT.md. The retention rule is the one generate.py already
enforces and is not relaxed here:
  1. the candidate must still SIMULATE,
  2. it must measurably FAIL at least one visible spec at the nominal point,
  3. reversing the patch must restore the reference BYTE-FOR-BYTE,
  4. it must be distinct from everything already retained, here and in instances.json.

One deliberate difference from generate.py, for speed. generate.py re-simulates the reversed
netlist to prove it passes. When the reversal is byte-identical to the reference - which
condition 3 has just established by fingerprint - that simulation can only reproduce the
reference check already run at the top of this script over all nine conditions. It is skipped,
and the record says so. A reversal that is NOT byte-identical is rejected outright, so no
instance is ever retained on an unproven reversal.

usage: expand.py <circuit_id> [--workers N] [--cap-value N] [--screen-only]
"""
import sys,json,re,shutil,subprocess,itertools,collections,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
ROOT=next(d for d in HERE.parents if (d/'dataset-build').is_dir())
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent))
import fault_ops as F
from patches import apply_any, sha, PatchError
from generate import Ctx, nominal

MIN_DEV=0.05   # a value shape that moves the number by less than this can never break a spec
SCREEN_T=[None]
CAL_BASE=[None]   # the reference's own serial runtime, so a timeout rejection is auditable # screening time limit, set at startup from the reference's own runtime

def timed_evaluate(ctx,dut,params,case,quick=True,limit=None):
    """ctx.evaluate with a time limit, so a candidate that will not converge is dropped in
    seconds instead of burning the simulator's full 300s-per-point timeout.

    The limit is NOT a judgement that the circuit is broken, and is never reported as one. A
    candidate that exceeds it is rejected with its own reason, which names the limit and the
    reference's own runtime, so the rejection table never claims more than was measured."""
    import subprocess
    res=case/'result.json'; case.mkdir(parents=True,exist_ok=True)
    cmd=[sys.executable,str(ctx.ref/'evaluator.py'),str(dut),str(res),str(case),str(params)]
    if quick: cmd.append('--quick')
    try: subprocess.run(cmd,capture_output=True,text=True,timeout=limit or 3600)
    except subprocess.TimeoutExpired:
        return dict(simulation_ok=False,conditions={},timed_out=True,
                    diagnostics=[f'exceeded the {limit:.0f}s screening limit'])
    return json.loads(res.read_text()) if res.exists() else dict(
        simulation_ok=False,conditions={},diagnostics=['evaluator produced no result'])

def calibrate(ctx,workers=1):
    """Set the screening time limit from how long ONE nominal point takes on THIS circuit.

    The circuits differ by two orders of magnitude - a Sallen-Key point is under half a second,
    a fan_smc point is minutes - so a fixed limit would either be useless on one or unfair on
    the other. Five times the reference's own runtime, never under 90s."""
    import time as _t
    _s=_t.time()
    # one pass per calibration directory: all three passes call this, and a shared scratch dir
    # would have two concurrent passes overwrite each other's timing run.
    cal=ctx.out/'expand'/f'calib-{Path(sys.argv[0]).stem}'
    r=timed_evaluate(ctx,ctx.ref/'dut.spice',ctx.ref/'params.cir',cal,limit=900)
    base=_t.time()-_s
    if r.get('timed_out') or not r.get('simulation_ok'):
        print(f'[{ctx.cid}] WARNING: calibration run did not complete; using the 90s floor',flush=True)
        base=0.0
    # The calibration is ONE serial run of the healthy reference on an idle machine. Screening
    # then runs `workers` deliberately-broken decks at once, which are harder to converge and
    # compete for the same cores, so 5x a serial healthy run is not an upper bound on them.
    SCREEN_T[0]=max(90.0,5*base*max(1,workers))
    CAL_BASE[0]=base
    print(f'[{ctx.cid}] one nominal point takes {base:.0f}s serial; screening limit '
          f'{SCREEN_T[0]:.0f}s at {workers} workers',flush=True)
    return SCREEN_T[0]

def reduced_pdk(ctx):
    """True when this circuit's library carries only the low-threshold models."""
    return 'reduced_pdk' in (ctx.ref/'testbench.cir').read_text()

def mos_lines(ctx):
    out={}
    for ln in F.device_lines(ctx.dut):
        t=ln.split()
        m=F._model_of(ln)
        if m and 'fet' in m and len(t)>=6: out[t[0]]=t
    return out

def candidates(ctx,cap_value=24):
    """Every site the new operators can reach, as (name, category, method, file, patch)."""
    c=[]; seed=itertools.count(900)
    def add(tag,cat,meth,fname,fn,*a):
        try: c.append((tag,cat,meth,fname,fn(*a,seed=next(seed))))
        except (PatchError,ValueError,IndexError,KeyError): pass

    # 1. port order, on every subcircuit header and every internal call
    for name,(line,slots) in F.subckt_defs(ctx.dut).items():
        for i,j in itertools.combinations(range(len(slots)),2):
            add(f'po-hdr-{name[:14]}-{i}{j}','connectivity','port_order','dut.spice',
                F.op_port_order,ctx.dut,name,i,j)
    for ln in F.subckt_calls(ctx.dut):
        inst=ln.split()[0]; n=len(ln.split())-2
        for i,j in itertools.combinations(range(n),2):
            add(f'po-call-{inst}-{i}{j}','connectivity','port_order','dut.spice',
                F.op_port_order,ctx.dut,inst,i,j)

    # 2. reversed mirror: diode-connect a device that should follow, or release one that should lead
    mos=mos_lines(ctx)
    for inst,t in mos.items():
        if t[1]!=t[2]:
            add(f'mr-diode-{inst}','connectivity','mirror','dut.spice',F.op_mirror_reverse,ctx.dut,inst)
    allnets=F.nets(ctx.dut)
    for inst in F.diode_connected(ctx.dut):
        # release the tie onto the nets a real mis-wire would reach: the other diodes' gates
        if inst not in mos: continue   # diode_connected() admits cards mos_lines() does not
        for tgt in [n for n in allnets if n!=mos[inst][1]][:4]:
            add(f'mr-release-{inst}-{tgt[:10]}','connectivity','mirror','dut.spice',
                F.op_mirror_release,ctx.dut,inst,tgt)

    # 3/5. wrong threshold flavour, and n/p swap - both need the model to exist in this library
    if not reduced_pdk(ctx):
        for inst,t in mos.items():
            cur=F._model_of(' '.join(t))
            for to in F.FLAVOURS.get(cur,[]):
                add(f'fl-{inst}-{to.split("__")[1][-3:]}','structural','flavour','dut.spice',
                    F.op_model_flavour,ctx.dut,inst,to)
            add(f'np-{inst}','structural','polarity','dut.spice',F.op_swap_polarity,ctx.dut,inst)

    # 4. wrong passive family
    for ln in F.device_lines(ctx.dut):
        m=F._model_of(ln)
        if m and '__res_' in m:
            add(f'df-{ln.split()[0]}','structural','family','dut.spice',F.op_device_family,ctx.dut,ln.split()[0])

    # 6. named value shapes, capped - the parameter space is far larger than the rest combined
    vs=[]
    for m in re.finditer(r'(?im)^\.param\s+(\w+)\s*=\s*([-+]?[\d.]+(?:[eE][-+]?\d+)?)\s*$',ctx.params):
        for lab,fac in F.value_shapes(m.group(2)):
            if abs(fac-1.0)<MIN_DEV: continue
            vs.append((m.group(1),lab,fac))
    # spread the cap across parameter kinds (w/l/m) and shapes, rather than taking the first N
    bykind=collections.defaultdict(list)
    for p,lab,fac in vs:
        kind=('w' if '_w' in p.lower() else 'l' if '_l' in p.lower() else 'm' if '_m' in p.lower() else 'o')
        bykind[(kind,lab.split('_')[0])].append((p,lab,fac))
    picked=[]
    while len(picked)<cap_value and any(bykind.values()):
        for k in list(bykind):
            if bykind[k] and len(picked)<cap_value: picked.append(bykind[k].pop(0))
    for p,lab,fac in picked:
        add(f'vs-{lab}-{p[-18:]}','parameter','value_shape','params.cir',F.op_parameter,ctx.params,p,fac)
    return c

def demote(rec,reason):
    """Flip a record to rejected and drop the retained-only payload.

    Keeping patch/case/failing_specs on a rejected record leaves a faulty_sha256 belonging to no
    retained instance; the next pass reads it into its duplicate set and rejects a genuinely
    novel candidate as a duplicate."""
    return {**{k:v for k,v in rec.items()
               if k not in ('patch','case','failing_specs','metrics_nominal','reversal','grid')},
            'status':'rejected','reason':reason}

def uniquify(recs):
    """Guarantee instance names are unique, because downstream they are the primary key.

    characterize.py stores each nine-point grid as res[i['name']] and writes it back by name, so
    two instances sharing a name get each OTHER's grid recorded beside their netlist.
    diagnosis.py writes one release directory per name, so one silently overwrites the other.
    Several name tags truncate the token that distinguishes siblings - every LOADBench net
    starts 'FirstStage', so mr-release-XDiodeTransistorNmos1-FirstStage named four different
    circuits. Append the candidate id, which is unique within the pass by construction."""
    import collections as _c
    n=_c.Counter(r['name'] for r in recs)
    for i,r in enumerate(recs):
        if n[r['name']]>1:
            r['name']=f"{r['name']}-{r.get('candidate') or i:04d}" if not r.get('candidate') \
                      else f"{r['name']}-{r['candidate']}"
    names=[r['name'] for r in recs]
    dup=[k for k,v in _c.Counter(names).items() if v>1]
    assert not dup, f'instance names still not unique after uniquify: {dup[:5]}'
    return recs

def detect_indent(path,default=1):
    """The indent an existing JSON file already uses, so a rewrite is a reviewable diff.

    instances.json is written with indent 2 by freeze.py; the expanded-*.json cohorts use 1.
    A writer that picks the wrong one reformats every record, burying a 55-instance change in a
    whole-file diff - and the next freeze.py run reformats it straight back."""
    try:
        for ln in Path(path).read_text().splitlines()[1:6]:
            m=re.match(r'^( +)\S',ln)
            if m: return len(m.group(1))
    except OSError: pass
    return default

def write_json(path,obj,indent=None):
    """Write via a temp file and os.replace, so a kill cannot shred an existing cohort.

    write_text truncates first: a kill mid-write leaves half a JSON where a complete cohort was,
    and the other passes read that file to build their duplicate set."""
    import os as _o
    tmp=Path(str(path)+'.tmp')
    if indent is None: indent=detect_indent(path)
    tmp.write_text(json.dumps(obj,indent=indent))
    _o.replace(tmp,path)

def screen(ctx,cand,idx):
    """screen one candidate, never raising. A single bad candidate must not abort the pass.

    list(ex.map(...)) re-raises the first worker exception in main(), which happens AFTER every
    candidate has been screened and BEFORE anything is written - so one TimeoutExpired, one
    truncated result.json or one unexpected KeyError threw away the whole circuit's work. That
    is how fan_smc and ref_R1 lost their passes. Rejecting the candidate keeps the other 100."""
    try: return _screen(ctx,cand,idx)
    except Exception as e:
        return dict(name=cand[0],category=cand[1],generation_method=cand[2],target_file=cand[3],
                    target=(cand[4] or {}).get('target'),candidate=f'c-{idx:04d}',
                    status='rejected',reason=f'worker error: {type(e).__name__}: {e}')

def _screen(ctx,cand,idx):
    """Simulate one candidate at the nominal point and prove its reversal is byte-identical."""
    name,cat,method,fname,patch=cand
    case=ctx.out/'expand'/f'c-{idx:04d}'
    base=(ctx.dut if fname=='dut.spice' else ctx.params)
    # `candidate` is the one field guaranteed unique within a pass; uniquify() falls back to it
    # when a name tag truncated away the token that distinguished two siblings.
    rec=dict(name=name,candidate=f'c-{idx:04d}',category=cat,generation_method=method,
             target_file=fname,target=patch['target'])
    try: faulty=apply_any(base.encode(),patch)
    except PatchError as e: return {**rec,'status':'rejected','reason':f'patch failed: {e}'}
    try: rev=apply_any(faulty,patch,reverse=True)
    except PatchError as e: return {**rec,'status':'rejected','reason':f'reversal failed: {e}'}
    if sha(rev)!=sha(base.encode()):
        return {**rec,'status':'rejected','reason':'not reversible: reversal is not byte-identical'}
    dp,pp=case/'dut.spice',case/'params.cir'
    want_d=faulty.decode() if fname=='dut.spice' else ctx.dut
    want_p=faulty.decode() if fname=='params.cir' else ctx.params
    # RESUME. A killed pass leaves finished candidate simulations behind, and this used to
    # delete them unread: fan_smc had 106 screened candidates on disk and one screening point
    # costs about 250 s, so starting over is hours of machine time for answers already written.
    # The NETLIST BYTES are what prove this directory holds THIS candidate - the index alone
    # does not, because fixing nets() changed which fault lands on which index. A timed-out
    # result is never banked: that records how busy the machine was, not what the circuit does.
    r=None; res=case/'faulty'/'result.json'
    if res.exists() and dp.exists() and pp.exists() \
       and dp.read_text()==want_d and pp.read_text()==want_p:
        try:
            j=json.loads(res.read_text()); cond=j.get('conditions',{})
            if len(cond)==1 and not any((v or {}).get('reason')=='timeout' for v in cond.values()):
                r=j
        except (ValueError,OSError): r=None
    if r is None:
        if case.exists(): shutil.rmtree(case)
        case.mkdir(parents=True)
        dp.write_text(want_d); pp.write_text(want_p)
        r=timed_evaluate(ctx,dp,pp,case/'faulty',limit=SCREEN_T[0])
    n=nominal(r)
    if r.get('timed_out'):
        return {**rec,'status':'rejected','reason':r['diagnostics'][0],'timed_out':True}
    if not r['simulation_ok']:
        return {**rec,'status':'rejected',
                'reason':'does not simulate: '+((n.get('reason') or ';'.join(r['diagnostics']))[:110])}
    failing=ctx.check(n.get('metrics',{}))
    if not failing:
        return {**rec,'status':'rejected','reason':'simulates and still passes every visible spec',
                'metrics_nominal':n.get('metrics')}
    return {**rec,'status':'retained','failing_specs':failing,'metrics_nominal':n.get('metrics'),
            'patch':patch,'case':str(case.relative_to(ROOT)),
            'reversal':dict(sha256_identical=True,reversed_passes='inherited: reversal is byte-identical to the reference, which passes all nine conditions')}

def confirm(ctx,rec):
    """Re-run over the full nine-point grid, never raising; see screen() for why."""
    try: return _confirm(ctx,rec)
    except Exception as e:
        rec['status']='rejected'; rec['reason']=f'grid failed: {type(e).__name__}: {e}'
        return rec

def _confirm(ctx,rec):
    """Re-run a retained candidate over the full nine-point grid."""
    case=ROOT/rec['case']
    # Same resume rule as screening; a nine-point grid on a slow circuit is most of an hour.
    r=None; res=case/'grid'/'result.json'
    if res.exists():
        try:
            j=json.loads(res.read_text()); cond=j.get('conditions',{})
            if len(cond)==9 and not any((v or {}).get('reason')=='timeout' for v in cond.values()):
                r=j
        except (ValueError,OSError): r=None
    if r is None:
        r=ctx.evaluate(case/'dut.spice',case/'params.cir',case/'grid',quick=False)
    rec['grid']={'conditions':{k:{'simulates':v['ok'],'failing':ctx.check(v.get('metrics',{}) or {}) if v['ok'] else None}
                               for k,v in r['conditions'].items()}}
    rec['conditions_failing']=sum(1 for v in rec['grid']['conditions'].values() if v['failing'])
    rec['conditions_simulating']=sum(1 for v in rec['grid']['conditions'].values() if v['simulates'])
    return rec

def reference_ok(ctx):
    """Nine full simulations of the UNCHANGED circuit; abort the pass unless it passes all nine.

    Retention asks 'does this candidate fail a visible spec?'. That is meaningless if the
    reference already fails one: ctx.check() is difference-free, so every candidate fails it too
    and the pass retains its whole candidate list, faults that change nothing included. Passes 2
    and 3 skipped this check entirely and were saved only by always running after pass 1.

    Reused when the frozen build already ran it on BYTE-IDENTICAL files - on fan_smc it costs
    over an hour and can only reproduce the same answer."""
    cid=ctx.cid
    g=ctx.out/'expand'/'reference-check'
    prev=ctx.out/'reference-check'/'result.json'; frozen=ctx.out/'instances.json'
    r0=None
    if prev.exists() and frozen.exists():
        rec=json.loads(frozen.read_text()).get('reference_sha256') or {}
        cur=dict(dut=sha(ctx.dut.encode()),params=sha(ctx.params.encode()))
        cand=json.loads(prev.read_text())
        if rec==cur and cand.get('simulation_ok') and len(cand.get('conditions',{}))==9:
            r0=cand
            print(f'[{cid}] reference check reused: identical bytes, nine points already verified',flush=True)
    if r0 is None:
        if g.exists(): shutil.rmtree(g)
        r0=ctx.evaluate(ctx.ref/'dut.spice',ctx.ref/'params.cir',g,quick=False)
    per={c:ctx.check(v.get('metrics',{})) for c,v in r0['conditions'].items()}
    if not (r0['simulation_ok'] and not any(per.values())):
        print(f'[{cid}] ABORT: reference does not pass every point',
              {k:v for k,v in per.items() if v},flush=True)
        return False
    return True

def main():
    a=sys.argv[1:]; cid=a[0]
    W=int(a[a.index('--workers')+1]) if '--workers' in a else 8
    CAP=int(a[a.index('--cap-value')+1]) if '--cap-value' in a else 24
    ctx=Ctx(cid); (ctx.out/'expand').mkdir(parents=True,exist_ok=True)
    t0=time.time()
    # The reference check is nine full simulations of a circuit that has not changed. Where the
    # frozen build already ran it on BYTE-IDENTICAL files, re-running it can only reproduce the
    # same answer - on fan_smc it costs over an hour. Reuse it, but only when the recorded
    # fingerprints still match what is on disk; otherwise run it.
    if reference_ok(ctx) is False: return 1
    calibrate(ctx)
    cands=candidates(ctx,CAP)
    print(f'[{cid}] reference ok; {len(cands)} candidates, {W} workers',flush=True)
    with ThreadPoolExecutor(W) as ex:
        recs=list(ex.map(lambda t:screen(ctx,t[1],t[0]),enumerate(cands,1)))
    # de-duplicate: same resulting file, or same element and change
    seen_sha=set(); seen_tgt=set(); kept=[]
    already={i['patch']['faulty_sha256'] for i in
             (json.loads((ctx.out/'instances.json').read_text())['instances']
              if (ctx.out/'instances.json').exists() else [])
             if i.get('patch') and i.get('status')=='retained'}
    for r in recs:
        if r['status']=='retained':
            s=r['patch']['faulty_sha256']
            why=('duplicate of an existing instance' if s in already else
                 'duplicate: identical faulty netlist' if s in seen_sha else
                 'duplicate target' if r['target'] in seen_tgt else None)
            if why: r=demote(r,why)
            else: seen_sha.add(s); seen_tgt.add(r['target'])
        kept.append(r)
    ret=[r for r in kept if r['status']=='retained']
    if '--screen-only' not in a:
        with ThreadPoolExecutor(W) as ex: list(ex.map(lambda r:confirm(ctx,r),ret))
    by=collections.Counter((r['generation_method'],r['status']) for r in kept)
    uniquify(kept)
    write_json(ctx.out/'expanded-instances.json',dict(
        circuit_id=cid,family=ctx.spec['family'],split=ctx.spec['split'],provenance=ctx.spec['source'],
        simulator=ctx.spec['simulator'],pdk=ctx.spec['pdk'],visible_specs=ctx.lim,
        conditions=ctx.spec['conditions'],cohort='expanded-2026-12-05',
        reference_sha256=dict(dut=sha(ctx.dut.encode()),params=sha(ctx.params.encode())),
        instances=kept))
    print(f'[{cid}] retained {len(ret)}/{len(kept)} in {time.time()-t0:.0f}s')
    for m in sorted({k[0] for k in by}):
        print(f"    {m:12s} retained {by[(m,'retained')]:3d} / {by[(m,'retained')]+by[(m,'rejected')]:3d}")
    return 0
if __name__=='__main__': sys.exit(main())
