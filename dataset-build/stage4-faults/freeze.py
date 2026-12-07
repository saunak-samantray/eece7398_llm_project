#!/usr/bin/env python3
"""Freeze the dataset: assign difficulty labels, emit a manifest with checksums, and write the
coverage analysis required by Part 1 deliverable 3.

Difficulty uses only data already recorded per instance (how many visible specs fail, and whether
the failure is catastrophic), so no further simulation is needed:
  easy   - all specs fail, or the circuit is grossly dead (gain below 0 dB)
  medium - more than one spec fails
  hard   - exactly one spec fails, i.e. the other metrics still look healthy

There is no development / held-out split in the totals. The 10 circuits really were
assigned to one or the other while the benchmark was being built, and `man['circuits'][d]`
still records that because it is the build record. But the released dataset is one dataset of
780 instances, results are reported over all of them, and a split counter in the totals invited
every downstream document to report a division that the release does not have.

Difficulty measures how LOUD the failure is, not how many faults were injected. The number of
injected faults is recorded separately as n_faults, because the two are independent: a combined
fault can be deafeningly obvious and still require two edits to repair.
"""
import sys,json,os,hashlib,collections
from pathlib import Path
HERE=Path(__file__).resolve().parent
def sha_file(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
from difficulty import difficulty   # one definition, shared with release-build
man={'generated':'2026-11-28','circuits':{},'totals':{}}
cat=collections.Counter(); meth=collections.Counter()
diff=collections.Counter(); fam=collections.defaultdict(set); tot=0; rej=collections.Counter()
cand=collections.Counter()   # candidates generated, by method
nf=collections.Counter()     # retained, by number of faults in the instance
rej_m=collections.Counter()  # rejections, by (method, reason)
# ONE dataset. This used to read instances.json alone, so the manifest and everything
# downstream of it described the frozen 84 and silently ignored every instance added by the
# subtle, combined3 and 5-December widening passes. The cohorts stay in separate files on disk
# because each records a different generation run, but the dataset they add up to is one.
COHORTS=('instances.json','combined3-instances.json','subtle-instances.json',
         'expanded-instances.json','expanded-wires.json','expanded-values.json')
DRY='--dry-run' in sys.argv

def _indent(txt):
    for ln in txt.splitlines():
        if ln.startswith(('  ','\t')): return len(ln)-len(ln.lstrip())
    return 2

for d in sorted(os.listdir(HERE/'instances')):
    ref=HERE/'references'/d
    kept=0; cands=0; dcount=collections.Counter(); csplit=None; cfamily=None
    for _fn in COHORTS:
        f=HERE/'instances'/d/_fn
        if not f.exists(): continue
        raw=f.read_text(); j=json.loads(raw)
        if not isinstance(j,dict) or 'instances' not in j: continue
        csplit=csplit or j.get('split'); cfamily=cfamily or j.get('family')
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
        # preserve each file's own indentation; these cohorts were not all written at indent 2
        if changed and not DRY: f.write_text(json.dumps(j,indent=_indent(raw))+'\n')
        k=[i for i in j['instances'] if i['status']=='retained']
        kept+=len(k); cands+=len(j['instances'])
        dcount.update(i['difficulty'] for i in k)
    if cands==0: continue
    tot+=kept; fam[csplit].add(cfamily)
    man['circuits'][d]=dict(split=csplit,family=cfamily,
        retained=kept,candidates=cands,
        difficulty=dict(dcount),
        reference_sha256={n:sha_file(ref/n) for n in ('dut.spice','params.cir','testbench.cir','evaluator.py','spec.json')
                          if (ref/n).exists()})
man['totals']=dict(circuits=len(man['circuits']),instances=tot,
    by_category=dict(cat),by_method=dict(meth),by_difficulty=dict(diff),
    by_fault_count={str(k):v for k,v in sorted(nf.items())},
    rejections=dict(rej),
    acceptance_by_method={m:dict(candidates=cand[m],retained=meth[m],
                                 acceptance_rate=round(meth[m]/cand[m],3)) for m in sorted(cand)},
    rejections_by_method={f'{m}/{r}':v for (m,r),v in sorted(rej_m.items())},
    families=sorted({f for s in fam.values() for f in s}))
if not DRY: (HERE/'DATASET-MANIFEST.json').write_text(json.dumps(man,indent=1)+'\n')
else: print('(dry run: no files written)')
t=man['totals']
print('circuits          :',t['circuits'])
print('instances         :',t['instances'])
print('by category       :',t['by_category'])
print('by method         :',t['by_method'])
print('by difficulty     :',t['by_difficulty'])
print('by fault count    :',t['by_fault_count'])
print('rejection reasons :',t['rejections'])
for m,v in t['acceptance_by_method'].items():
    print(f"acceptance {m:11s}: {v['retained']}/{v['candidates']} = {100*v['acceptance_rate']:.0f}%")
print('families          :',t['families'])
