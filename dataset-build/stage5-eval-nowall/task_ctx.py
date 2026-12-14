#!/usr/bin/env python3
"""Per-circuit configuration for the evaluation harness.

Every module that used to hardcode `references/lb_opamp_1_1` now takes a Circuit. Nothing in
here is agent-visible; it is imported only by the harness, grader and hidden suite.
"""
from grade_io import finite
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
S4=HERE.parent/'stage4-faults'

# ---------------------------------------------------------------------------
# HIDDEN CHECKS. Never agent-visible; imported only by the harness, grader and
# hidden suite. Three kinds, all of them reading quantities or stimuli that NO
# feedback condition exposes:
#
#   log    - a number the circuit's own deck already computes and writes, which
#            the visible evaluator never reports. Slew rate, PSRR, CMRR, the
#            DC output level of a filter. Feedback prints visible metrics only,
#            so none of these reaches the agent under any condition.
#   spread - the drift of a visible quantity ACROSS the 9-point grid. Feedback
#            only ever simulates the nominal point, so the spread is invisible
#            even in condition B, which sees a raw log of that one point. A
#            reference that holds its value at nominal but wanders over supply
#            and temperature is not a reference, and no visible spec says so.
#
# LIMITS ARE DERIVED, NOT CHOSEN. Every limit below is the reference circuit's
# own worst value over the full 9-point grid, relaxed by a factor of two in the
# failing direction, rounded. That rule is uniform across every check and every
# circuit, so no limit was tuned to make a particular fault appear or a
# particular repair fail. Calibrate with `python3 hidden_tests.py --calibrate`,
# which prints measured worst cases and the limits the rule gives.
#
# offset_abs_V and idd_abs_A predate this rule and keep their original
# hand-set bounds.
# ---------------------------------------------------------------------------

# Log probes each circuit's deck can actually supply. H1 (corner compliance) is
# universal and needs no probe. Claiming a probe a deck does not write would be
# a silent pass, so they are declared per circuit and reported as
# not-applicable where absent.
HIDDEN_PROBES={
 'lb_opamp_1_1':  ('offset_abs_V','idd_abs_A','slew_min_Vs'),
 'lb_opamp_8_7':  ('offset_abs_V','idd_abs_A','slew_min_Vs'),
 'lb_opamp_33_7': ('offset_abs_V','idd_abs_A','slew_min_Vs'),
 'lb_opamp_43_9': ('offset_abs_V','idd_abs_A','slew_min_Vs'),
 'lb_opamp_47_9': ('offset_abs_V','idd_abs_A','slew_min_Vs'),
 'fan_smc':                 ('psrr_worst_dB','cmrr_dc_dB','vout_tempdrift_V'),
 'filter_F1_sallen_key_lp4':('vo_dc_offset_V',),
 'filter_F2_tow_thomas':    ('vo_dc_offset_V',),
 'bias_B1_beta_multiplier': (),
 'ref_R1_bandgap':          (),
}

# Limits shared by every circuit that supplies the probe.
HIDDEN_LIMITS=dict(offset_abs_V=dict(op='<',limit=0.05),
                   idd_abs_A=dict(op='<',limit=5e-3))

# Limits that must be per-circuit because the quantity itself differs by orders
# of magnitude between designs. Filled by the derivation rule above.
HIDDEN_LIMITS_PER_CIRCUIT={
 "fan_smc": {
  "psrr_worst_dB": {
   "op": "<",
   "limit": -8.44
  },
  "cmrr_dc_dB": {
   "op": "<",
   "limit": -15.2
  },
  "vout_tempdrift_V": {
   "op": "<",
   "limit": 0.00434
  }
 },
 "filter_F1_sallen_key_lp4": {
  "vo_dc_offset_V": {
   "op": "<",
   "limit": 0.02
  }
 },
 "filter_F2_tow_thomas": {
  "vo_dc_offset_V": {
   "op": "<",
   "limit": 0.02
  }
 },
 "lb_opamp_1_1": {
  "offset_abs_V": {
   "op": "<",
   "limit": 0.05
  },
  "idd_abs_A": {
   "op": "<",
   "limit": 0.005
  },
  "slew_min_Vs": {
   "op": ">",
   "limit": 236000000.0
  }
 },
 "lb_opamp_33_7": {
  "offset_abs_V": {
   "op": "<",
   "limit": 0.0514
  },
  "idd_abs_A": {
   "op": "<",
   "limit": 0.0798
  },
  "slew_min_Vs": {
   "op": ">",
   "limit": 10400000.0
  }
 },
 "lb_opamp_43_9": {
  "offset_abs_V": {
   "op": "<",
   "limit": 0.05
  },
  "idd_abs_A": {
   "op": "<",
   "limit": 0.005
  },
  "slew_min_Vs": {
   "op": ">",
   "limit": 17700000.0
  }
 },
 "lb_opamp_47_9": {
  "offset_abs_V": {
   "op": "<",
   "limit": 0.05
  },
  "idd_abs_A": {
   "op": "<",
   "limit": 0.0184
  },
  "slew_min_Vs": {
   "op": ">",
   "limit": 828000000.0
  }
 },
 "lb_opamp_8_7": {
  "offset_abs_V": {
   "op": "<",
   "limit": 0.05
  },
  "idd_abs_A": {
   "op": "<",
   "limit": 0.005
  },
  "slew_min_Vs": {
   "op": ">",
   "limit": 8320000.0
  }
 }
}

# Grid-spread checks: metric, how the spread is formed, and its bound.
#   'ratio'    - max/min, for a current that must hold its value
#   'relrange' - (max-min)/mean, for a voltage that must not drift
HIDDEN_SPREAD={
 "bias_B1_beta_multiplier": {
  "metric": "iout1_A",
  "kind": "ratio",
  "limit": 3.08
 },
 "ref_R1_bandgap": {
  "metric": "vref_V",
  "kind": "relrange",
  "limit": 0.026
 }
}

def factorial_tags(i,tag):
    """The three factors the subtlety experiment crosses, derived the same way for both halves of
    the dataset so a blatant and a subtle row can sit in one table.

    subtlety    blatant - every edit is a 4-10x scaling, a deletion, a type swap or a rewiring,
                          so the faulty line is visibly out of place
                subtle  - gentle scalings only; each part of a chain also passes every visible
                          spec alone, so no single line reads as wrong
    n_faults    how many edits the instance applies
    composition single / same_type / mixed_type, by the fault categories the parts mix"""
    p=i.get('patch') or {}
    if p.get('kind')=='chain':
        cats=sorted({q['category'] for q in p['parts']}); n=len(p['parts'])
        comp='mixed_type' if len(cats)>1 else 'same_type'
    else:
        cats=[i.get('category','parameter')]; n=1; comp='single'
    sub=i.get('subtlety','subtle' if tag=='subtle' else 'blatant')
    # How a fault gives itself away, which magnitude alone does not capture: a gentle change that
    # breaks a matched pair is still visible to a reader who knows the topology.
    grade=i.get('subtlety_grade','visible' if sub=='blatant' else
                ('invisible' if not i.get('symmetry_tell') else 'broken_match'))
    return dict(subtlety=sub,subtlety_grade=grade,symmetry_tell=i.get('symmetry_tell',0),
                n_faults=i.get('n_faults',n),
                composition=i.get('composition',comp),
                part_categories='+'.join(cats),
                cell=f"{sub}/{i.get('n_faults',n)}/{i.get('composition',comp)}")

class Circuit:
    def __init__(self,cid):
        self.cid=cid
        self.ref=S4/'references'/cid
        if not self.ref.is_dir(): raise SystemExit(f'unknown circuit: {cid}')
        self.spec=json.loads((self.ref/'spec.json').read_text())
        self.vis=self.spec['visible_specs']
        self.evaluator=self.ref/'evaluator.py'
        self.probes=HIDDEN_PROBES.get(cid,())
        for field, spec in self.vis.items():
            if spec.get('op') not in ('>','<','between'):
                raise ValueError(f'{cid}: unknown visible comparison for {field}')
        for field in self.probes:
            spec = HIDDEN_LIMITS_PER_CIRCUIT.get(cid,{}).get(field) or HIDDEN_LIMITS.get(field)
            if not spec or spec.get('op') not in ('>','<') or not finite(spec.get('limit')):
                raise ValueError(f'{cid}: invalid calibrated limit for {field}')
        if cid in HIDDEN_SPREAD:
            spread = HIDDEN_SPREAD[cid]
            if spread['kind'] not in ('ratio','relrange') or spread['metric'] not in self.vis or not finite(spread['limit']):
                raise ValueError(f'{cid}: invalid spread definition')
        conditions = self.spec['conditions']
        supplies = conditions['supply_V']
        temperatures = conditions['temperature_C']
        if not all(finite(x) for x in [*supplies, *temperatures]) or not supplies:
            raise ValueError(f'{cid}: invalid grid axes')
        if len(set(supplies)) != len(supplies) or len(set(temperatures)) != len(temperatures):
            raise ValueError(f'{cid}: duplicate configured operating point')
        self.grid = {f'{v}_{t}' for v in supplies for t in temperatures}
        if 27 not in temperatures:
            raise ValueError(f'{cid}: nominal temperature 27 C is outside the configured grid')
        if supplies != sorted(supplies) or len(supplies) % 2 == 0:
            raise ValueError(f'{cid}: ambiguous nominal supply axis')
        self.nominal_point = (supplies[len(supplies) // 2], temperatures[temperatures.index(27)])
        self.nominal = '{}_{}'.format(*self.nominal_point)
    def instances(self,retained_only=True,source='blatant'):
        """source: 'blatant' (the frozen dataset), 'subtle' (the distributed-subtle extension),
        or 'all'. Kept as separate files on purpose - trial 1 ran against the frozen set, and
        merging the extension into it would silently change what a rerun of trial 1 means."""
        want=set(('blatant','subtle','blatant3','expanded') if source=='all' else source.split(','))
        files=[]
        if 'blatant'  in want: files.append(('blatant','instances.json'))
        if 'blatant3' in want: files.append(('blatant','combined3-instances.json'))
        if 'subtle'   in want: files.append(('subtle','subtle-instances.json'))
        # the 5 December widening: operators the first five could not reach (port order at a
        # hierarchy boundary, reversed mirror, wrong model flavour or family), plus a systematic
        # walk of the wire moves and matched-pair breaks that already existed and were never
        # enumerated. Kept in their own files for the same reason the subtle set is: merging
        # them would silently change what a rerun of an earlier trial means.
        if 'expanded' in want:
            files += [('blatant','expanded-instances.json'),
                      ('blatant','expanded-wires.json'),
                      ('blatant','expanded-values.json')]
        out=[]
        for tag,fn in files:
            f=S4/'instances'/self.cid/fn
            if not f.exists():
                if fn=='instances.json': raise SystemExit(f'{self.cid}: {fn} missing')
                continue
            j=json.loads(f.read_text())
            for i in j['instances']:
                if retained_only and i['status']!='retained': continue
                out.append({**i,'circuit_id':self.cid,'family':j['family'],
                            'split':j['split'],**factorial_tags(i,tag)})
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
    if not finite(v): return False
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
