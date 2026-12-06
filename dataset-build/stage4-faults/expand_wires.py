#!/usr/bin/env python3
"""Third pass: raise the share of faults that put a wire on the wrong node.

The one hard frequency number in the design-error literature - "wrong signal source", 25-30% of
all design errors across three independent projects (Van Campenhout et al., ACM TODAES 1998) -
is the category our corpus is thinnest in: 14 of 258 edits, 5.4%. No new operator is needed.
op_rewire, op_rewire_passive and op_break_match already exist; they were simply never
enumerated. This walks them.

Four shapes, each a real mistake with a different detection story:
  gate     - a device's gate on the wrong signal. The TODAES category itself.
  rail     - a source or bulk tied to the wrong supply. Bulk is DC-invisible when the source
             happens to sit at that rail, so it shows only as a body-effect shift.
  short    - a terminal moved onto a net that already carries another node, merging the two.
  mismatch - a matched pair broken by giving one device its own literal (op_break_match).

usage: expand_wires.py <circuit_id> [--workers N] [--cap N]
"""
import sys,re,json,random,itertools,collections,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent))
import fault_ops as F, expand as E
from patches import PatchError, sha

RAILISH=re.compile(r'(?i)^(0|gnd\w*|vss\w*|vdd\w*|vcc\w*|source[np]mos|.*!)$')

def rails(ctx):
    """Nets that behave as supplies: ground, the supply ports, the bulk rails."""
    return [n for n in F.nets(ctx.dut) if RAILISH.match(n)]

def candidates(ctx,cap=48):
    c=[]; seed=itertools.count(2900); rng=random.Random(20261205)
    mos={l.split()[0]:l.split() for l in F.device_lines(ctx.dut)
         if F._model_of(l) and 'fet' in (F._model_of(l) or '') and len(l.split())>=6}
    allnets=F.nets(ctx.dut); rl=rails(ctx)
    signal=[n for n in allnets if n not in rl]
    def add(tag,meth,fn,*a):
        try: c.append((tag,'connectivity',meth,'dut.spice',fn(*a,seed=next(seed))))
        except (PatchError,ValueError,IndexError,KeyError): pass

    insts=sorted(mos)
    for inst in insts:
        t=mos[inst]; d,g,s,b=t[1],t[2],t[3],t[4]
        # gate on the wrong signal - up to three other signal nets, chosen deterministically
        tg=[n for n in signal if n!=g][:40]
        for n in (rng.sample(tg,min(3,len(tg))) if tg else []):
            add(f'wr-gate-{inst}-{n[:12]}','gate',F.op_rewire,ctx.dut,inst,1,n)
        # source or bulk on the wrong rail
        for term,cur,nm in ((2,s,'src'),(3,b,'bulk')):
            for n in [x for x in rl if x!=cur][:2]:
                add(f'wr-rail-{nm}-{inst}-{n[:10]}','rail',F.op_rewire,ctx.dut,inst,term,n)
        # drain merged onto another device's drain - a short between two nodes
        for n in [x for x in signal if x!=d][:40][:2]:
            add(f'wr-short-{inst}-{n[:12]}','short',F.op_rewire,ctx.dut,inst,0,n)

    # passives carry a filter's transfer function; move one end of each
    for ln in F.passive_lines(ctx.dut):
        nm=ln.split()[0]
        for n in [x for x in signal if x!=ln.split()[1]][:2]:
            add(f'wr-pas-{nm}-{n[:12]}','gate',F.op_rewire_passive,ctx.dut,nm,0,n)

    # broken matched pair, two ways. op_break_match handles the circuits that share sizing through
    # an alias; the LOADBench decks express a matched pair as two parameters holding the SAME
    # LITERAL instead, so there is no alias to break - scaling one of the twins is the same fault.
    try:
        lit,ali=F.param_map(ctx.params)
        for k in sorted(ali)[:14]:
            for fac in (0.6,1.6):
                try: c.append((f'bm-{k[-20:]}-x{fac}','parameter','mismatch','params.cir',
                               F.op_break_match(ctx.params,k,fac,seed=next(seed))))
                except (PatchError,ValueError): pass
        twins=collections.defaultdict(list)
        for k,v in lit.items(): twins[v].append(k)
        shared=[(v,ks) for v,ks in sorted(twins.items()) if len(ks)>1]
        for v,ks in shared[:12]:
            for fac in (0.6,1.6):
                try: c.append((f'bmlit-{sorted(ks)[0][-20:]}-x{fac}','parameter','mismatch','params.cir',
                               F.op_parameter(ctx.params,sorted(ks)[0],fac,seed=next(seed))))
                except (PatchError,ValueError): pass
    except Exception: pass

    # spread the cap across the four shapes
    by=collections.defaultdict(list)
    for x in c: by[x[2]].append(x)
    for k in by: rng.shuffle(by[k])
    out=[]
    while len(out)<cap and any(by.values()):
        for k in sorted(by):
            if by[k] and len(out)<cap: out.append(by[k].pop(0))
    return out

def main():
    a=sys.argv[1:]; cid=a[0]
    W=int(a[a.index('--workers')+1]) if '--workers' in a else 8
    CAP=int(a[a.index('--cap')+1]) if '--cap' in a else 48
    ctx=E.Ctx(cid); (ctx.out/'expand').mkdir(parents=True,exist_ok=True)
    # Retention is difference-free: if the reference itself fails a spec, every candidate
    # fails it and the pass keeps everything. This pass used to skip the check entirely.
    if E.reference_ok(ctx) is False: return 1
    t0=time.time(); E.calibrate(ctx,W); cands=candidates(ctx,CAP)
    print(f'[{cid}] {len(cands)} wire candidates, {W} workers',flush=True)
    with ThreadPoolExecutor(W) as ex:
        recs=list(ex.map(lambda t:E.screen(ctx,t[1],t[0]),enumerate(cands,8001)))
    have=set()
    for f in ('instances.json','expanded-instances.json','expanded-values.json'):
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
    E.write_json(ctx.out/'expanded-wires.json',dict(
        circuit_id=cid,family=ctx.spec['family'],split=ctx.spec['split'],provenance=ctx.spec['source'],
        simulator=ctx.spec['simulator'],pdk=ctx.spec['pdk'],visible_specs=ctx.lim,
        conditions=ctx.spec['conditions'],cohort='expanded-wires-2026-12-05',
        reference_sha256=dict(dut=sha(ctx.dut.encode()),params=sha(ctx.params.encode())),
        instances=out))
    print(f'[{cid}] retained {len(ret)}/{len(out)} in {time.time()-t0:.0f}s')
    return 0
if __name__=='__main__': sys.exit(main())
