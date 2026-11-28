#!/usr/bin/env python3
"""Per-circuit configuration for the evaluation harness.

Every module that used to hardcode `references/lb_opamp_1_1` now takes a Circuit. Nothing in
here is agent-visible; it is imported only by the harness, grader and hidden suite.
"""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
S4=HERE.parent/'stage4-faults'

# Which hidden probes each circuit's testbench can actually supply. H1 (corner compliance) is
# universal and needs no probe. H2/H3 read the run log and exist only where the LOADBench
# testbench prints them; claiming them elsewhere would be a silent pass, so they are declared
# per circuit and reported as not-applicable where absent.
HIDDEN_PROBES={
 'lb_opamp_1_1':  ('offset_abs_V','idd_abs_A'),
 'lb_opamp_8_7':  ('offset_abs_V','idd_abs_A'),
 'lb_opamp_33_7': ('offset_abs_V','idd_abs_A'),
 'lb_opamp_43_9': ('offset_abs_V','idd_abs_A'),
 'lb_opamp_47_9': ('offset_abs_V','idd_abs_A'),
 'fan_smc':                 (),
 'filter_F1_sallen_key_lp4':(),
 'filter_F2_tow_thomas':    (),
 'bias_B1_beta_multiplier': (),
 'ref_R1_bandgap':          (),
}
HIDDEN_LIMITS=dict(offset_abs_V=dict(op='<',limit=0.05),idd_abs_A=dict(op='<',limit=5e-3))

class Circuit:
    def __init__(self,cid):
        self.cid=cid
        self.ref=S4/'references'/cid
        if not self.ref.is_dir(): raise SystemExit(f'unknown circuit: {cid}')
        self.spec=json.loads((self.ref/'spec.json').read_text())
        self.vis=self.spec['visible_specs']
        self.evaluator=self.ref/'evaluator.py'
        self.probes=HIDDEN_PROBES.get(cid,())
        self.nominal=f"{self.spec['conditions']['supply_V'][len(self.spec['conditions']['supply_V'])//2]}_27"
    def instances(self,retained_only=True):
        j=json.loads((S4/'instances'/self.cid/'instances.json').read_text())
        out=[]
        for i in j['instances']:
            if retained_only and i['status']!='retained': continue
            out.append({**i,'circuit_id':self.cid,'family':j['family'],'split':j['split']})
        return out

def all_circuits():
    return sorted(p.name for p in (S4/'references').iterdir() if p.is_dir())

def circuits_for(split=None):
    out=[]
    for cid in all_circuits():
        j=json.loads((S4/'instances'/cid/'instances.json').read_text())
        if split and j['split']!=split: continue
        out.append(cid)
    return out

def fmt_req(s):
    """Human-readable requirement for a visible spec, for any op including 'between'."""
    if s['op']=='between': return f"between {s['lo']:g} and {s['hi']:g}"
    return f"{s['op']} {s['limit']:g}"

def spec_ok(v,s):
    if v is None: return False
    if s['op']=='between': return s['lo']<=v<=s['hi']
    return v>s['limit'] if s['op']=='>' else v<s['limit']

def deviation_pct(v,s):
    """Signed distance from the nearest violated edge, as a percentage of that edge."""
    if v is None: return None
    if s['op']=='between':
        if v<s['lo']: return (v-s['lo'])/abs(s['lo'])*100 if s['lo'] else None
        if v>s['hi']: return (v-s['hi'])/abs(s['hi'])*100 if s['hi'] else None
        mid=(s['lo']+s['hi'])/2
        return (v-mid)/abs(mid)*100 if mid else 0.0
    lim=s['limit']
    return (v-lim)/abs(lim)*100 if lim else None
