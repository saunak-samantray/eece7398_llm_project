#!/usr/bin/env python3 -I
import json
from pathlib import Path
D=json.loads((Path(__file__).resolve().parent/'lb-robust-results.json').read_text()); S=D['specs']
out={}
for n,v in D['designs'].items():
    k='three' if 'ThreeStage' in n else 'two'
    if 'results' not in v: out[n]=dict(verdict='NOT QUALIFIED',reason=f"0 of {v['screened']} sized points passed at 1.8V/-40C and 125C"); continue
    pts={}; 
    for r in v['results']:
        ok=all(r['metrics'].get(m) is not None and r['metrics'][m]>lim for m,(op,lim) in S[k].items())
        pts[(r['vdd'],r['temp'])]=(ok,r)
    full=all(o for o,_ in pts.values()); mid=all(o for (vd,T),(o,_) in pts.items() if vd>=1.8)
    worst={m:min(r['metrics'][m] for _,r in pts.values() if r['metrics'].get(m) is not None) for m in S[k]}
    worst_mid={m:min(r['metrics'][m] for (vd,T),(o,r) in pts.items() if vd>=1.8) for m in S[k]}
    warn=max(r['diag_count'] for _,r in pts.values())
    out[n]=dict(verdict='QUALIFIED 1.62-1.98 V' if full else ('QUALIFIED 1.8-1.98 V (documented supply range)' if mid else 'NOT QUALIFIED'),
        worst_all={a:round(b,3) for a,b in worst.items()},worst_1p8_1p98={a:round(b,3) for a,b in worst_mid.items()},max_diag_lines=warn)
for n,o in out.items(): print(n.replace('Simple',''),'|',o['verdict'],'|',o.get('worst_all',o.get('reason')),'|',o.get('worst_1p8_1p98',''),'| diag',o.get('max_diag_lines',''))
(Path(__file__).resolve().parent/'lb-judge.json').write_text(json.dumps(out,indent=1))
