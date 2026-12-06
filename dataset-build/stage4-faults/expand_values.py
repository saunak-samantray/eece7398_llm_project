#!/usr/bin/env python3
"""Second pass: value-shape faults for the three circuits whose sizing is not one
`.param NAME=VAL` per line.

expand.py's value-shape enumerator reads `.param` lines, so it reaches the seven LOADBench-style
circuits and skips fan_smc (a `+ NAME=VAL` continuation block) and the two flat decks, whose
sizing lives on the device cards themselves. Same three shapes, same retention rule.

usage: expand_values.py <circuit_id> [--workers N] [--cap N]
"""
import sys,re,json,collections,itertools,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent))
import fault_ops as F, expand as E
from patches import PatchError, sha, scale_device_parameter

def candidates(ctx,cap=30):
    c=[]; seed=itertools.count(1900)
    style_inline=bool(re.search(r'(?m)^\+.*\w+\s*=',ctx.params))
    pool=[]
    if style_inline:
        for m in re.finditer(r'(?<![\w.])([A-Za-z]\w*)\s*=\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)(?![\w.])',ctx.params):
            for lab,fac in F.value_shapes(m.group(2)):
                if abs(fac-1.0)<E.MIN_DEV: continue
                pool.append(('inline',m.group(1),lab,fac))
    else:
        for ln in F.device_lines(ctx.dut):
            t=ln.split(); inst=t[0]
            for par in ('w','l','m'):
                mm=re.search(rf'(?<![\w.]){par}\s*=\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)(?![\w.])',ln)
                if not mm: continue
                for lab,fac in F.value_shapes(mm.group(1)):
                    if abs(fac-1.0)<E.MIN_DEV: continue
                    pool.append(('device',(inst,par),lab,fac))
    # spread the cap over (parameter kind, shape) so one kind cannot swallow it
    by=collections.defaultdict(list)
    for kind,key,lab,fac in pool:
        k=key if isinstance(key,str) else key[1]
        tag=('w' if '_w' in str(k).lower() or k=='w' else 'l' if '_l' in str(k).lower() or k=='l'
             else 'm' if '_m' in str(k).lower() or k=='m' else 'o')
        by[(tag,lab.split('_')[0])].append((kind,key,lab,fac))
    picked=[]
    while len(picked)<cap and any(by.values()):
        for k in list(by):
            if by[k] and len(picked)<cap: picked.append(by[k].pop(0))
    for kind,key,lab,fac in picked:
        try:
            if kind=='inline':
                p=F.op_param_inline(ctx.params,key,fac,seed=next(seed)); fname='params.cir'
                nm=f'vs-{lab}-{key[-18:]}'
            else:
                inst,par=key
                p=scale_device_parameter(ctx.dut.encode(),inst,par,fac,seed=next(seed)); fname='dut.spice'
                nm=f'vs-{lab}-{inst}.{par}'
            c.append((nm,'parameter','value_shape',fname,p))
        except (PatchError,ValueError): pass
    return c

def main():
    a=sys.argv[1:]; cid=a[0]
    W=int(a[a.index('--workers')+1]) if '--workers' in a else 8
    CAP=int(a[a.index('--cap')+1]) if '--cap' in a else 30
    ctx=E.Ctx(cid); (ctx.out/'expand').mkdir(parents=True,exist_ok=True)
    if E.reference_ok(ctx) is False: return 1   # see expand_wires.py: retention is difference-free
    t0=time.time(); E.calibrate(ctx,W); cands=candidates(ctx,CAP)
    print(f'[{cid}] {len(cands)} value-shape candidates, {W} workers',flush=True)
    with ThreadPoolExecutor(W) as ex:
        recs=list(ex.map(lambda t:E.screen(ctx,t[1],t[0]),enumerate(cands,5001)))
    # expanded-wires.json was missing from this list, and the orchestrator runs the wire pass
    # FIRST - so the one cohort that could hold a colliding fault was the one not consulted.
    have=set()
    for f in ('instances.json','expanded-instances.json','expanded-wires.json'):
        p=ctx.out/f
        if p.exists():
            have|={i['patch']['faulty_sha256'] for i in json.loads(p.read_text())['instances']
                   if i.get('patch') and i.get('status')=='retained'}
    out=[]
    for r in recs:
        if r['status']=='retained':
            s=r['patch']['faulty_sha256']
            if s in have: r={**r,'status':'rejected','reason':'duplicate of an existing instance'}
            else: have.add(s)
        out.append(r)
    ret=[r for r in out if r['status']=='retained']
    with ThreadPoolExecutor(W) as ex: list(ex.map(lambda r:E.confirm(ctx,r),ret))
    E.uniquify(out)
    E.write_json(ctx.out/'expanded-values.json',dict(
        circuit_id=cid,family=ctx.spec['family'],split=ctx.spec['split'],provenance=ctx.spec['source'],
        simulator=ctx.spec['simulator'],pdk=ctx.spec['pdk'],visible_specs=ctx.lim,
        conditions=ctx.spec['conditions'],cohort='expanded-values-2026-12-05',
        reference_sha256=dict(dut=sha(ctx.dut.encode()),params=sha(ctx.params.encode())),
        instances=out))
    print(f'[{cid}] retained {len(ret)}/{len(out)} in {time.time()-t0:.0f}s')
    return 0
if __name__=='__main__': sys.exit(main())
