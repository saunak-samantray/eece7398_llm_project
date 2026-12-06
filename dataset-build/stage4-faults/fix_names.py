"""One-off repair: make retained instance names unique WITHIN each circuit.

expand.py now calls uniquify() on every pass's output, but the cohorts written before that
was added still carry duplicates - several name tags truncate the token that told siblings
apart (every LOADBench net starts 'FirstStage', so four different faults all became
mr-release-XDiodeTransistorNmos1-FirstStage).

That matters because name is the primary key downstream: diagnosis.py writes one release
directory per name and failure_analysis.py / rerun.py index on (circuit_id, name), so a
duplicate silently overwrites its twin. Pure rename - no netlist, patch or metric is touched,
so nothing needs re-simulating.

Only instances whose name is NOT unique are renamed, so every already-unique name is stable.
"""
import json,sys,collections,glob
from pathlib import Path
ROOT=Path('dataset-build/stage4-faults/instances')
APPLY='--apply' in sys.argv
BUSY={'bias_B1_beta_multiplier','ref_R1_bandgap','fan_smc'}   # the queue is writing these

def detect_indent(p):
    for ln in Path(p).read_text().splitlines():
        if ln.startswith(('  ','\t')): return len(ln)-len(ln.lstrip())
    return None

total=0
for circ_dir in sorted(ROOT.iterdir()):
    if not circ_dir.is_dir(): continue
    circ=circ_dir.name
    if circ in BUSY:
        print(f'  SKIP {circ} (a pass is writing it)'); continue
    files=sorted(circ_dir.glob('*.json'))
    # gather every retained name across the circuit's cohort files
    seen=collections.Counter(); recs=[]
    for f in files:
        try: d=json.loads(f.read_text())
        except Exception: continue
        if not isinstance(d,dict) or 'instances' not in d: continue
        for idx,i in enumerate(d['instances']):
            if isinstance(i,dict) and i.get('status')=='retained':
                seen[i.get('name')]+=1; recs.append((f,idx,i))
    dup={n for n,c in seen.items() if c>1}
    if not dup: continue
    used=set(seen)                      # never collide with an existing unique name
    changes=collections.defaultdict(list)
    for f,idx,i in recs:
        if i['name'] not in dup: continue
        base=i['name']; cid=i.get('candidate')
        new=f'{base}-{cid}' if cid else f'{base}-{idx:04d}'
        k=2
        while new in used: new=f'{base}-{cid or idx:04d}-{k}'; k+=1
        used.add(new); changes[f].append((idx,base,new))
    n=sum(len(v) for v in changes.values()); total+=n
    print(f'  {circ:28} {n} renames')
    for f,ch in changes.items():
        for idx,old,new in ch[:2]: print(f'      {old[:44]:44} -> {new[:52]}')
        if APPLY:
            d=json.loads(f.read_text())
            for idx,old,new in ch:
                assert d['instances'][idx]['name']==old, f'index moved: {f} {idx}'
                d['instances'][idx]['name']=new
            ind=detect_indent(f)
            tmp=f.with_suffix('.json.tmp')
            tmp.write_text(json.dumps(d,indent=ind)+'\n')
            tmp.replace(f)
print(f'  TOTAL {total} renames  ({"APPLIED" if APPLY else "dry run"})')
