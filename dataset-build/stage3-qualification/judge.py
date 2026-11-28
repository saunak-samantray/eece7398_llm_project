#!/usr/bin/env python3 -I
"""Apply visible spec limits to parsed 45.2 runs. Reads runs/*/*/run.log (so partial reruns are safe)."""
import re,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from qualify import parse
R=Path(__file__).resolve().parent/'runs'
SPECS={ # metric:(op,limit,provenance)
 **{c:{'dcgain':('>',60,'suite-config'),'gain_bandwidth_product':('>',1e6,'suite-config'),'phase_margin':('>',60,'suite-config')} for c in ['fan_smc']},
 **{c:{'dcgain':('>',60,'suite-config'),'gain_bandwidth_product':('>',1e6,'suite-config'),'phase_in_deg':('>',60,'suite-config')} for c in ['song_dacfc','qu2017_azc']},
 'sky130_lp_opamp':{'gain':('>',40,'suite-config'),'ugf':('>',1e6,'suite-config'),'pm':('>',45,'suite-config')},
 'sky130_bgr':{'vref':('>',0.7,'suite-config')},
}
out={}
for cd in sorted(R.iterdir()):
    rows=[]
    for pd in sorted(cd.iterdir()):
        if not (pd/'run.log').exists(): continue
        log=(pd/'run.log').read_text(); m=parse(log)
        diag=[l for l in log.splitlines() if re.search(r'\b(warning|error|fatal|failed|singular)\b',l,re.I)]
        chk={}
        for k,(op,lim,prov) in SPECS[cd.name].items():
            v=m.get(k); ok=v is not None and ((v>lim) if op=='>' else (v<lim)); chk[k]=dict(value=v,limit=lim,pass_=bool(ok))
        rows.append(dict(point=pd.name,diag=len(diag),checks=chk,metrics=m))
    allp=all(all(c['pass_'] for c in r['checks'].values()) for r in rows)
    out[cd.name]=dict(n_points=len(rows),all_pass=allp,rows=rows)
    fails=[(r['point'],k) for r in rows for k,c in r['checks'].items() if not c['pass_']]
    print(f"{cd.name:16s} points={len(rows)} all_pass={allp} fails={fails[:6]} max_diag={max(r['diag'] for r in rows)}")
(Path(__file__).resolve().parent/'judge-results.json').write_text(json.dumps(out,indent=1))
