#!/usr/bin/env python3
"""Blatant chains of a chosen length, with the category mix controlled.

The frozen dataset has 68 single faults and 16 two-fault chains, but nothing longer, so "number of
faults" and "subtlety" are confounded at three: every three-fault instance in the collection would
also be a subtle one. This builds the blatant three-fault cell so the two factors can be separated.

Parts are drawn from the instances already RETAINED for this circuit, so every part is a fault that
was independently verified to simulate, to fail a visible spec and to reverse byte-for-byte. A
chain is kept when it still simulates, still fails at least one visible spec, and reverses exactly.

Composition is controlled rather than observed: same_type chains draw all parts from one fault
category, mixed_type chains require at least two. Two edits to the same element are one fault site,
so an element is never used twice in a chain.

usage: combine.py <circuit_id> [--parts 3] [--target 6] [--workers 4] [--out combined3-instances.json]
"""
import sys,json,shutil,random,threading,itertools
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
ROOT=next(d for d in HERE.parents if (d/'dataset-build').is_dir())
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent))
import fault_ops as F
from patches import apply, apply_any, make_chain, sha, PatchError
from generate import Ctx, nominal
from subtle import element, base_of, build_chain, Bench

def main():
    a=sys.argv[1:]
    def opt(f,d,cast=int): return cast(a[a.index(f)+1]) if f in a else d
    cid=a[0]; nparts=opt('--parts',3); target=opt('--target',6); workers=opt('--workers',4)
    outname=a[a.index('--out')+1] if '--out' in a else f'combined{opt("--parts",3)}-instances.json'

    ctx=Ctx(cid); out=ctx.out/f'combined{nparts}'; out.mkdir(parents=True,exist_ok=True)
    src=json.loads((ctx.out/'instances.json').read_text())
    singles=[i for i in src['instances']
             if i['status']=='retained' and i['patch'].get('kind')!='chain']
    print(f'[{cid}] {len(singles)} retained single faults to draw from')
    by_file={}
    for i in singles: by_file.setdefault(i['target_file'],[]).append(i)

    bench=Bench(ctx,out); rng=random.Random(7314); found=[]; seen=set(); tried=0
    # Each composition gets its own budget. Filling one before starting the other is how the first
    # attempt produced six same_type chains and no mixed ones, which is the confound this is for.
    budget=(target+1)//2
    for want in ('same_type','mixed_type'):
        got=0
        for fname,pool in sorted(by_file.items()):
            if got>=budget: break
            groups=({c:[i for i in pool if i['category']==c] for c in {i['category'] for i in pool}}
                    if want=='same_type' else {'any':pool})
            gl=list(groups.values()); rng.shuffle(gl)
            for g in gl:
                if len(g)<nparts: continue
                combos=list(itertools.combinations(range(len(g)),nparts)); rng.shuffle(combos)
                for idx in combos[:40]:
                    if got>=budget: break
                    parts=[g[k] for k in idx]
                    els={element(p['patch']) for p in parts}
                    if len(els)<nparts: continue              # two edits to one element is one site
                    cats={p['category'] for p in parts}
                    if want=='mixed_type' and len(cats)<2: continue
                    if want=='same_type' and len(cats)>1: continue
                    key=frozenset(p['name'] for p in parts)
                    if key in seen: continue
                    seen.add(key); tried+=1
                    base=base_of(ctx,fname)
                    try: ch,blob=build_chain(base,[p['patch'] for p in parts])
                    except (PatchError,ValueError,KeyError): continue
                    fails,_=bench.run(fname,blob,f'try-{tried:03d}')
                    if fails is None:
                        print(f'  {want:10s} {"+".join(p["name"][:12] for p in parts)} -> does not simulate'); continue
                    if not fails:
                        print(f'  {want:10s} {"+".join(p["name"][:12] for p in parts)} -> passes everything'); continue
                    rev=apply_any(blob,ch,reverse=True)
                    ok=(sha(rev)==sha(base))
                    rfails,_=bench.run(fname,rev,f'rev-{tried:03d}')
                    if not (ok and rfails==[]):
                        print(f'  {want:10s} rejected: not reversible (sha={ok})'); continue
                    found.append(dict(parts=parts,chain=ch,file=fname,blob=blob,failing=fails,
                                      composition=want,cats=sorted(cats))); got+=1
                    print(f'  RETAIN {want:10s} fails={fails}  {" + ".join(p["name"] for p in parts)}')

    final=[]
    for n,rec in enumerate(found,1):
        case=out/f'instance-{n:03d}'
        if case.exists(): shutil.rmtree(case)
        case.mkdir(parents=True)
        (case/'dut.spice').write_text(rec['blob'].decode() if rec['file']=='dut.spice' else ctx.dut)
        (case/'params.cir').write_text(rec['blob'].decode() if rec['file']=='params.cir' else ctx.params)
        final.append(dict(status='retained',name=f'cb{nparts}x{n}-{rec["composition"]}',
            category='combined',subtlety='blatant',generation_method=f'combined_{nparts}',
            n_faults=nparts,composition=rec['composition'],target_file=rec['file'],
            target=rec['chain']['target'],failing_specs=rec['failing'],
            parts=[dict(name=p['name'],category=p['category'],target=p['target']) for p in rec['parts']],
            patch=rec['chain'],reversal=dict(sha256_identical=True,reversed_passes=True),
            case=str(case.relative_to(ROOT))))
    (ctx.out/outname).write_text(json.dumps(dict(
        circuit_id=cid,family=ctx.spec['family'],split=ctx.spec['split'],
        subtlety='blatant',n_faults=nparts,simulations=bench.n,candidates_tried=tried,
        reference_sha256=dict(dut=sha(ctx.dut.encode()),params=sha(ctx.params.encode())),
        instances=final),indent=1))
    print(f'  yield: {len(final)}/{tried} from {bench.n} simulations  '
          +', '.join(f'{k} {v}' for k,v in sorted(Counter(r["composition"] for r in final).items())))
    return 0
if __name__=='__main__': sys.exit(main())
