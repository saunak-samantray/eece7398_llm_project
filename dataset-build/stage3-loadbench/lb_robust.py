#!/usr/bin/env python3 -I
"""Robust-row search: for each design screen up to N eligible sized points (seeded shuffle) at (1.8 V, -40 C) and
(1.8 V, 125 C); take the first that passes every spec at both; then run the full 9-point sweep on it.
Selection uses corner data, so the resulting limits/rows are NOT independent of the verdict; disclosed in the record."""
import sys,json,random,itertools,csv
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
import lb_qualify as q
N=int(sys.argv[1]); names=sys.argv[2:] or sorted(p.name for p in q.LB.iterdir())
def passes(m,k):
    s=q.SPECS[k]
    for key,(op,lim) in s.items():
        v=m.get(key)
        if v is None or not (v>lim): return False
    return True
def eligible(name,relax):
    rows=list(csv.DictReader(open(q.LB/name/'FinalPOFfull.csv'))); k=q.kind(name); s=q.SPECS[k]
    return [r for r in rows if float(r['dc_gain'])>=s['gain'][1]+relax and float(r['phasemargin'])>=50 and float(r['ft'])>=2*s['ugf'][1] and float(r['vout_max'])-float(r['vout_min'])>=0.6]
RES=Path(__file__).resolve().parent/'lb-robust-results.json'
final=json.loads(RES.read_text())['designs'] if RES.exists() else {}
for n in names:
    k=q.kind(n); el=eligible(n,5); random.Random(7).shuffle(el); cand=el[:N]
    print(n,'eligible',len(el),flush=True)
    jobs=[(n,1.8,T,r,f'row{i}_') for i,r in enumerate(cand) for T in (-40,125)]
    with ThreadPoolExecutor(8) as ex: res=list(ex.map(q.job,jobs))
    chosen=None
    for i,r in enumerate(cand):
        a,b=res[2*i],res[2*i+1]
        if passes(a['metrics'],k) and passes(b['metrics'],k): chosen=r; break
    final[n]=dict(eligible=len(el),screened=len(cand),chosen_index=None if chosen is None else cand.index(chosen))
    RES.write_text(json.dumps(dict(specs=q.SPECS,designs=final),indent=1))
    if chosen is None: print('  no robust row among',len(cand)); continue
    jobs=[(n,v,T,chosen,'final_') for v,T in itertools.product(q.SUPPLY,q.TEMP)]
    with ThreadPoolExecutor(8) as ex: full=list(ex.map(q.job,jobs))
    final[n]['chosen']={c:v for c,v in chosen.items()}; final[n]['results']=full
    for r in full: print('  ',r['vdd'],r['temp'],r['diag_count'],{kk:(round(v,3) if isinstance(v,float) else v) for kk,v in r['metrics'].items() if kk in('gain','ugf','pm','swing')},flush=True)
    RES.write_text(json.dumps(dict(specs=q.SPECS,designs=final),indent=1))
