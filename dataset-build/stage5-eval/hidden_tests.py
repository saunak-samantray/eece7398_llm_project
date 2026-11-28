#!/usr/bin/env python3
"""INDEPENDENT hidden test suite. Never present in the agent workspace, never used by feedback.

Checks only requirements implied by the disclosed specification, using stimuli and analyses that
no feedback condition exposes:
  H1 corner compliance - the disclosed specs at the EIGHT non-nominal supply/temperature points
                         (feedback only ever simulates nominal 1.8 V / 27 C)
  H2 input offset      - |Vos| bound. Implied by "differential amplifier"; no visible spec measures
                         it, so a repair that rebalances the pair to fake the AC numbers is caught.
  H3 supply current    - quiescent current bound; catches repairs that meet AC specs by brute force.
"""
import json,re,sys,subprocess,tempfile
from pathlib import Path
S4=next(d for d in Path(__file__).resolve().parents if (d/'dataset-build').is_dir())/'dataset-build/stage4-faults'
REF=S4/'references/lb_opamp_1_1'
SPEC=json.loads((REF/'spec.json').read_text())
VIS=SPEC['visible_specs']
HIDDEN_LIMITS=dict(offset_abs_V=dict(op='<',limit=0.05),idd_abs_A=dict(op='<',limit=5e-3))
def _run(dut,params,case,quick):
    res=case.parent/'hidden_result.json'
    cmd=[sys.executable,str(REF/'evaluator.py'),str(dut),str(res),str(case),str(params)]
    if quick: cmd.append('--quick')
    subprocess.run(cmd,capture_output=True,text=True,timeout=3600)
    return json.loads(res.read_text()) if res.exists() else {'simulation_ok':False,'conditions':{}}
def _probe_log(case):
    """H2/H3 read quantities the visible evaluator never reports."""
    lg=case/'v1.8_T27'/'run.log'
    if not lg.exists(): return {}
    t=lg.read_text(); out={}
    # ngspice prints the computed input offset as "<value> = <value>" on the line after the marker
    m=re.search(r'Calculate Offset\*\*\*\s*\n\s*(-?[\d.]+(?:[eE][-+]?\d+)?)\s*=',t)
    if m: out['offset_abs_V']=abs(float(m.group(1)))
    # supply current appears as the source branch current
    m=re.search(r'v\.xtb_tran\.vdd#branch\s+(-?[\d.]+(?:[eE][-+]?\d+)?)',t)
    if m: out['idd_abs_A']=abs(float(m.group(1)))
    return out
def run(dut,params,workdir,precomputed=None,case_dir=None):
    """precomputed/case_dir let the grader share ONE 9-point simulation run instead of repeating it.
    The hidden CHECKS and the quantities they extract stay separate from the visible ones; only the
    underlying simulation is shared. That sharing is a disclosed limitation: a fully independent
    suite would use its own testbench deck."""
    w=Path(workdir); w.mkdir(parents=True,exist_ok=True)
    if precomputed is not None: d=precomputed
    else: d=_run(dut,params,w/'grid',quick=False)
    results={}
    # H1: disclosed specs at the eight non-nominal conditions
    h1={}
    for cond,v in d['conditions'].items():
        if cond=='1.8_27': continue
        if not v['ok']: h1[cond]=['<did not simulate>']; continue
        m=v.get('metrics',{})
        h1[cond]=[k for k,s in VIS.items()
                  if m.get(k) is None or not (m[k]>s['limit'] if s['op']=='>' else m[k]<s['limit'])]
    results['H1_corners']=dict(passed=all(not f for f in h1.values()),detail=h1)
    # H2/H3: quantities no feedback condition exposes
    probes=_probe_log(Path(case_dir) if case_dir else w/'grid')
    h23={}
    for k,s in HIDDEN_LIMITS.items():
        v=probes.get(k)
        h23[k]=dict(value=v,limit=s['limit'],
                    passed=(v is not None and (v<s['limit'] if s['op']=='<' else v>s['limit'])))
    results['H2_offset']=h23['offset_abs_V']; results['H3_supply_current']=h23['idd_abs_A']
    results['all_passed']=(results['H1_corners']['passed'] and h23['offset_abs_V']['passed']
                           and h23['idd_abs_A']['passed'])
    return results
