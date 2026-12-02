#!/usr/bin/env python3
"""Subtle faults: damage small enough that reading the netlist does not give it away.

Why this exists
---------------
Every fault already in the dataset is blatant by construction - the fuzzer only ever sampled
{0.1, 0.25, 4, 10}x, and a 4-10x outlier stands out on the page. A direct sweep over {1.1 ... 10}x
showed why nothing gentler survived: a single small change does not fail a visible spec, because
a good analog circuit has design margin, and the acceptance rule then rejects the candidate.

This generator looks for subtlety two ways, and the interesting result is that both exist:

  single   one change of subtle magnitude that already fails a spec alone. Possible only where the
           circuit has no margin to spend - a filter's resistor ratios ARE its transfer function.
  chain    several changes, each of which alone simulates and passes every visible spec, that fail
           only together. This is the regime where the fault cannot be localised by reading at all,
           because no single line looks wrong.

Chains are grown against one visible spec at a time. Parts that eat margin on different specs do
not compound, so a blind combinatorial sweep mostly wastes simulations; ranking candidates by the
margin they take off one chosen spec finds compounding sets in about one simulation per part.

Retention contract (generate.py's, plus what subtlety adds):
  1. the reference passes every visible spec at all nine conditions, else we refuse to generate,
  2. every edit is of subtle magnitude - no deletions, no rewiring, no 4-10x scalings,
  3. for a chain, each part alone simulates and fails nothing,
  4. the instance simulates and measurably fails >=1 visible spec,
  5. reversing it restores the reference byte-for-byte and it passes again,
  6. it is distinct from those already retained.

usage: subtle.py <circuit_id> [--factor 1.5] [--max-parts 3] [--target 8] [--pool 16]
                              [--probes 10] [--workers 4] [--out subtle-instances.json]
"""
import sys,json,re,shutil,random,threading
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
ROOT=next(d for d in HERE.parents if (d/'dataset-build').is_dir())
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent))
import fault_ops as F
from patches import apply, apply_any, make_chain, sha, PatchError
from generate import Ctx, nominal, param_style

BIG=1e30
EPS=1e-4          # a margin move smaller than this is noise, not progress

# ---------------------------------------------------------------- margins
def margins(metrics,lim):
    """Room left before each visible spec fails, normalised so specs are comparable.
    Negative means that spec is already failing."""
    out={}
    for k,s in lim.items():
        v=metrics.get(k)
        if v is None: out[k]=-BIG; continue
        op=s['op']
        if op=='>':   out[k]=(v-s['limit'])/max(abs(s['limit']),1e-30)
        elif op=='<': out[k]=(s['limit']-v)/max(abs(s['limit']),1e-30)
        else:         out[k]=min(v-s['lo'],s['hi']-v)/max(abs(s['hi']-s['lo']),1e-30)
    return out

def twin_index(ctx):
    """Which reference values are shared by more than one element.

    Magnitude is not the only thing that gives a fault away. A Tow-Thomas biquad's C1 and C2 are a
    matched pair; set C1 to 0.667x and the pair no longer matches, and a reader who knows the
    topology sees it however gentle the change was. The same holds, more weakly, for two sizing
    parameters that happen to share a value. So every edit carries the count of elements that held
    its original value, and the search prefers edits whose value was unique."""
    idx={}
    for l in F.passive_lines(ctx.dut):
        t=l.split()
        try: idx.setdefault(('passive',t[0][0].upper(),float(t[3])),set()).add(t[0].lower())
        except (ValueError,IndexError): pass
    lit,_=F.param_map(ctx.params)
    for k,v in lit.items(): idx.setdefault(('param',re.sub(r'\d+$','',k),v),set()).add(k)
    return idx

def twins(idx,patch):
    """How many OTHER elements carried this edit's original value. 0 means no symmetry tell."""
    old=patch['old_line'].strip()
    m=re.match(r'\.param\s+(\w+)\s*=\s*([\d.eE+-]+)$',old)
    if m:
        k,v=m.group(1),float(m.group(2))
        return len(idx.get(('param',re.sub(r'\d+$','',k),v),set())-{k})
    t=old.split()
    try: v=float(t[3])
    except (ValueError,IndexError): return 0
    return len(idx.get(('passive',t[0][0].upper(),v),set())-{t[0].lower()})

def element(patch):
    """The element a patch touches. Two edits to one element are one fault site, not two."""
    return patch['target'].split()[0].split(':')[0].split('.')[0]

# ---------------------------------------------------------------- candidate pool
def pool_for(ctx,factor,cap,probes,idx=None,twin_free=True):
    """Candidate single edits.

    Gentle scalings are the subtle operators. Deletions, type swaps and rewiring are included only
    as PROBES, capped and screened like everything else: they are not subtle - a commented-out card
    or a changed terminal list is visible as a changed line shape - but whether any of them is
    electrically harmless decides whether a mixed-category subtle chain can exist at all, and that
    is worth the handful of simulations it takes to find out."""
    style=param_style(ctx.params); out=[]; rng=random.Random(4201)
    if style=='perline':
        lit,_=F.param_map(ctx.params)
        names=sorted([k for k in lit if re.match(r'(?i)param_[wlm]',k)] or lit)
        for n in names:
            for f in (factor,1/factor):
                try: out.append((f'{n} x{f:.3g}','parameter','params.cir',
                                 F.op_parameter(ctx.params,n,f,seed=4200+len(out))))
                except PatchError: pass
    elif style=='inline':
        for n in F.inline_params(ctx.params):
            for f in (factor,1/factor):
                try: out.append((f'{n} x{f:.3g}','parameter','params.cir',
                                 F.op_param_inline(ctx.params,n,f,seed=4200+len(out))))
                except PatchError: pass
    else:
        from patches import scale_device_parameter
        for inst in [l.split()[0] for l in F.device_lines(ctx.dut)]:
            for par in ('w','l','m'):
                for f in (factor,1/factor):
                    try: out.append((f'{inst}.{par} x{f:.3g}','parameter','dut.spice',
                                     scale_device_parameter(ctx.dut.encode(),inst,par,f,seed=4200+len(out))))
                    except PatchError: pass
    pas=[l.split()[0] for l in F.passive_lines(ctx.dut)]
    for p in pas:
        for f in (factor,1/factor):
            try: out.append((f'{p} x{f:.3g}','parameter','dut.spice',
                             F.op_scale_passive(ctx.dut,p,f,seed=4200+len(out))))
            except PatchError: pass
    if twin_free and idx is not None:
        kept=[e for e in out if twins(idx,e[3])==0]
        # every circuit here has 10-25 distinct elements whose reference value is unique, so this
        # is a real restriction rather than one that empties the pool
        if len(kept)>=4: out=kept
    by={}
    for e in out: by.setdefault(e[2],[]).append(e)
    for k in by:
        rng.shuffle(by[k]); by[k]=by[k][:cap]

    pr=[]; devs=[l.split()[0] for l in F.device_lines(ctx.dut)]
    for p in pas:
        try: pr.append((f'{p} removed','structural','dut.spice',F.op_remove_passive(ctx.dut,p,seed=4300+len(pr))))
        except PatchError: pass
    for d in devs:
        try: pr.append((f'{d} type swapped','structural','dut.spice',F.op_swap_type(ctx.dut,d,seed=4300+len(pr))))
        except PatchError: pass
    for d in devs:
        try: pr.append((f'{d} bulk rewired','connectivity','dut.spice',
                        F.op_pin_swap(ctx.dut,d,2,3,seed=4300+len(pr))))
        except PatchError: pass
    rng.shuffle(pr)
    by.setdefault('dut.spice',[]).extend(pr[:probes])
    return by

# ---------------------------------------------------------------- evaluation
class Bench:
    def __init__(self,ctx,out):
        self.ctx=ctx; self.out=out; self.n=0; self.lock=threading.Lock()
    def run(self,fname,blob,tag):
        """Evaluate one netlist -> (failing_specs or None if it will not simulate, margins)."""
        with self.lock: self.n+=1
        d=self.out/tag
        if d.exists(): shutil.rmtree(d)
        d.mkdir(parents=True)
        (d/'dut.spice').write_text(blob.decode() if fname=='dut.spice' else self.ctx.dut)
        (d/'params.cir').write_text(blob.decode() if fname=='params.cir' else self.ctx.params)
        r=self.ctx.evaluate(d/'dut.spice',d/'params.cir',d/'eval')
        if not r['simulation_ok']: return None,{}
        m=(nominal(r).get('metrics') or {})
        return self.ctx.check(m),margins(m,self.ctx.lim)

def build_chain(base,parts):
    """Rebuild each part against the netlist the earlier parts already changed, so the chain is a
    real ordered sequence and stays reversible link by link."""
    cur=base; links=[]
    for p in parts:
        lk=F.remake(cur.decode(),p); cur=apply(cur,lk); links.append(lk)
    return make_chain(links,target=' + '.join(p['target'] for p in parts)),cur

def base_of(ctx,fname): return (ctx.dut if fname=='dut.spice' else ctx.params).encode()

# ---------------------------------------------------------------- stage 1: screen
def screen(ctx,bench,by_file,workers,idx):
    """Every candidate alone. Sorts them into: already fails a spec (a subtle SINGLE fault, if the
    edit was a gentle scaling), electrically harmless (usable as a chain part), or unusable."""
    def one(i,e):
        name,cat,fname,pt=e
        try: blob=apply(base_of(ctx,fname),pt)
        except PatchError as ex: return dict(name=name,cat=cat,file=fname,verdict='patch failed',detail=str(ex))
        fails,mg=bench.run(fname,blob,f'screen-{i:03d}')
        tw=twins(idx,pt)
        if fails is None: return dict(name=name,cat=cat,file=fname,twins=tw,verdict='does not simulate')
        if fails: return dict(name=name,cat=cat,file=fname,twins=tw,verdict='fails alone',
                              failing=fails,margins=mg,cand=e,blob=blob)
        return dict(name=name,cat=cat,file=fname,twins=tw,verdict='harmless alone',margins=mg,cand=e)
    items=list(enumerate([e for v in by_file.values() for e in v],1))
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(lambda a:one(*a),items))

# ---------------------------------------------------------------- stage 2: compound
def grow(ctx,bench,harmless,ref_m,max_parts,target,log,seen,mode='gentle'):
    """Grow a chain against ONE visible spec at a time.

    Parts that eat margin on different specs do not compound, so the search picks a spec, orders
    the harmless parts by how much margin each takes off THAT spec, and adds them in order. A part
    that does not move the spec is dropped rather than spent, so the part budget goes to parts that
    are actually pulling in the same direction.

    Two modes, because visibility is the whole point:
      gentle - every part is a small scaling. Nothing in the faulty netlist looks wrong, so the
               fault cannot be localised by reading at all.
      mixed  - exactly one part is structural or connectivity, which IS visible as a changed line,
               plus gentle parts that are not. Repairing the line you can see is then not enough.
               These are labelled mixed_visibility, never subtle: one line does give itself away."""
    gentle=lambda h:h['cat']=='parameter'
    out=[]; att=0
    for spec in sorted(ctx.lim,key=lambda k:ref_m.get(k,BIG)):
        if len(out)>=target: break
        movers=[h for h in harmless if h['margins'].get(spec,BIG)<ref_m.get(spec,BIG)-EPS]
        movers.sort(key=lambda h:(h['twins']>0,h['margins'][spec]))
        body=[h for h in movers if gentle(h)]
        heads=(body[:3] if mode=='gentle' else [h for h in movers if not gentle(h)][:3])
        if not heads or len(body)<(1 if mode=='mixed' else 2):
            log.append(f'  [{spec}/{mode}] not enough parts move this spec'); continue
        for head in heads:
            if len(out)>=target: break
            fname=head['file']; base=base_of(ctx,fname)
            chain=[head]; used={element(head['cand'][3])}; cur=head['margins'][spec]
            for cand in body:
                if len(chain)>=max_parts: break
                if cand is head or cand['file']!=fname: continue
                el=element(cand['cand'][3])
                if el in used: continue
                trial=chain+[cand]; key=frozenset(c['name'] for c in trial)
                if key in seen: continue
                try: ch,blob=build_chain(base,[c['cand'][3] for c in trial])
                except (PatchError,ValueError,KeyError): continue
                att+=1; seen.add(key)
                fails,mg=bench.run(fname,blob,f'grow-{mode}-{att:03d}')
                if fails is None:
                    log.append(f'  [{spec}/{mode}] {len(trial)} parts -> does not simulate'); continue
                if fails:
                    out.append(dict(parts=trial,chain=ch,file=fname,blob=blob,failing=fails,
                                    margins=mg,spec=spec,mode=mode))
                    log.append(f'  [{spec}/{mode}] {len(trial)} parts -> FAILS {fails}')
                    break
                if mg[spec]<cur-EPS:
                    chain=trial; used.add(el); cur=mg[spec]
                    log.append(f'  [{spec}/{mode}] {len(trial)} parts -> still passes, margin {cur:+.4f}')
                else:
                    log.append(f'  [{spec}/{mode}] {cand["name"][:28]} does not compound, dropped')
            else:
                if len(chain)>1: log.append(f'  [{spec}/{mode}] gave up at {len(chain)} parts')
    return out

# ---------------------------------------------------------------- retention
def confirm(ctx,bench,fname,blob,patch,tag):
    """The reversibility half of the contract, run only on things that already fail a spec."""
    base=base_of(ctx,fname)
    rev=apply_any(blob,patch,reverse=True)
    sha_ok=(sha(rev)==sha(base))
    fails,_=bench.run(fname,rev,tag)
    return sha_ok,(fails==[])

def record(ctx,out,idx,kind,fname,blob,patch,failing,mg,parts,spec=None):
    case=out/f'instance-{idx:03d}'
    if case.exists(): shutil.rmtree(case)
    case.mkdir(parents=True)
    (case/'dut.spice').write_text(blob.decode() if fname=='dut.spice' else ctx.dut)
    (case/'params.cir').write_text(blob.decode() if fname=='params.cir' else ctx.params)
    cats={p['cat'] for p in parts}
    visible=[p for p in parts if p['cat']!='parameter']
    tell=max((p.get('twins',0) for p in parts),default=0)
    comp='single' if len(parts)==1 else ('mixed_type' if len(cats)>1 else 'same_type')
    return dict(status='retained',name=f'sb{idx}-subtle-{len(parts)}',
        category='combined' if len(parts)>1 else parts[0]['cat'],
        subtlety='mixed_visibility' if visible else 'subtle',
        visible_parts=[p['name'] for p in visible],
        generation_method=f'subtle_{kind}',
        n_faults=len(parts),composition=comp,targeted_spec=spec,
        symmetry_tell=tell,
        subtlety_grade=('invisible' if tell==0 else 'broken_match'),
        target_file=fname,target=patch['target'],failing_specs=failing,
        margins_nominal=mg,
        parts=[dict(name=p['name'],category=p['cat'],target=p['cand'][3]['target'],
                    fails_alone=(p['verdict']=='fails alone')) for p in parts],
        patch=patch,case=str(case.relative_to(ROOT)))

# ---------------------------------------------------------------- main
def main():
    a=sys.argv[1:]
    def opt(f,d,cast=float): return cast(a[a.index(f)+1]) if f in a else d
    cid=a[0]
    factor=opt('--factor',1.5); max_parts=opt('--max-parts',3,int)
    target=opt('--target',8,int); cap=opt('--pool',16,int)
    probes=opt('--probes',10,int); workers=opt('--workers',4,int)
    n_single=opt('--singles',6,int)
    outname=a[a.index('--out')+1] if '--out' in a else 'subtle-instances.json'

    ctx=Ctx(cid); out=ctx.out/'subtle'; out.mkdir(parents=True,exist_ok=True)
    g=ctx.out/'subtle-reference-check'
    if g.exists(): shutil.rmtree(g)
    r0=ctx.evaluate(ctx.ref/'dut.spice',ctx.ref/'params.cir',g,quick=False)
    per={c:ctx.check(v.get('metrics',{})) for c,v in r0['conditions'].items()}
    if not (r0['simulation_ok'] and not any(per.values())):
        print(f'[{cid}] ABORT: reference does not pass every point.',{k:v for k,v in per.items() if v}); return 1
    ref_m=margins(nominal(r0).get('metrics') or {},ctx.lim)
    print(f'[{cid}] reference passes all nine conditions.  factor={factor:g}  max_parts={max_parts}')
    print('  reference margins: '+', '.join(f'{k}={v:+.3f}' for k,v in sorted(ref_m.items())))

    bench=Bench(ctx,out); idx=twin_index(ctx)
    by_file=pool_for(ctx,factor,cap,probes,idx,twin_free='--allow-broken-match' not in a)
    print('  pool: '+', '.join(f'{k} {len(v)}' for k,v in by_file.items())
          +('' if '--allow-broken-match' in a else '   (edits whose reference value was unique, '
            'so none breaks a matched pair)'))
    rows=screen(ctx,bench,by_file,workers,idx)
    print('  screen: '+', '.join(f'{k} {v}' for k,v in sorted(Counter(r['verdict'] for r in rows).items())))

    gentle=lambda r:r['cat']=='parameter'
    # one per element: R3 scaled up and R3 scaled down are the same fault site, so taking both
    # would weight the factorial towards whichever circuit happens to have the most passives
    singles=[]; seen_el=set()
    for r in sorted([r for r in rows if r['verdict']=='fails alone' and gentle(r)],
                    key=lambda r:(r['twins']>0,len(r['failing']))):
        el=element(r['cand'][3])
        if el in seen_el: continue
        seen_el.add(el); singles.append(r)
        if len(singles)>=n_single: break
    harmless=[r for r in rows if r['verdict']=='harmless alone']
    for r in sorted(harmless,key=lambda r:min(r['margins'].values()))[:10]:
        print(f'    harmless alone  {r["name"][:40]:41s} worst margin {min(r["margins"].values()):+.3f}')
    for r in singles:
        print(f'    SUBTLE SINGLE   {r["name"][:40]:41s} fails {r["failing"]}')
    for r in rows:
        if r['verdict']=='fails alone' and not gentle(r):
            print(f'    probe breaks it {r["name"][:40]:41s} fails {r["failing"]}')

    final=[]; idx=0
    for r in singles:
        if len(final)>=target: break
        idx+=1
        ok,rev=confirm(ctx,bench,r['file'],r['blob'],r['cand'][3],f'reverse-s{idx:03d}')
        if not (ok and rev):
            print(f'  REJECT single {r["name"]}: not reversible (sha={ok}, reversed_passes={rev})'); continue
        rec=record(ctx,out,idx,'single',r['file'],r['blob'],r['cand'][3],r['failing'],r['margins'],[r])
        rec['reversal']=dict(sha256_identical=ok,reversed_passes=rev); final.append(rec)
        print(f'  RETAINED {rec["name"]:16s} 1 part   single      fails={r["failing"]}  ({r["name"]})')

    log=[]; seen=set(); chains=[]
    if len(harmless)>=2:
        room=max(target-len(final),0)
        chains+=grow(ctx,bench,harmless,ref_m,max_parts,room,log,seen,'gentle')
        room=max(target-len(final)-len(chains),0)
        if room: chains+=grow(ctx,bench,harmless,ref_m,max_parts,room,log,seen,'mixed')
    for l in log: print(l)
    for c in chains:
        idx+=1
        ok,rev=confirm(ctx,bench,c['file'],c['blob'],c['chain'],f'reverse-c{idx:03d}')
        if not (ok and rev):
            print(f'  REJECT chain {idx}: not reversible (sha={ok}, reversed_passes={rev})'); continue
        rec=record(ctx,out,idx,'chain',c['file'],c['blob'],c['chain'],c['failing'],c['margins'],
                   c['parts'],spec=c['spec'])
        rec['reversal']=dict(sha256_identical=ok,reversed_passes=rev); final.append(rec)
        print(f'  RETAINED {rec["name"]:16s} {rec["n_faults"]} parts  {rec["composition"]:10s} '
              f'{rec["subtlety"]:16s} fails={c["failing"]}')
        for p in c['parts']: print(f'      {p["name"]}')

    (ctx.out/outname).write_text(json.dumps(dict(
        circuit_id=cid,family=ctx.spec['family'],split=ctx.spec['split'],
        subtlety='subtle',factor=factor,max_parts=max_parts,simulations=bench.n,
        rule='gentle edits only; a chain part must pass every visible spec alone',
        twin_free=('--allow-broken-match' not in a),
        reference_margins=ref_m,
        reference_sha256=dict(dut=sha(ctx.dut.encode()),params=sha(ctx.params.encode())),
        screen=[{k:v for k,v in r.items() if k not in ('cand','blob')} for r in rows],
        instances=final),indent=1))
    cells=Counter((r['subtlety_grade'],r['n_faults'],r['composition']) for r in final)
    print(f'  yield: {len(final)} instances from {bench.n} simulations')
    for (sub,n,comp),k in sorted(cells.items()): print(f'    {sub:17s} {n} fault(s)  {comp:10s} {k}')
    return 0
if __name__=='__main__': sys.exit(main())
