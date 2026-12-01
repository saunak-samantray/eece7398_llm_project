#!/usr/bin/env python3
"""Independent grader. Re-simulates a CLEAN COPY of the agent's final netlist OUTSIDE the agent
workspace, against the visible specs at all nine conditions plus the hidden suite.

Verified repair success = legal AND executes AND passes every visible AND hidden check.
Also records visible-only passes, which measure specification overfitting.
"""
import json,sys,shutil,subprocess
from pathlib import Path
_COST=[None]
def _timeout(circ):
    """Scale the grading cap to how long this circuit's own reference needs. One flat 3600 s
    for every circuit killed the first held-out run: fan_smc's reference alone is 2778 s, and
    under contention a single grading of it went past the cap and took the whole run with it."""
    if _COST[0] is None:
        try:
            r=next(d for d in Path(__file__).resolve().parents
                   if (d/'audit/results/circuits.json').exists())
            _COST[0]=json.loads((r/'audit/results/circuits.json').read_text())
        except Exception: _COST[0]={}
    ref=(_COST[0].get(getattr(circ,'cid',None)) or {}).get('ref_seconds') or 600
    return max(3600,int(ref*6))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import hidden_tests
from proc import run_contained
from task_ctx import Circuit
def grade(workdir,outdir,circuit):
    circ=circuit if isinstance(circuit,Circuit) else Circuit(circuit)
    REF,VIS=circ.ref,circ.vis
    w,o=Path(workdir),Path(outdir)
    if o.exists(): shutil.rmtree(o)
    o.mkdir(parents=True)
    for f in ('dut.spice','params.cir'):
        if not (w/f).exists(): return dict(legal=False,reason=f'missing {f}',verified_repair=False,visible_pass=False)
        shutil.copy2(w/f,o/f)                      # clean copy, outside the agent's reach
    res=o/'visible.json'
    # the evaluator spawns ngspice; on a timeout both must go, or the next grading inherits
    # a core that is already busy
    run_contained([sys.executable,str(REF/'evaluator.py'),str(o/'dut.spice'),str(res),str(o/'vis'),
                   str(o/'params.cir')],capture_output=True,text=True,timeout=_timeout(circ))
    if not res.exists(): return dict(legal=False,reason='evaluator produced no result',verified_repair=False,visible_pass=False)
    d=json.loads(res.read_text())
    per={}
    for cond,v in d['conditions'].items():
        if not v['ok']: per[cond]=['<did not simulate>']; continue
        m=v.get('metrics',{})
        per[cond]=[k for k,s in VIS.items() if hidden_tests._fails(m.get(k),s)]
    legal=d['simulation_ok']
    visible_pass=legal and not any(per.values())
    # share the single 9-point run already performed above; checks remain separate
    hid=hidden_tests.run(o/'dut.spice',o/'params.cir',o/'hidden',circ,precomputed=d,case_dir=o/'vis') if legal else dict(all_passed=False)
    return dict(legal=legal,visible_pass=visible_pass,hidden_pass=bool(hid.get('all_passed')),
                verified_repair=bool(legal and visible_pass and hid.get('all_passed')),
                visible_detail=per,hidden_detail=hid,
                circuit=circ.cid,nominal_metrics=d['conditions'].get(circ.nominal,{}).get('metrics'))
