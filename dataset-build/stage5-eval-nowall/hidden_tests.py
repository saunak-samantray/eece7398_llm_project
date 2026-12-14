#!/usr/bin/env python3
"""INDEPENDENT hidden test suite. Never present in the agent workspace, never used by feedback.

Checks only requirements implied by the disclosed specification, using stimuli and analyses that
no feedback condition exposes:

  H1 corner compliance - the disclosed specs at the EIGHT non-nominal supply/temperature points.
                         Feedback only ever simulates nominal. Applies to EVERY circuit.
  H2 input offset      - |Vos| bound. Implied by "differential amplifier"; no visible spec measures
                         it, so a repair that rebalances the pair to fake the AC numbers is caught.
  H3 supply current    - quiescent current bound; catches repairs that meet AC specs by brute force.
  H4 log probes        - quantities each circuit's own deck already computes and writes but the
                         visible evaluator never reports: slew rate (the transient step response
                         the proposal names, measured by the op-amp decks all along), supply and
                         common-mode rejection, and the DC output level of a filter.
  H5 grid spread       - the drift of a visible quantity ACROSS the nine points. A reference that
                         holds its value at nominal and wanders over supply and temperature is not
                         a reference, and no visible spec says so.

Every limit is derived, not chosen: the reference's own worst value over the nine-point grid,
relaxed by a factor of two in the failing direction. `--calibrate` prints the measurement and the
limit the rule gives. See task_ctx for the table.

Where a deck does not supply a probe the check is reported as not_applicable - never as a silent
pass.
"""
import json,re,sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from task_ctx import (Circuit,HIDDEN_LIMITS,HIDDEN_LIMITS_PER_CIRCUIT,HIDDEN_SPREAD)

from grade_io import finite, read_result, validate_grid

def _run(circ,dut,params,case,quick):
    res=case.parent/'hidden_result.json'
    res.unlink(missing_ok=True)
    cmd=[sys.executable,str(circ.evaluator),str(dut),str(res),str(case),str(params)]
    if quick: cmd.append('--quick')
    completed = subprocess.run(cmd,capture_output=True,text=True,timeout=3600)
    result = read_result(res)
    if not isinstance(result, dict) or completed.returncode != int(not result.get('simulation_ok')):
        raise ValueError('unexpected hidden evaluator exit status')
    return result

def _col0(p,idx):
    """ngspice wrdata repeats a scalar meas result down every row; row 0 is the value."""
    try: f=p.read_text().strip().splitlines()[0].split()
    except Exception: return None
    try: return float(f[idx])
    except (IndexError,ValueError): return None

# Require the whole numeric token. A truncated exponent cannot be a finite probe.
NUMBER = r'([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)(?=\s|$)'


def _probe_log(case, nominal=None, expected=None):
    """Quantities the visible evaluator never reports, read across the WHOLE grid.

    H2/H3 come from the nominal point, as before. The H4 probes are worst-case over every
    supply/temperature directory the run produced, so a circuit that slews well at 27 C and not
    at 125 C is caught."""
    case=Path(case)
    cases=([case / name for name in sorted(expected)] if expected else sorted(case.glob('v*_T*')) or [case])
    out={}; slew=[]; psrr=[]; cmrr=[]; drift=[]; voff=[]
    for d in cases:
        lg=d/'run.log'
        if not lg.exists(): continue
        txt=lg.read_text()
        if d.name == nominal or (nominal is None and d.name.endswith('_T27')):
            m=re.search(r'Calculate Offset\*\*\*\s*\n\s*(-?[\d.]+(?:[eE][-+]?\d+)?)\s*=',txt)
            if m and finite(float(m.group(1))): out.setdefault('offset_abs_V',abs(float(m.group(1))))
            m=re.search(r'v\.xtb_tran\.vdd#branch\s+'+NUMBER,txt)
            if m and finite(float(m.group(1))): out.setdefault('idd_abs_A',abs(float(m.group(1))))
        # slew rate: the transient step response the op-amp decks have always measured
        sp=re.search(r'slew_pos:\s*'+NUMBER,txt)
        sn=re.search(r'slew_neg:\s*'+NUMBER,txt)
        if sp and sn:
            v=min(abs(float(sp.group(1))),abs(float(sn.group(1))))
            if finite(float(sp.group(1))) and finite(float(sn.group(1))): slew.append(v)
        # filter DC output level: a unity-gain buffer chain must sit at the input bias
        vo=re.search(r'vo_dc:\s*'+NUMBER,txt)
        if vo:
            m=re.match(r'v([\d.]+)_T',d.name)
            if m: voff.append(abs(float(vo.group(1))-float(m.group(1))/2))
        # fan_smc writes its meas results beside the log
        pp=_col0(d/'AMP_TB_ACDC_PSRR',1); pn=_col0(d/'AMP_TB_ACDC_PSRR',3)
        if finite(pp) and finite(pn): psrr.append(max(pp,pn))
        cm=_col0(d/'AMP_TB_ACDC_CMRR_dcgain',1)
        if cm is not None: cmrr.append(cm)
        dr=_col0(d/'AMP_TB_ACDC_DC_raw',1)
        if dr is not None: drift.append(abs(dr))
    for key, values, worst in [('slew_min_Vs', slew, min), ('vo_dc_offset_V', voff, max),
                               ('psrr_worst_dB', psrr, max), ('cmrr_dc_dB', cmrr, max),
                               ('vout_tempdrift_V', drift, max)]:
        if len(values) == len(cases) and all(map(finite, values)):
            out[key] = worst(values)
    return out

def _spread(conditions,metric,kind):
    """Drift of one visible metric across the nine points. Feedback shows one point, so this is
    invisible to every condition including B."""
    vals=[v.get('metrics',{}).get(metric) for v in conditions.values() if v.get('ok')]
    vals=[abs(x) for x in vals if isinstance(x,(int,float))]
    if len(vals)!=len(conditions) or len(vals)<2 or not all(map(finite,vals)) or min(vals)<=0: return None
    peak = max(vals)
    value = peak/min(vals) if kind=='ratio' else (1-min(vals)/peak)/(sum(v/peak for v in vals)/len(vals))
    return value if finite(value) else None

def run(dut,params,workdir,circuit,precomputed=None,case_dir=None):
    """precomputed/case_dir let the grader share ONE 9-point simulation run instead of repeating it.
    The hidden CHECKS and the quantities they extract stay separate from the visible ones; only the
    underlying simulation is shared. That sharing is a disclosed limitation: a fully independent
    suite would use its own testbench deck."""
    circ=circuit if isinstance(circuit,Circuit) else Circuit(circuit)
    w=Path(workdir); w.mkdir(parents=True,exist_ok=True)
    try:
        d=precomputed if precomputed is not None else _run(circ,dut,params,w/'grid',quick=False)
        validate_grid(circ, d)
    except (TypeError, ValueError, OSError, subprocess.TimeoutExpired) as exc:
        return dict(circuit=circ.cid, all_passed=False, reason=str(exc),
                    H1_corners=dict(passed=False, points=0, detail={}))
    results={'circuit':circ.cid}
    # H1: disclosed specs at every non-nominal condition
    h1={}
    for cond,v in d['conditions'].items():
        if cond==circ.nominal: continue
        if not v.get('ok'): h1[cond]=['<did not simulate>']; continue
        m=v.get('metrics',{})
        h1[cond]=[k for k,s in circ.vis.items() if _fails(m.get(k),s)]
    results['H1_corners']=dict(passed=bool(h1) and all(not f for f in h1.values()),
                               points=len(h1),detail=h1)
    # H2/H3: only where the testbench supplies the probe
    probes=_probe_log(Path(case_dir) if case_dir else w/'grid', 'v'+circ.nominal.replace('_','_T'),
                      {'v'+key.replace('_','_T') for key in circ.grid})
    per=HIDDEN_LIMITS_PER_CIRCUIT.get(circ.cid,{})
    applicable=[]
    for key,label in (('offset_abs_V','H2_offset'),('idd_abs_A','H3_supply_current')):
        if key not in circ.probes:
            results[label]=dict(applicable=False,reason='testbench does not expose this quantity')
            continue
        # a per-circuit limit wins, exactly as it does for H4. Reading the family default
        # directly here is what made lb_opamp_47_9 impossible: its reference draws 9.2 mA
        # against a 5 mA default, so no repair, not even restoring the reference, could pass.
        s=per.get(key) or HIDDEN_LIMITS[key]; v=probes.get(key)
        ok=(finite(v) and (v<s['limit'] if s['op']=='<' else v>s['limit']))
        results[label]=dict(applicable=True,value=v,limit=s['limit'],passed=ok)
        applicable.append(ok)
    # H4: log probes - quantities the deck computes and the visible evaluator never reports
    h4={}
    for key in circ.probes:
        if key in ('offset_abs_V','idd_abs_A'): continue
        s=per.get(key) or HIDDEN_LIMITS.get(key)
        v=probes.get(key)
        if s is None:
            raise ValueError(f'no calibrated limit for declared probe {key}')
        ok=(finite(v) and (v<s['limit'] if s['op']=='<' else v>s['limit']))
        h4[key]=dict(applicable=True,value=v,op=s['op'],limit=s['limit'],passed=ok)
        applicable.append(ok)
    results['H4_probes']=h4 or dict()
    # H5: drift of a visible quantity across the nine points; feedback sees one point only
    sp=HIDDEN_SPREAD.get(circ.cid)
    if not sp:
        results['H5_grid_spread']=dict(applicable=False,
                                       reason='no grid-spread check defined for this circuit')
    else:
        v=_spread(d['conditions'],sp['metric'],sp['kind'])
        ok=(finite(v) and v<sp['limit'])
        results['H5_grid_spread']=dict(applicable=True,metric=sp['metric'],kind=sp['kind'],
                                       value=v,limit=sp['limit'],passed=ok)
        applicable.append(ok)
    results['all_passed']=bool(d['simulation_ok'] and results['H1_corners']['passed'] and all(applicable))
    results['checks_applied']=1+len(applicable)
    results['measured']={k:v for k,v in probes.items() if finite(v)}
    # every visible metric's grid spread, both forms, so --calibrate can propose a bound
    results['spreads']={k:{kd:_spread(d['conditions'],k,kd) for kd in ('ratio','relrange')}
                        for k in circ.vis}
    return results

def _fails(v,s):
    if not finite(v): return True
    op=s['op']
    if op=='between': return not (s['lo']<=v<=s['hi'])
    return not (v>s['limit'] if op=='>' else v<s['limit'])

# A multiplicative margin is meaningless for a quantity whose ideal value is zero: twice
# almost-nothing is still almost-nothing, and the check becomes a hair trigger that a sound
# repair can trip. Those get an absolute floor instead, set from the physics rather than from
# the measurement. 20 mV of DC offset is about 1% of a 1.8 V rail -- far below anything that
# matters electrically, and far above simulator noise.
FLOOR={'vo_dc_offset_V':0.020}

def _derive(op,worst,key=None):
    """The limit rule: the reference's worst value over the grid, relaxed by a factor of two in
    the failing direction, then held out to the floor above where one applies. Written out so
    nobody has to trust a typed number."""
    v=worst/2.0 if op=='>' else worst*2.0
    if op=='<' and worst<0: v=worst/2.0        # a dB rejection figure: less negative is worse
    f=FLOOR.get(key)
    if f is not None and op=='<': v=max(v,f)
    return float(f'{v:.3g}')

if __name__=='__main__':
    # Audit B7: every reference must pass the hidden suite.
    # --calibrate: measure the references and print the limits the rule above gives.
    import task_ctx,tempfile
    cal='--calibrate' in sys.argv
    DIRECTION={'slew_min_Vs':'>','vo_dc_offset_V':'<','psrr_worst_dB':'<','cmrr_dc_dB':'<',
               'vout_tempdrift_V':'<'}
    bad=0; prop={}
    for cid in task_ctx.all_circuits():
        c=Circuit(cid)
        with tempfile.TemporaryDirectory() as td:
            w=Path(td)/'h'
            r=run(c.ref/'dut.spice',c.ref/'params.cir',w,c,case_dir=w/'grid')
        n=r['H1_corners']
        if cal:
            print(f'### {cid}')
            for k in c.probes:
                if k in ('offset_abs_V','idd_abs_A'): continue
                v=r['measured'].get(k); op=DIRECTION.get(k,'<')
                if v is None: print(f'   {k:18} NOT MEASURED'); continue
                lim=_derive(op,v,k)
                print(f'   {k:18} worst={v:<14.6g} -> {op} {lim:g}')
                prop.setdefault(cid,{})[k]=dict(op=op,limit=lim)
            for k,v in sorted((r.get('spreads') or {}).items()):
                rt,rr=v.get('ratio'),v.get('relrange')
                if rt is None: continue
                print(f'   spread {k:<16} ratio={rt:.4g} (-> < {_derive("<",rt):g})  '
                      f'relrange={rr:.4g} (-> < {_derive("<",rr):g})')
            continue
        h4=[k for k,x in (r.get('H4_probes') or {}).items() if x.get('applicable')]
        h5=r['H5_grid_spread'].get('applicable')
        extra=[k for k in ('H2_offset','H3_supply_current') if r[k].get('applicable')]+h4
        if h5: extra.append('H5_'+HIDDEN_SPREAD[cid]['metric'])
        print(f"{cid:26s} all_passed={str(r['all_passed']):5s} checks={r['checks_applied']:2d} "
              f"H1 over {n['points']} pts passed={n['passed']} extra={extra or 'none'}")
        if not r['all_passed']:
            for lbl in ('H2_offset','H3_supply_current'):
                x=r[lbl]
                if x.get('applicable') and not x['passed']: print(f'    {lbl}: {x}')
            for k,x in (r.get('H4_probes') or {}).items():
                if x.get('applicable') and not x['passed']: print(f'    H4 {k}: {x}')
            x=r['H5_grid_spread']
            if x.get('applicable') and not x['passed']: print(f'    H5: {x}')
        bad+= not r['all_passed']
    if cal:
        print('\n# paste into task_ctx.HIDDEN_LIMITS_PER_CIRCUIT')
        print(json.dumps(prop,indent=1))
    else:
        n=len(task_ctx.all_circuits())
        print(f'\n{n-bad}/{n} references pass the hidden suite')
        sys.exit(1 if bad else 0)
