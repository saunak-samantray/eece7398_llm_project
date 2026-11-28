#!/usr/bin/env python3
"""Freeze the dataset: assign difficulty labels, emit a manifest with checksums, and write the
coverage analysis required by Part 1 deliverable 3.

Difficulty uses only data already recorded per instance (how many visible specs fail, and whether
the failure is catastrophic), so no further simulation is needed:
  easy   - all specs fail, or the circuit is grossly dead (gain below 0 dB)
  medium - more than one spec fails
  hard   - exactly one spec fails, i.e. the other metrics still look healthy

Difficulty measures how LOUD the failure is, not how many faults were injected. The number of
injected faults is recorded separately as n_faults, because the two are independent: a combined
fault can be deafeningly obvious and still require two edits to repair.
"""
import json,os,hashlib,collections
from pathlib import Path
HERE=Path(__file__).resolve().parent
def sha_file(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def difficulty(i):
    f=i.get('failing_specs') or []; m=i.get('metrics_nominal') or {}
    g=m.get('gain_dB')
    if g is not None and g<0: return 'easy'
    n_spec=len(f)
    if n_spec<=1: return 'hard'
    return 'easy' if n_spec>=4 else 'medium'
man={'generated':'2026-11-28','circuits':{},'totals':{}}
cat=collections.Counter(); meth=collections.Counter(); spl=collections.Counter()
diff=collections.Counter(); fam=collections.defaultdict(set); tot=0; rej=collections.Counter()
cand=collections.Counter()   # candidates generated, by method
nf=collections.Counter()     # retained, by number of faults in the instance
rej_m=collections.Counter()  # rejections, by (method, reason)
for d in sorted(os.listdir(HERE/'instances')):
    f=HERE/'instances'/d/'instances.json'
    if not f.exists(): continue
    j=json.loads(f.read_text()); ref=HERE/'references'/d
    changed=False
    for i in j['instances']:
        cand[i['generation_method']]+=1
        if i['status']=='retained':
            i['difficulty']=difficulty(i); diff[i['difficulty']]+=1
            i['n_faults']=i['patch'].get('n_faults',1)
            nf[i['n_faults']]+=1
            cat[i['category']]+=1; meth[i['generation_method']]+=1; changed=True
        else:
            r=i.get('reason','')
            key=('still passes every spec' if 'still passes' in r else
                 'does not simulate' if 'does not simulate' in r else
                 'duplicate' if 'duplicate' in r else 'other')
            rej[key]+=1; rej_m[(i['generation_method'],key)]+=1
    if changed: f.write_text(json.dumps(j,indent=2))
    k=[i for i in j['instances'] if i['status']=='retained']
    tot+=len(k); spl[j['split']]+=len(k); fam[j['split']].add(j['family'])
    man['circuits'][d]=dict(split=j['split'],family=j['family'],
        retained=len(k),candidates=len(j['instances']),
        difficulty=dict(collections.Counter(i['difficulty'] for i in k)),
        reference_sha256={n:sha_file(ref/n) for n in ('dut.spice','params.cir','testbench.cir','evaluator.py','spec.json')
                          if (ref/n).exists()})
man['totals']=dict(circuits=len(man['circuits']),instances=tot,
    by_split=dict(spl),by_category=dict(cat),by_method=dict(meth),by_difficulty=dict(diff),
    by_fault_count={str(k):v for k,v in sorted(nf.items())},
    rejections=dict(rej),
    acceptance_by_method={m:dict(candidates=cand[m],retained=meth[m],
                                 acceptance_rate=round(meth[m]/cand[m],3)) for m in sorted(cand)},
    rejections_by_method={f'{m}/{r}':v for (m,r),v in sorted(rej_m.items())},
    families_development=sorted(fam['development']),families_held_out=sorted(fam['held_out']))
(HERE/'DATASET-MANIFEST.json').write_text(json.dumps(man,indent=1))
t=man['totals']
print('circuits          :',t['circuits'])
print('instances         :',t['instances'])
print('by split          :',t['by_split'])
print('by category       :',t['by_category'])
print('by method         :',t['by_method'])
print('by difficulty     :',t['by_difficulty'])
print('by fault count    :',t['by_fault_count'])
print('rejection reasons :',t['rejections'])
for m,v in t['acceptance_by_method'].items():
    print(f"acceptance {m:11s}: {v['retained']}/{v['candidates']} = {100*v['acceptance_rate']:.0f}%")
print('held-out families :',t['families_held_out'])
