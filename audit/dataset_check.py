"""Check the dataset's own invariants, independently of the code that built it.

Deliberately re-derives everything from the files on disk: it re-applies every patch to the
reference and re-reverses it, rather than trusting the stored hashes or the builder's say-so.
A builder bug that wrote a wrong number cannot hide from a check that recomputes the number.

Read-only. Safe to run while a build pass is writing other circuits.
"""
import json,sys,glob,collections,hashlib
from pathlib import Path
sys.path.insert(0,'dataset-build'); sys.path.insert(0,'dataset-build/stage4-faults')
from patches import apply_any, sha, PatchError

S4=Path('dataset-build/stage4-faults')
fail=collections.Counter(); detail=collections.defaultdict(list)
def bad(tag,msg):
    fail[tag]+=1
    if len(detail[tag])<4: detail[tag].append(msg)

refs={}; specs={}
def spec_of(cid):
    if cid not in specs:
        try: specs[cid]=json.loads((S4/'references'/cid/'spec.json').read_text()).get('visible_specs') or {}
        except OSError: specs[cid]={}
    return specs[cid]

def ref_of(cid):
    if cid not in refs:
        d=S4/'references'/cid
        refs[cid]=((d/'dut.spice').read_text(),(d/'params.cir').read_text())
    return refs[cid]

seen_fault=collections.defaultdict(list)     # (cid,target_file,faulty_sha) -> [names]
seen_name=collections.defaultdict(list)
splits=collections.defaultdict(set)
n=0
for f in sorted(glob.glob(str(S4/'instances/*/*.json'))):
    try: d=json.loads(Path(f).read_text())
    except Exception as e: bad('UNPARSEABLE',f'{f}: {e}'); continue
    if not isinstance(d,dict) or 'instances' not in d: continue
    cid=f.split('/instances/')[1].split('/')[0]
    fn=Path(f).name
    # combined3-instances.json carries no visible_specs; every other cohort file does. Fall
    # back to the circuit's own spec.json rather than treating an absent key as "no specs",
    # which would silently pass every check that needs them.
    lim=d.get('visible_specs') or spec_of(cid)
    splits[cid].add(d.get('split'))
    try: rdut,rpar=ref_of(cid)
    except OSError as e: bad('NO-REFERENCE',f'{cid}: {e}'); continue
    # the cohort file's own reference hashes must match the reference on disk
    rs=d.get('reference_sha256') or {}
    if rs:
        if rs.get('dut') and rs['dut']!=sha(rdut.encode()):      bad('REF-HASH',f'{cid}/{fn}: dut')
        if rs.get('params') and rs['params']!=sha(rpar.encode()):bad('REF-HASH',f'{cid}/{fn}: params')
    for i in d['instances']:
        if not isinstance(i,dict) or i.get('status')!='retained': continue
        n+=1; nm=i.get('name'); p=i.get('patch') or {}
        seen_name[(cid,nm)].append(fn)
        tf=p.get('target_file') or i.get('target_file')
        if tf not in ('dut.spice','params.cir'): bad('BAD-TARGET-FILE',f'{cid}/{nm}: {tf!r}')
        base=rdut if tf=='dut.spice' else rpar
        # 1. the patch applies, and 2. reversing it is byte-identical to the reference
        try: faulty=apply_any(base.encode(),p)
        except PatchError as e: bad('PATCH-FAILS',f'{cid}/{nm}: {e}'); continue
        try: rev=apply_any(faulty,p,reverse=True)
        except PatchError as e: bad('REVERSE-FAILS',f'{cid}/{nm}: {e}'); continue
        if sha(rev)!=sha(base.encode()): bad('NOT-REVERSIBLE',f'{cid}/{nm}')
        # 3. the stored faulty hash describes the text the patch actually produces
        exp=p.get('faulty_sha256') or (p.get('parts') or [{}])[-1].get('faulty_sha256')
        if exp and exp!=sha(faulty): bad('FAULTY-HASH',f'{cid}/{nm}')
        # 4. the faulty netlist must actually differ from the reference
        if sha(faulty)==sha(base.encode()): bad('NO-OP-FAULT',f'{cid}/{nm}')
        seen_fault[(cid,tf,sha(faulty))].append(f'{fn}:{nm}')
        # 5. a retained instance must break at least one visible spec at nominal
        fs=i.get('failing_specs')
        if fs is not None and not fs: bad('FAILS-NOTHING',f'{cid}/{nm}')
        for s in (fs or []):
            if s not in lim: bad('UNKNOWN-SPEC',f'{cid}/{nm}: {s} not in visible_specs')
        # 6. stored metrics must agree with stored failing_specs under the circuit's own limits
        m=i.get('metrics_nominal')
        if m and lim and fs is not None:
            recomputed=[]
            for k,s in lim.items():
                v=m.get(k)
                if v is None: recomputed.append(k); continue
                op=s['op']
                ok=(s['lo']<=v<=s['hi']) if op=='between' else (v>s['limit'] if op=='>' else v<s['limit'])
                if not ok: recomputed.append(k)
            if sorted(recomputed)!=sorted(fs):
                bad('SPECS-DISAGREE',f'{cid}/{nm}: stored {sorted(fs)} vs metrics imply {sorted(recomputed)}')
        # 7. grid summary must match the grid it summarises
        g=i.get('grid') or {}
        cond=g.get('conditions') if isinstance(g,dict) else None
        if isinstance(cond,dict) and cond:
            nf=sum(1 for v in cond.values() if v.get('failing'))
            if 'conditions_failing' in g and g['conditions_failing']!=nf:
                bad('GRID-SUMMARY',f'{cid}/{nm}: says {g["conditions_failing"]}, grid shows {nf}')
            if 'conditions_total' in g and g['conditions_total']!=len(cond):
                bad('GRID-SUMMARY',f'{cid}/{nm}: total {g["conditions_total"]} vs {len(cond)}')
            if 'fails_everywhere' in g and g['fails_everywhere']!=(nf==len(cond)):
                bad('GRID-SUMMARY',f'{cid}/{nm}: fails_everywhere wrong')

for (cid,nm),fs in seen_name.items():
    if len(fs)>1: bad('DUPLICATE-NAME',f'{cid}/{nm} in {fs}')
for (cid,tf,h),names in seen_fault.items():
    if len(names)>1: bad('DUPLICATE-FAULT',f'{cid} {tf}: identical netlist from {names}')
for cid,s in splits.items():
    if len(s)>1: bad('SPLIT-INCONSISTENT',f'{cid}: {s}')

print(f'checked {n} retained instances\n')
if not fail: print('  no problems found')
for t,c in fail.most_common():
    print(f'  {t:20} {c}')
    for m in detail[t]: print(f'      {m}')
sys.exit(1 if fail else 0)
