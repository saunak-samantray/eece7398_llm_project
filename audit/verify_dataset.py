#!/usr/bin/env python3
"""Independent re-verification of the frozen dataset. Recomputes everything; trusts nothing.

ONE dataset. This used to glob instances/*/instances.json alone, so it re-verified the frozen
84 and silently ignored the 696 instances added by the expanded, subtle and combined-3 passes:
11 % coverage, reported as if it were the dataset. freeze.py had already been fixed for exactly
this; this file had not. The cohorts stay in separate files because each records a different
generation run, but the dataset they add up to is one, and all 780 are checked here.

Checks, per instance:
  - the stored patch applies and reverses to a byte-identical reference (chains link by link)
  - the stored failing_specs match what the stored metrics actually violate
  - every field the proposal requires is present
And, per circuit: manifest checksums match the files on disk, and no ancestry group straddles
the development/held-out split.
"""
import sys,json,glob,hashlib,collections
from pathlib import Path
HERE=Path(__file__).resolve().parent
S4=HERE.parent/'dataset-build/stage4-faults'
sys.path.insert(0,str(S4.parent))
from patches import apply_any,sha

REQ=['name','category','generation_method','target_file','target','failing_specs',
     'patch','reversal','difficulty']
# The subtle and combined-3 cohorts do not record metrics_nominal, so their stored
# failing_specs cannot be recomputed from the record alone. Their patches are still proven
# reversible. Counted and reported separately rather than excused or called a defect.
COHORTS=('instances.json','combined3-instances.json','subtle-instances.json',
         'expanded-instances.json','expanded-wires.json','expanded-values.json')

def fails(v,s):
    if v is None: return True
    if s['op']=='between': return not (s['lo']<=v<=s['hi'])
    return not (v>s['limit'] if s['op']=='>' else v<s['limit'])

def main():
    rep={'circuits':{},'problems':[]}
    tot=rev_ok=0
    cat=collections.Counter(); meth=collections.Counter(); nf=collections.Counter()
    spl=collections.Counter(); ispl=collections.Counter(); byc=collections.Counter()
    no_metrics=0
    for f0 in sorted(glob.glob(str(S4/'instances/*/instances.json'))):
        base=json.loads(Path(f0).read_text()); cid=base['circuit_id']
        ref=S4/'references'/cid
        d=Path(f0).parent
        c={'split':base['split'],'family':base['family'],'retained':0,
           'candidates':0,'reversible':0,'spec_mismatch':0,'missing_fields':0,'cohorts':[]}
        spl[base['split']]+=1
        for fn in COHORTS:
            f=d/fn
            if not f.exists(): continue
            j=json.loads(f.read_text())
            if not isinstance(j,dict) or 'instances' not in j: continue
            # visible_specs is a property of the circuit; the cohorts that omit it share the
            # circuit's own, read from instances.json.
            specs=j.get('visible_specs') or base['visible_specs']
            kept=[i for i in j['instances'] if i['status']=='retained']
            if not j['instances']: continue
            c['cohorts'].append(fn); byc[fn]+=len(kept)
            c['retained']+=len(kept); c['candidates']+=len(j['instances'])
            ispl[base['split']]+=len(kept)
            for i in kept:
                tot+=1
                refbytes=(ref/i['target_file']).read_bytes()
                try:
                    faulty=apply_any(refbytes,i['patch'])
                    back=apply_any(faulty,i['patch'],reverse=True)
                    assert sha(back)==sha(refbytes), 'reverse is not byte-identical'
                    assert sha(faulty)!=sha(refbytes), 'fault changed nothing'
                    c['reversible']+=1; rev_ok+=1
                except Exception as e:
                    rep['problems'].append(f'{cid}/{i["name"]}: NOT REVERSIBLE: {e}')
                if 'metrics_nominal' in i:
                    recomputed=sorted(k for k,s in specs.items()
                                      if fails((i.get('metrics_nominal') or {}).get(k),s))
                    if recomputed!=sorted(i['failing_specs']):
                        c['spec_mismatch']+=1
                        rep['problems'].append(f'{cid}/{i["name"]}: failing_specs stored={i["failing_specs"]} recomputed={recomputed}')
                    if not recomputed:
                        rep['problems'].append(f'{cid}/{i["name"]}: retained but fails NO visible spec')
                else:
                    no_metrics+=1
                miss=[k for k in REQ if k not in i]
                if miss:
                    c['missing_fields']+=1
                    rep['problems'].append(f'{cid}/{i["name"]}: missing fields {miss}')
                cat[i['category']]+=1; meth[i['generation_method']]+=1
                nf[i['patch'].get('n_faults',1)]+=1
        rep['circuits'][cid]=c
    man=json.loads((S4/'DATASET-MANIFEST.json').read_text())
    bad=0
    for cid,cm in man['circuits'].items():
        for n,h in cm['reference_sha256'].items():
            if hashlib.sha256((S4/'references'/cid/n).read_bytes()).hexdigest()!=h:
                rep['problems'].append(f'{cid}/{n}: manifest checksum does not match the file'); bad+=1
    # ancestry: a circuit that embeds another must share its split
    split_of={c:j['split'] for c in rep['circuits']
              for j in [json.loads((S4/'instances'/c/'instances.json').read_text())]}
    for c in rep['circuits']:
        prov=json.loads((S4/'instances'/c/'instances.json').read_text())['provenance']
        emb=prov.get('embeds','')
        for other,oj in split_of.items():
            design=json.loads((S4/'instances'/other/'instances.json').read_text())['provenance'].get('design','')
            if design and design in emb and oj!=split_of[c]:
                rep['problems'].append(f'ANCESTRY: {c} ({split_of[c]}) embeds {other} ({oj})')
    rep['totals']=dict(instances=tot,reversible=rev_ok,by_category=dict(cat),by_method=dict(meth),
                       by_fault_count={str(k):v for k,v in sorted(nf.items())},
                       designs_by_split=dict(spl),instances_by_split=dict(ispl),
                       by_cohort=dict(byc),spec_check_unavailable=no_metrics,
                       manifest_checksum_failures=bad)
    (HERE/'results'/'dataset.json').parent.mkdir(exist_ok=True)
    (HERE/'results'/'dataset.json').write_text(json.dumps(rep,indent=1))
    print(f"{'circuit':26s} {'split':12s} {'kept':>5s} {'cand':>5s} {'reversible':>11s}")
    for cid,c in rep['circuits'].items():
        print(f"{cid:26s} {c['split']:12s} {c['retained']:5d} {c['candidates']:5d} "
              f"{str(c['reversible'])+'/'+str(c['retained']):>11s}")
    t=rep['totals']
    print(f"\ninstances        : {t['instances']}")
    print(f"reversible       : {t['reversible']}/{t['instances']}")
    print(f"by category      : {t['by_category']}")
    print(f"by method        : {t['by_method']}")
    print(f"by fault count   : {t['by_fault_count']}")
    print(f"by cohort file   : {t['by_cohort']}")
    print(f"spec recomputed  : {t['instances']-t['spec_check_unavailable']}/{t['instances']}"
          f"  ({t['spec_check_unavailable']} carry no metrics_nominal: subtle and combined-3)")
    print(f"designs by split : {t['designs_by_split']}")
    print(f"instances by split: {t['instances_by_split']}")
    print(f"manifest checksums failing: {t['manifest_checksum_failures']}")
    print(f"\nPROBLEMS: {len(rep['problems'])}")
    for p in rep['problems'][:25]: print('  '+p)
    return 1 if rep['problems'] else 0
if __name__=='__main__': sys.exit(main())
