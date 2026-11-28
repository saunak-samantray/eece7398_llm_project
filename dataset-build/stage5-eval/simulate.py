#!/usr/bin/env python3
"""Agent-facing simulator tool (conditions B and C only). Runs in the agent workspace.

Enforces the shared candidate budget, runs the PROTECTED evaluator on the agent's current netlist
at the nominal condition only, and prints either raw simulator output (B) or structured
metric/limit/deviation/pass-fail fields (C). It never reveals the reference, the fault, the
corner results or the hidden tests.
"""
import json,sys,subprocess,tempfile
from pathlib import Path
W=Path(__file__).resolve().parent
EVAL=next(d for d in Path(__file__).resolve().parents if (d/'dataset-build').is_dir())/'dataset-build/stage4-faults/references/lb_opamp_1_1/evaluator.py'
SPEC=json.loads((W/'spec.json').read_text())['visible_specs']
def main():
    b=json.loads((W/'.budget.json').read_text())
    if b['calls']>=b['max']:
        print(f"BUDGET EXHAUSTED: {b['calls']}/{b['max']} simulator calls used."); return 2
    b['calls']+=1; (W/'.budget.json').write_text(json.dumps(b))
    with tempfile.TemporaryDirectory(prefix='agent-sim-') as td:
        res=Path(td)/'r.json'
        p=subprocess.run([sys.executable,str(EVAL),str(W/'dut.spice'),str(res),str(Path(td)/'case'),
                          str(W/'params.cir'),'--quick'],capture_output=True,text=True,timeout=1800)
        d=json.loads(res.read_text()) if res.exists() else {'simulation_ok':False,'conditions':{}}
    n=d['conditions'].get('1.8_27',{}); m=n.get('metrics',{}) or {}
    print(f"[call {b['calls']}/{b['max']}]")
    if b['condition']=='B':
        print(f"ngspice status: {'completed' if n.get('ok') else 'FAILED'}")
        if n.get('reason'): print(f"note: {n['reason']}")
        for k,v in m.items(): print(f" {k} = {'(no value)' if v is None else repr(v)}")
    else:
        print(f"{'metric':10s} {'value':>16s} {'target':>12s} {'deviation':>12s}  result")
        for k,s in SPEC.items():
            v=m.get(k); tgt=f"{s['op']} {s['limit']:g}"
            if v is None:
                print(f"{k:10s} {'not measurable':>16s} {tgt:>12s} {'n/a':>12s}  FAIL"); continue
            ok=v>s['limit'] if s['op']=='>' else v<s['limit']
            dev=(v-s['limit'])/s['limit']*100
            print(f"{k:10s} {v:16.4g} {tgt:>12s} {dev:+11.1f}% {'  PASS' if ok else '  FAIL'}")
    return 0
if __name__=='__main__': sys.exit(main())
