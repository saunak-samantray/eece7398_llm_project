#!/usr/bin/env python3
"""Run each retained instance over the full 9-point grid, so the record says WHERE it fails,
not just at nominal. Also confirms a fault is not a nominal-only artifact."""
import sys,json,shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent)); sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from patches import apply
import generate as G
REF=G.REF; OUT=G.OUT
ref_dut=(REF/'dut.spice').read_text(); ref_params=(REF/'params.cir').read_text()
d=json.loads((OUT/'instances.json').read_text())
def grid(i):
    f=i['target_file']; base=(ref_dut if f=='dut.spice' else ref_params)
    faulty=apply(base.encode(),i['patch']).decode()
    c=OUT/Path(i['case']).name/'grid'
    if c.exists(): shutil.rmtree(c)
    c.mkdir(parents=True)
    (c/'dut.spice').write_text(faulty if f=='dut.spice' else ref_dut)
    (c/'params.cir').write_text(faulty if f=='params.cir' else ref_params)
    r=G.evaluate(c/'dut.spice',c/'params.cir',c/'eval',quick=False)
    per={}
    for cond,v in r['conditions'].items():
        per[cond]=dict(simulates=v['ok'],failing=G.check(v.get('metrics',{})) if v['ok'] else ['<no data>'])
    nfail=sum(1 for v in per.values() if v['failing'])
    return i['name'],dict(conditions=per,conditions_failing=nfail,conditions_total=len(per),
                          fails_everywhere=(nfail==len(per)))
ret=[i for i in d['instances'] if i['status']=='retained']
with ThreadPoolExecutor(6) as ex: res=dict(ex.map(grid,ret))
for i in d['instances']:
    if i['status']=='retained': i['grid']=res[i['name']]
(OUT/'instances.json').write_text(json.dumps(d,indent=1))
for n,v in res.items(): print(f"  {n:30s} fails at {v['conditions_failing']}/{v['conditions_total']} conditions  everywhere={v['fails_everywhere']}")
