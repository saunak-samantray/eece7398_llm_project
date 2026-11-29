#!/usr/bin/env python3
"""Audit A4/A5/A11/A13/A14. Every number is recomputed; nothing is read from the manifest.

Circuits run in parallel with a hard per-circuit cap, so one non-converging corner cannot
stall the audit. A circuit that hits the cap is reported as TIMEOUT, which is itself a result.
"""
import sys,json,shutil,time,subprocess,argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
S4=HERE.parent/'dataset-build/stage4-faults'
sys.path.insert(0,str(S4)); sys.path.insert(0,str(S4.parent))
import generate as G
from patches import apply_any as apply,sha   # apply_any replays patch chains (combined faults)
_ap=argparse.ArgumentParser()
_ap.add_argument('--circuits',default='')
_ap.add_argument('--workers',type=int,default=5)
_ap.add_argument('--cap',type=int,default=900,help='per-simulation cap in seconds')
_ap.add_argument('--out',default='circuits.json')
_A=_ap.parse_args()
CAP=_A.cap
OUT=HERE/'results'; OUT.mkdir(exist_ok=True)
WORK=OUT/('work-'+Path(_A.out).stem); shutil.rmtree(WORK,ignore_errors=True); WORK.mkdir(parents=True)

def run_eval(ctx,dut,params,case,quick,cap=CAP):
    """Call the protected evaluator directly so we control the timeout."""
    case.mkdir(parents=True,exist_ok=True); res=case/'result.json'
    cmd=[sys.executable,str(ctx.ref/'evaluator.py'),str(dut),str(res),str(case),str(params)]
    if quick: cmd.append('--quick')
    t0=time.time()
    try: subprocess.run(cmd,capture_output=True,text=True,timeout=cap)
    except subprocess.TimeoutExpired:
        return dict(simulation_ok=False,conditions={},diagnostics=[f'TIMEOUT after {cap}s']),cap
    d=json.loads(res.read_text()) if res.exists() else dict(simulation_ok=False,conditions={},diagnostics=['no result'])
    return d,round(time.time()-t0,1)

def audit(cid):
    t0=time.time(); ctx=G.Ctx(cid); r={'circuit':cid}
    res,secs=run_eval(ctx,ctx.ref/'dut.spice',ctx.ref/'params.cir',WORK/cid/'ref',quick=False)
    per={c:ctx.check(v.get('metrics',{})) for c,v in res['conditions'].items()}
    r.update(ref_simulation_ok=res['simulation_ok'],ref_points=len(res['conditions']),
             ref_seconds=secs,ref_diagnostics=res.get('diagnostics',[])[:3],
             ref_points_failing={c:f for c,f in per.items() if f},
             ref_passes_all=bool(res['simulation_ok'] and len(res['conditions'])==9 and not any(per.values())))
    inst=json.loads((S4/'instances'/cid/'instances.json').read_text())
    kept=[i for i in inst['instances'] if i['status']=='retained']
    ok=0; fail=[]
    for i in kept:
        base=(ctx.ref/i['target_file']).read_bytes()
        try:
            f=apply(base,i['patch']); b=apply(f,i['patch'],reverse=True)
            assert sha(b)==sha(base) and sha(f)!=sha(base); ok+=1
        except Exception as e: fail.append(f"{i['name']}: {e}")
    r.update(instances=len(kept),reversible=ok,reversal_failures=fail)
    if kept:
        i=kept[0]; base=(ctx.ref/i['target_file']).read_bytes()
        f=apply(base,i['patch']); b=apply(f,i['patch'],reverse=True)
        def stage(name,blob):
            c=WORK/cid/name; c.mkdir(parents=True,exist_ok=True)
            d,p=c/'dut.spice',c/'params.cir'
            d.write_bytes(blob if i['target_file']=='dut.spice' else ctx.dut.encode())
            p.write_bytes(blob if i['target_file']=='params.cir' else ctx.params.encode())
            return run_eval(ctx,d,p,c/'eval',quick=True)[0]
        rr=stage('rev',b); fr=stage('faulty',f)
        r.update(sampled_instance=i['name'],
                 reversed_passes_nominal=bool(rr['simulation_ok'] and not ctx.check(G.nominal(rr).get('metrics',{}))),
                 faulty_fails_nominal=bool(ctx.check(G.nominal(fr).get('metrics',{}))))
    r['seconds']=round(time.time()-t0,1)
    print(f"{cid:26s} ref_ok={str(r['ref_passes_all']):5s} pts={r['ref_points']} "
          f"rev={r['reversible']}/{r['instances']} "
          f"recovered={r.get('reversed_passes_nominal')} faulty_fails={r.get('faulty_fails_nominal')} "
          f"({r['seconds']}s)",flush=True)
    return r

cids=(_A.circuits.split(',') if _A.circuits
      else sorted(p.name for p in (S4/'references').iterdir() if p.is_dir()))
print(f'{len(cids)} circuits, {_A.workers} at a time, {CAP}s cap per simulation\n',flush=True)
with ThreadPoolExecutor(_A.workers) as ex: rows=list(ex.map(audit,cids))
(OUT/_A.out).write_text(json.dumps({r['circuit']:r for r in rows},indent=1))
print('\nWROTE',OUT/_A.out)
