#!/usr/bin/env python3
"""Independent grader. Re-simulates a CLEAN COPY of the agent's final netlist OUTSIDE the agent
workspace, against the visible specs at all nine conditions plus the hidden suite.

Verified repair success = legal AND executes AND passes every visible AND hidden check.
Also records visible-only passes, which measure specification overfitting.
"""
import json,sys,shutil,subprocess
from pathlib import Path
import hidden_tests
S4=next(d for d in Path(__file__).resolve().parents if (d/'dataset-build').is_dir())/'dataset-build/stage4-faults'
REF=S4/'references/lb_opamp_1_1'
VIS=json.loads((REF/'spec.json').read_text())['visible_specs']
def grade(workdir,outdir):
    w,o=Path(workdir),Path(outdir)
    if o.exists(): shutil.rmtree(o)
    o.mkdir(parents=True)
    for f in ('dut.spice','params.cir'):
        if not (w/f).exists(): return dict(legal=False,reason=f'missing {f}',verified_repair=False,visible_pass=False)
        shutil.copy2(w/f,o/f)                      # clean copy, outside the agent's reach
    res=o/'visible.json'
    subprocess.run([sys.executable,str(REF/'evaluator.py'),str(o/'dut.spice'),str(res),str(o/'vis'),
                    str(o/'params.cir')],capture_output=True,text=True,timeout=3600)
    if not res.exists(): return dict(legal=False,reason='evaluator produced no result',verified_repair=False,visible_pass=False)
    d=json.loads(res.read_text())
    per={}
    for cond,v in d['conditions'].items():
        if not v['ok']: per[cond]=['<did not simulate>']; continue
        m=v.get('metrics',{})
        per[cond]=[k for k,s in VIS.items()
                   if m.get(k) is None or not (m[k]>s['limit'] if s['op']=='>' else m[k]<s['limit'])]
    legal=d['simulation_ok']
    visible_pass=legal and not any(per.values())
    # share the single 9-point run already performed above; checks remain separate
    hid=hidden_tests.run(o/'dut.spice',o/'params.cir',o/'hidden',precomputed=d,case_dir=o/'vis') if legal else dict(all_passed=False)
    return dict(legal=legal,visible_pass=visible_pass,hidden_pass=bool(hid.get('all_passed')),
                verified_repair=bool(legal and visible_pass and hid.get('all_passed')),
                visible_detail=per,hidden_detail=hid,
                nominal_metrics=d['conditions'].get('1.8_27',{}).get('metrics'))
