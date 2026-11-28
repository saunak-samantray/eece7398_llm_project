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
TASK=json.loads((W/'.task.json').read_text())
EVAL=Path(TASK['evaluator'])      # protected, outside this workspace
SPEC=json.loads((W/'spec.json').read_text())['visible_specs']
def _req(s):
    if s['op']=='between': return f"between {s['lo']:g} and {s['hi']:g}"
    return f"{s['op']} {s['limit']:g}"
def _ok(v,s):
    if v is None: return False
    if s['op']=='between': return s['lo']<=v<=s['hi']
    return v>s['limit'] if s['op']=='>' else v<s['limit']
def _dev(v,s):
    if s['op']=='between':
        if v<s['lo']: return (v-s['lo'])/abs(s['lo'])*100 if s['lo'] else None
        if v>s['hi']: return (v-s['hi'])/abs(s['hi'])*100 if s['hi'] else None
        mid=(s['lo']+s['hi'])/2
        return (v-mid)/abs(mid)*100 if mid else 0.0
    return (v-s['limit'])/abs(s['limit'])*100 if s['limit'] else None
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
    conds=json.loads((W/'spec.json').read_text())['conditions']['supply_V']
    nom=f"{conds[len(conds)//2]}_27"
    n=d['conditions'].get(nom,{}); m=n.get('metrics',{}) or {}
    print(f"[call {b['calls']}/{b['max']}]")
    if b['condition']=='B':
        print(f"ngspice status: {'completed' if n.get('ok') else 'FAILED'}")
        if n.get('reason'): print(f"note: {n['reason']}")
        for k,v in m.items(): print(f" {k} = {'(no value)' if v is None else repr(v)}")
    else:
        print(f"{'metric':12s} {'value':>16s} {'target':>26s} {'deviation':>12s}  result")
        for k,sp in SPEC.items():
            v=m.get(k); tgt=_req(sp)
            if v is None:
                print(f"{k:12s} {'not measurable':>16s} {tgt:>26s} {'n/a':>12s}  FAIL"); continue
            ok=_ok(v,sp); dev=_dev(v,sp)
            ds='n/a' if dev is None else f'{dev:+.1f}%'
            print(f"{k:12s} {v:16.4g} {tgt:>26s} {ds:>12s} {'  PASS' if ok else '  FAIL'}")
    return 0
if __name__=='__main__': sys.exit(main())
