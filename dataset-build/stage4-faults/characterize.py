#!/usr/bin/env python3
"""Run each retained instance over the full 9-point grid, so the record says WHERE it fails,
not just at nominal. Also confirms a fault is not a nominal-only artifact.

usage: characterize.py <circuit_id> [--workers N]

Generation screens candidates at nominal only (quick), so without this pass an instance's
record cannot say whether it fails everywhere or at a single corner. Workers default to 2:
ngspice runs are CPU-bound and over-parallelising them is what made an earlier audit mistake
contention for circuit failure.
"""
import sys,json,shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent))
from patches import apply_any as apply   # apply_any replays patch chains (combined faults)
import generate as G
cid=sys.argv[1]
workers=int(sys.argv[sys.argv.index('--workers')+1]) if '--workers' in sys.argv else 2
ctx=G.Ctx(cid)
ref_dut,ref_params=ctx.dut,ctx.params
inst_file=ctx.out/'instances.json'
d=json.loads(inst_file.read_text())
def grid(i):
    f=i['target_file']; base=(ref_dut if f=='dut.spice' else ref_params)
    faulty=apply(base.encode(),i['patch']).decode()
    c=ctx.out/Path(i['case']).name/'grid'
    if c.exists(): shutil.rmtree(c)
    c.mkdir(parents=True)
    (c/'dut.spice').write_text(faulty if f=='dut.spice' else ref_dut)
    (c/'params.cir').write_text(faulty if f=='params.cir' else ref_params)
    r=ctx.evaluate(c/'dut.spice',c/'params.cir',c/'eval',quick=False)
    per={}
    for cond,v in r['conditions'].items():
        per[cond]=dict(simulates=v['ok'],failing=ctx.check(v.get('metrics',{})) if v['ok'] else ['<no data>'])
    nfail=sum(1 for v in per.values() if v['failing'])
    return i['name'],dict(conditions=per,conditions_failing=nfail,conditions_total=len(per),
                          fails_everywhere=(nfail==len(per)))
ret=[i for i in d['instances'] if i['status']=='retained']
with ThreadPoolExecutor(workers) as ex: res=dict(ex.map(grid,ret))
for i in d['instances']:
    if i['status']=='retained': i['grid']=res[i['name']]
inst_file.write_text(json.dumps(d,indent=1))
for n,v in res.items():
    print(f"  {n:34s} fails at {v['conditions_failing']}/{v['conditions_total']} conditions  everywhere={v['fails_everywhere']}")
