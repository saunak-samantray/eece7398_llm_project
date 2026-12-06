#!/usr/bin/env python3
"""Generate and verify fault instances for one reference circuit.

usage: generate.py <circuit_id> [--fuzz N] [--combined N]

Retention rule (proposal II-B), enforced per candidate:
  1. the reference passes every visible spec at ALL nine conditions (else generation aborts),
  2. the faulty netlist still SIMULATES but measurably FAILS >=1 spec,
  3. reversing the recorded patch restores the reference BYTE-FOR-BYTE and it passes again,
  4. the instance is distinct from those already retained.
Parse errors, non-convergence and no-op mutations are rejected with the reason recorded.
"""
import sys,json,re,shutil,subprocess,random
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
ROOT=next((d for d in HERE.parents if (d/'dataset-build').is_dir()),None)  # case paths are relative to this
if ROOT is None: raise SystemExit('cannot locate the project root: no parent of '
                                  f'{HERE} contains a dataset-build/ directory')
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent))
import fault_ops as F
import re
from patches import apply, apply_any, make_chain, sha, PatchError
from circuits import CIRCUITS

class Ctx:
    def __init__(self,cid):
        self.cid=cid; self.ref=HERE/'references'/cid; self.out=HERE/'instances'/cid
        self.spec=json.loads((self.ref/'spec.json').read_text()); self.lim=self.spec['visible_specs']
        self.dut=(self.ref/'dut.spice').read_text(); self.params=(self.ref/'params.cir').read_text()
        # The outer limit must be larger than the worst case the evaluator can legitimately take,
        # or a slow-but-valid circuit is killed and reported as a crash. Each evaluator caps a
        # SINGLE operating point; the grid has nine of them, run one after another. A flat 3600s
        # here was smaller than 9 x 600s, so on the five circuits that allow 600s per point a
        # slow grid raised TimeoutExpired instead of returning results - which is what killed the
        # fan_smc pass on 5 December. Derive it from the evaluator's own cap instead of guessing.
        m=re.search(r'timeout=(\d+)',(self.ref/'evaluator.py').read_text())
        self.point_timeout=int(m.group(1)) if m else 600
        self.grid_timeout=9*self.point_timeout+600      # nine points, plus start-up and parsing
    def check(self,metrics):
        bad=[]
        for k,s in self.lim.items():
            v=metrics.get(k)
            if v is None: bad.append(k); continue
            op=s['op']
            if op=='between': ok=s['lo']<=v<=s['hi']
            elif op=='>': ok=v>s['limit']
            elif op=='<': ok=v<s['limit']
            else: raise ValueError(f'unknown spec op {op!r} for {k}')   # was silently graded as '<'
            if not ok: bad.append(k)
        return bad
    def evaluate(self,dut,params,case,quick=True):
        res=case/'result.json'
        cmd=[sys.executable,str(self.ref/'evaluator.py'),str(dut),str(res),str(case),str(params)]
        if quick: cmd.append('--quick')
        lim=self.point_timeout+300 if quick else self.grid_timeout
        try:
            subprocess.run(cmd,capture_output=True,text=True,timeout=lim)
        except subprocess.TimeoutExpired:
            # Returning the failure dict rather than raising: this is called from inside worker
            # threads whose exception would propagate out of ThreadPoolExecutor.map and abandon
            # every other candidate's completed work before anything was written.
            return dict(simulation_ok=False,conditions={},
                        diagnostics=[f'evaluator exceeded {lim}s'])
        if not res.exists():
            return dict(simulation_ok=False,conditions={},diagnostics=['evaluator produced no result'])
        try: return json.loads(res.read_text())
        except ValueError as e:
            return dict(simulation_ok=False,conditions={},diagnostics=[f'unreadable result: {e}'])

def nominal_key(c):
    """Condition key of the nominal point: the MIDDLE supply at 27 C.

    Five of the ten decks (fan_smc, ref_R1_bandgap, lb_opamp_8_7/33_7/47_9) run on
    1.8/1.89/1.98 V, so their nominal is 1.89 V, not 1.8 V.
    """
    if not c: return None
    vs=sorted({k.rsplit('_',1)[0] for k in c},key=float)
    return f'{vs[len(vs)//2]}_27'

def nominal(r):
    """The circuit's own nominal point: the MIDDLE supply at 27 C.

    This was a hardcoded '1.8_27' with a fallback to the first condition. On a quick result the
    fallback was right by accident - a quick run emits exactly one point, so whatever it held was
    returned. On a nine-point grid '1.8_27' is present but is NOT nominal for the two decks whose
    middle supply is 1.89 V (fan_smc, ref_R1_bandgap), so a stored metric measured at 1.89 V got
    compared against the 1.8 V point and looked like a regression. Every evaluator picks its own
    one-point run as pts=[FULL[len(FULL)//2]]; deriving the key from the supplies actually present
    reproduces that choice for quick and full results alike, and for both supply families
    (1.62/1.8/1.98 and 1.8/1.89/1.98).
    """
    c=r.get('conditions') or {}
    if not c: return {}
    return c.get(nominal_key(c)) or list(c.values())[0]

def verify(ctx,cand,idx):
    name,cat,method,fname,patch=cand
    case=ctx.out/f'cand-{idx:03d}'
    if case.exists(): shutil.rmtree(case)
    case.mkdir(parents=True)
    base=(ctx.dut if fname=='dut.spice' else ctx.params)
    try: faulty=apply_any(base.encode(),patch)
    except PatchError as e: return dict(status='rejected',generation_method=method,reason=f'patch failed: {e}',name=name,category=cat)
    dp,pp=case/'dut.spice',case/'params.cir'
    dp.write_text(faulty.decode() if fname=='dut.spice' else ctx.dut)
    pp.write_text(faulty.decode() if fname=='params.cir' else ctx.params)
    r=ctx.evaluate(dp,pp,case/'faulty'); n=nominal(r)
    if not r['simulation_ok']:
        return dict(status='rejected',generation_method=method,reason='does not simulate: '+(n.get('reason') or ';'.join(r['diagnostics'])[:110]),
                    name=name,category=cat,target=patch['target'])
    failing=ctx.check(n.get('metrics',{}))
    if not failing:
        return dict(status='rejected',generation_method=method,reason='simulates and still passes every visible spec (no observable failure)',
                    name=name,category=cat,target=patch['target'],metrics=n.get('metrics'))
    rev=apply_any(faulty,patch,reverse=True); sha_ok=(sha(rev)==sha(base.encode()))
    rp=case/'reversed'; rp.mkdir(exist_ok=True)
    rd,rpar=rp/'dut.spice',rp/'params.cir'
    rd.write_text(rev.decode() if fname=='dut.spice' else ctx.dut)
    rpar.write_text(rev.decode() if fname=='params.cir' else ctx.params)
    rr=ctx.evaluate(rd,rpar,rp/'eval')
    rev_ok=rr['simulation_ok'] and not ctx.check(nominal(rr).get('metrics',{}))
    if not (sha_ok and rev_ok):
        return dict(status='rejected',generation_method=method,reason=f'not reversible (sha_match={sha_ok}, reversed_passes={rev_ok})',
                    name=name,category=cat,target=patch['target'])
    return dict(status='retained',name=name,category=cat,generation_method=method,target_file=fname,
                target=patch['target'],failing_specs=failing,metrics_nominal=n.get('metrics'),
                patch=patch,reversal=dict(sha256_identical=sha_ok,reversed_passes=rev_ok),case=str(case.relative_to(ROOT)))   # relative: an absolute path breaks a relocated copy

def param_style(params):
    """Three sizing conventions in this dataset:
       perline - LOADBench: one `.param NAME=VAL` per line in params.cir
       inline  - fan_smc:   `+ NAME=VAL NAME2=VAL2` continuation block
       device  - flat decks (B1/R1): no params file at all, sizing lives on the device cards"""
    if re.search(r'(?im)^\.param\s+\w+\s*=',params): return 'perline'
    if re.search(r'(?m)^\+.*\w+\s*=',params): return 'inline'
    return 'device'

def candidates(ctx,n_fuzz=6,n_comb=0):
    style=param_style(ctx.params)
    lines={l.split()[0]:l.split() for l in F.device_lines(ctx.dut)}
    in1=[k for k,t in lines.items() if t[2]=='in1']
    outd=[k for k,t in lines.items() if t[1]=='out']
    diode=[k for k,t in lines.items() if t[1]==t[2]]
    c=[]
    if style=='perline':
        if in1:
            w=F.resolve(ctx.params,'param_w'+in1[0][1:])
            c.append(('rb1-param-input-width','parameter','rule_based','params.cir',
                      F.op_parameter(ctx.params,w,0.05,seed=101)))  # 20x: gentler factors passed the specs
        alias=[k for k in F.param_map(ctx.params)[1] if k.startswith('param_w')]
        if alias:
            c.append(('rb2-param-break-input-match','parameter','rule_based','params.cir',
                      F.op_break_match(ctx.params,alias[0],0.1,seed=102)))
    elif style=='device':
        from patches import scale_device_parameter
        for inst,par,fac,tag in ((devs0[0] if (devs0:=list(lines)) else None,'w',0.1,'rb1-param-device-width'),
                                 (devs0[1] if len(devs0)>1 else None,'l',5.0,'rb2-param-device-length')):
            if not inst: continue
            try: c.append((tag,'parameter','rule_based','dut.spice',
                           scale_device_parameter(ctx.dut.encode(),inst,par,fac,seed=101)))
            except PatchError: pass
    else:
        for nm,fac,tag in (('W',0.05,'rb1-param-width'),('M',6.0,'rb2-param-multiplier')):
            cand=[p for p in F.inline_params(ctx.params) if f'_{nm}_' in p or p.endswith('_'+nm)]
            for p in cand:
                try:
                    c.append((tag,'parameter','rule_based','params.cir',
                              F.op_param_inline(ctx.params,p,fac,seed=101 if nm=='W' else 102))); break
                except PatchError: continue
    if outd:
        c.append(('rb3-conn-output-gate-drain-swap','connectivity','rule_based','dut.spice',
                  F.op_pin_swap(ctx.dut,outd[0],0,1,seed=103)))
    if diode:
        c.append(('rb4-struct-remove-diode-load','structural','rule_based','dut.spice',
                  F.op_remove(ctx.dut,diode[0],seed=104)))
    # passives carry a filter's transfer function and a reference's resistor ratios, so they are
    # first-class fault targets wherever the DUT has them
    pas=[l.split()[0] for l in F.passive_lines(ctx.dut)]
    if pas:
        caps=[p for p in pas if p.upper().startswith('C')]; res=[p for p in pas if p.upper().startswith('R')]
        for tgt,fac,tag in ((caps[0] if caps else None,4.0,'rb5-param-passive-cap'),
                            (res[0] if res else None,0.25,'rb6-param-passive-res')):
            if tgt:
                try: c.append((tag,'parameter','rule_based','dut.spice',
                               F.op_scale_passive(ctx.dut,tgt,fac,seed=105)))
                except PatchError: pass
        if len(pas)>1:
            try: c.append(('rb7-struct-remove-passive','structural','rule_based','dut.spice',
                           F.op_remove_passive(ctx.dut,pas[-1],seed=106)))
            except PatchError: pass
    rng=random.Random(2026); devs=list(lines); nets=F.nets(ctx.dut); tried=set(); fz=0; guard=0
    while fz<n_fuzz and guard<400:
        guard+=1; cat=rng.choice(['parameter','connectivity','structural']); d=rng.choice(devs)
        try:
            if pas and rng.random()<0.45:            # sample the passive network too
                pt_name=rng.choice(pas)
                if cat=='parameter':
                    f=rng.choice([0.1,0.3,3.0,10.0]); key=('p',pt_name,f)
                    if key in tried: continue
                    tried.add(key); pt=F.op_scale_passive(ctx.dut,pt_name,f,seed=200+fz)
                elif cat=='structural':
                    key=('p',pt_name,'rm')
                    if key in tried: continue
                    tried.add(key); pt=F.op_remove_passive(ctx.dut,pt_name,seed=200+fz)
                else:
                    term=rng.choice([1,2]); nn=rng.choice(nets); key=('p',pt_name,term,nn)
                    if key in tried: continue
                    tried.add(key); pt=F.op_rewire_passive(ctx.dut,pt_name,term,nn,seed=200+fz)
                c.append((f'fz{fz+1}-{cat}',cat,'fuzzed','dut.spice',pt)); fz+=1; continue
            if cat=='parameter':
                f=rng.choice([0.1,0.25,4.0,10.0])
                if style=='device':
                    from patches import scale_device_parameter
                    par=rng.choice(['w','l','m']); key=(cat,d,par,f)
                    if key in tried: continue
                    tried.add(key)
                    pt=scale_device_parameter(ctx.dut.encode(),d,par,f,seed=200+fz)
                    c.append((f'fz{fz+1}-{cat}',cat,'fuzzed','dut.spice',pt)); fz+=1; continue
                if style=='inline':
                    p=rng.choice(F.inline_params(ctx.params)); key=(cat,p,f)
                    if key in tried: continue
                    tried.add(key); pt=F.op_param_inline(ctx.params,p,f,seed=200+fz); fl='params.cir'
                    c.append((f'fz{fz+1}-{cat}',cat,'fuzzed',fl,pt)); fz+=1; continue
                p=rng.choice(['param_w','param_l','param_m'])+d[1:]
                _l,_a=F.param_map(ctx.params)
                if p in _a and rng.random()<0.5:
                    key=(cat,'break',p,f)
                    if key in tried: continue
                    tried.add(key); pt=F.op_break_match(ctx.params,p,f,seed=200+fz)
                else:
                    p=F.resolve(ctx.params,p); key=(cat,p,f)
                    if key in tried: continue
                    tried.add(key); pt=F.op_parameter(ctx.params,p,f,seed=200+fz)
                fl='params.cir'
            elif cat=='connectivity':
                i,j=rng.sample(range(4),2)
                if rng.random()<0.5:
                    key=(cat,d,i,j)
                    if key in tried: continue
                    tried.add(key); pt=F.op_pin_swap(ctx.dut,d,i,j,seed=200+fz)
                else:
                    nn=rng.choice(nets); key=(cat,d,i,nn)
                    if key in tried: continue
                    tried.add(key); pt=F.op_rewire(ctx.dut,d,i,nn,seed=200+fz)
                fl='dut.spice'
            else:
                op=rng.choice(['remove','swap_type']); key=(cat,d,op)
                if key in tried: continue
                tried.add(key)
                pt=(F.op_remove if op=='remove' else F.op_swap_type)(ctx.dut,d,seed=200+fz); fl='dut.spice'
        except PatchError: continue
        c.append((f'fz{fz+1}-{cat}',cat,'fuzzed',fl,pt)); fz+=1
    c+=combined(ctx,c,rng,n_comb)
    return c

def combined(ctx,singles,rng,n=3):
    """Combined faults (proposal II.B), built only from parts that already passed the single-fault
    operators. Part 2 is generated against the INTERMEDIATE netlist, so the chain is a real
    sequence rather than two independent edits, and stays reversible link by link."""
    out=[]
    if n<=0: return out
    pool=[x for x in singles if x[4].get('kind')!='chain']
    by_file={}
    for x in pool: by_file.setdefault(x[3],[]).append(x)
    made=0; guard=0
    while made<n and guard<120:
        guard+=1
        fname=rng.choice(list(by_file)) if by_file else None
        if not fname or len(by_file[fname])<2: continue   # resample; `break` gave up entirely
        a,b=rng.sample(by_file[fname],2)
        if a[4]['target'].split(':')[0].split('.')[0]==b[4]['target'].split(':')[0].split('.')[0]:
            continue                      # two edits to the same element is still one fault site
        base=(ctx.dut if fname=='dut.spice' else ctx.params).encode()
        try:
            mid=apply(base,a[4])
            p2=F.remake(mid.decode(),b[4])     # rebuild part 2 against the intermediate
            ch=make_chain([a[4],p2],target=f"{a[4]['target']} + {p2['target']}")
        except (PatchError,ValueError,KeyError): continue
        made+=1
        out.append((f'cb{made}-combined','combined','combined',fname,ch))
    return out

def main():
    cid=sys.argv[1]; n_fuzz=int(sys.argv[sys.argv.index('--fuzz')+1]) if '--fuzz' in sys.argv else 6
    n_comb=int(sys.argv[sys.argv.index('--combined')+1]) if '--combined' in sys.argv else 0
    ctx=Ctx(cid); ctx.out.mkdir(parents=True,exist_ok=True)
    g=ctx.out/'reference-check'
    if g.exists(): shutil.rmtree(g)
    r0=ctx.evaluate(ctx.ref/'dut.spice',ctx.ref/'params.cir',g,quick=False)
    per={c:ctx.check(v.get('metrics',{})) for c,v in r0['conditions'].items()}
    ok=r0['simulation_ok'] and not any(per.values())
    print(f'[{cid}] reference simulates={r0["simulation_ok"]} passes_all_points={ok}')
    if not ok:
        print('  ABORT: reference does not pass; no faults may be generated.',{k:v for k,v in per.items() if v}); return 1
    cands=candidates(ctx,n_fuzz,n_comb)
    with ThreadPoolExecutor(4) as ex: recs=list(ex.map(lambda a:verify(ctx,a[1],a[0]),enumerate(cands,1)))
    seen=set(); final=[]
    for r in recs:
        if r['status']=='retained':
            # Compare the FAULTY NETLIST, not the label. (category,target) let two byte-identical
            # circuits through whenever their target strings differed in order ('A + B' vs
            # 'B + A'), and rejected two different circuits whenever their labels collided -
            # scale_device_parameter's target is 'XM1.w' with no factor in it.
            sig=(r['target_file'],r['patch']['faulty_sha256'])
            if sig in seen:
                r={k:v for k,v in r.items() if k not in ('patch','case','failing_specs',
                                                         'metrics_nominal','reversal','grid')}
                r={**r,'status':'rejected','reason':'duplicate: identical faulty netlist'}
            else: seen.add(sig)
        final.append(r)
    lines={l.split()[0]:l for l in F.device_lines(ctx.dut)}
    (ctx.out/'instances.json').write_text(json.dumps(dict(
        circuit_id=cid,family=ctx.spec['family'],split=ctx.spec['split'],provenance=ctx.spec['source'],
        simulator=ctx.spec['simulator'],pdk=ctx.spec['pdk'],visible_specs=ctx.lim,
        conditions=ctx.spec['conditions'],component_count=len(lines),
        reference_sha256=dict(dut=sha(ctx.dut.encode()),params=sha(ctx.params.encode())),
        instances=final),indent=1))
    k=sum(1 for r in final if r['status']=='retained')
    for r in final:
        if r['status']=='retained': print(f"  RETAINED {r['name'][:30]:31s} {r['category']:12s} {r['target'][:34]:35s} fails={r['failing_specs']}")
        else: print(f"  rejected {r['name'][:30]:31s} {r.get('category',''):12s} {r['reason'][:66]}")
    print(f'  yield: {k}/{len(final)}')
    return 0
if __name__=='__main__': sys.exit(main())
