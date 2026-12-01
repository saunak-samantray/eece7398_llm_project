#!/usr/bin/env python3
"""Derive the hidden-test limits from reference runs already on disk.

Re-simulating ten references over nine points each costs hours and produces, by construction,
the same numbers as the audit's stored reference pass. So this reads those instead -- but only
after checking that every stored run used a netlist byte-identical to the reference shipping
today. A stale run would calibrate the limits against a circuit that no longer exists, so the
hash check is a hard gate, not a warning.

The limit rule is the one stated in task_ctx: each reference's own worst value over the grid,
relaxed by a factor of two in the failing direction. Nothing here is hand-picked.

  python3 calibrate_hidden.py            # print measurements and the limits they imply
  python3 calibrate_hidden.py --write    # also write them into task_ctx.py
"""
import sys,json,hashlib,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import hidden_tests
from task_ctx import Circuit,HIDDEN_PROBES,HIDDEN_LIMITS,S4

STORE=HERE.parent.parent/'audit/results/work-circuits'
DIRECTION={'slew_min_Vs':'>','vo_dc_offset_V':'<','psrr_worst_dB':'<','cmrr_dc_dB':'<',
           'vout_tempdrift_V':'<','offset_abs_V':'<','idd_abs_A':'<'}
# Which visible quantity each reference circuit must hold steady across the grid, and how the
# spread is formed. Only the two references: every other circuit has a log probe instead.
SPREAD_OF={'bias_B1_beta_multiplier':('iout1_A','ratio'),
           'ref_R1_bandgap':('vref_V','relrange')}

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def check_fresh(cid):
    """Refuse to calibrate from a run of a netlist that is no longer the reference."""
    cur=sha((S4/'references'/cid/'dut.spice'))
    cases=sorted((STORE/cid/'ref').glob('v*_T*'))
    if not cases: return None,'no stored runs'
    for c in cases:
        d=c/'dut.spice'
        if not d.exists(): return None,f'{c.name}: no netlist recorded'
        if sha(d)!=cur:   return None,f'{c.name}: STALE, ran a different netlist'
    return cases,None

def extract_for(cid):
    """Reuse the circuit's own protected evaluator to read metrics, so calibration and grading
    parse the log the same way."""
    f=S4/'references'/cid/'evaluator.py'
    spec=importlib.util.spec_from_file_location(f'ev_{cid}',f)
    m=importlib.util.module_from_spec(spec)
    try: spec.loader.exec_module(m)
    except SystemExit: pass
    return getattr(m,'extract',None)

def main():
    out={}; spreads={}; problems=[]
    for cid in sorted(HIDDEN_PROBES):
        cases,err=check_fresh(cid)
        print(f'### {cid}')
        if err:
            print(f'   SKIPPED: {err}'); problems.append((cid,err)); continue
        print(f'   {len(cases)} stored points, all matching the current reference')
        probes=hidden_tests._probe_log(STORE/cid/'ref')
        for k in HIDDEN_PROBES[cid]:
            v=probes.get(k); op=DIRECTION[k]
            if v is None:
                if k in HIDDEN_LIMITS:
                    # the family default applies and the testbench does not expose the probe,
                    # so there is nothing to calibrate and nothing that can fail
                    print(f'   {k:18} not exposed by this testbench; family default stands')
                    continue
                print(f'   {k:18} NOT MEASURED in the stored runs')
                problems.append((cid,f'{k} missing')); continue
            lim=hidden_tests._derive(op,v,k)
            fam=HIDDEN_LIMITS.get(k)
            note=''
            if fam is not None and op=='<' and lim>fam['limit']:
                # Loosen the family default only where this circuit's own reference cannot
                # meet it. Never tighten below it: that would change circuits whose results
                # are already in hand. offset_abs_V and idd_abs_A used to skip this entirely,
                # so a single 5 mA default stood for five op-amps whose references draw
                # anywhere from 0.01 mA to 40 mA.
                note=f'   (family default {fam["limit"]:g} cannot be met by this reference)'
            elif fam is not None and op=='<':
                lim=fam['limit']; note='   (family default, which this reference meets)'
            print(f'   {k:18} worst={v:<14.6g} -> {op} {lim:g}{note}')
            out.setdefault(cid,{})[k]=dict(op=op,limit=lim)
        if cid in SPREAD_OF:
            metric,kind=SPREAD_OF[cid]
            ex=extract_for(cid)
            conds={}
            for c in cases:
                lg=c/'run.log'
                if not lg.exists(): continue
                conds[c.name]=dict(ok=True,metrics=ex(lg.read_text()) if ex else {})
            v=hidden_tests._spread(conds,metric,kind)
            if v is None:
                print(f'   spread {metric:<12} NOT MEASURABLE'); problems.append((cid,'spread'))
            else:
                lim=hidden_tests._derive('<',v)
                print(f'   spread {metric:<12} ({kind}) worst={v:.6g} -> < {lim:g}')
                spreads[cid]=dict(metric=metric,kind=kind,limit=lim)
    print('\n# HIDDEN_LIMITS_PER_CIRCUIT'); print(json.dumps(out,indent=1))
    print('\n# HIDDEN_SPREAD');            print(json.dumps(spreads,indent=1))
    if problems:
        print('\nPROBLEMS:'); [print('  ',c,'-',e) for c,e in problems]
    if '--verify' in sys.argv:
        print('\n=== every reference against the frozen limits ===')
        print('Note: the limits were DERIVED from these same measurements, so passing is')
        print('expected and proves the plumbing -- that each probe is read, compared in the')
        print('right direction, and applied to the right circuit -- not that the limits are')
        print('independently valid. What makes them defensible is the fixed rule, not this run.')
        import task_ctx as TC
        importlib.reload(TC)
        bad=0
        print('\n-- every applicable limit vs the reference, family defaults included --')
        for cid in sorted(HIDDEN_PROBES):
            probes=hidden_tests._probe_log(STORE/cid/'ref')
            per=TC.HIDDEN_LIMITS_PER_CIRCUIT.get(cid,{})
            for k in ('offset_abs_V','idd_abs_A'):
                if k not in Circuit(cid).probes: continue
                s=per.get(k) or TC.HIDDEN_LIMITS[k]
                v=probes.get(k)
                ok=(v is not None and (v<s['limit'] if s['op']=='<' else v>s['limit']))
                if not ok: bad+=1
                src='per-circuit' if per.get(k) else 'family default'
                print(f"  {cid:28} {k:14} {v if v is None else f'{v:.4g}'} vs "
                      f"{s['op']}{s['limit']:g} ({src}) {'ok' if ok else '*** REFERENCE FAILS ***'}")
        print()
        for cid in sorted(HIDDEN_PROBES):
            probes=hidden_tests._probe_log(STORE/cid/'ref')
            per=TC.HIDDEN_LIMITS_PER_CIRCUIT.get(cid,{})
            line=[]
            for k,s in per.items():
                v=probes.get(k)
                ok=(v is not None and (v<s['limit'] if s['op']=='<' else v>s['limit']))
                margin=(abs(v/s['limit']) if s['limit'] else float('inf')) if v is not None else 0
                line.append(f"{k}={'ok' if ok else 'FAIL'}({margin:.2g}x)")
                bad+= not ok
            sp=TC.HIDDEN_SPREAD.get(cid)
            if sp:
                ex=extract_for(cid)
                conds={c.name:dict(ok=True,metrics=ex((c/'run.log').read_text()) if ex else {})
                       for c in sorted((STORE/cid/'ref').glob('v*_T*')) if (c/'run.log').exists()}
                v=hidden_tests._spread(conds,sp['metric'],sp['kind'])
                ok=(v is not None and v<sp['limit'])
                line.append(f"spread_{sp['metric']}={'ok' if ok else 'FAIL'}")
                bad+= not ok
            print(f"  {cid:28} {'  '.join(line) or '(corner compliance only)'}")
        print(f"\n{'all references pass the new checks' if not bad else str(bad)+' FAILED'}")
        print('H1 corner compliance is evidenced separately: ref_points_failing is empty for')
        print('all ten circuits in audit/results/circuits.json.')
        return 1 if bad else 0
    if '--write' in sys.argv:
        p=HERE/'task_ctx.py'; t=p.read_text()
        t=t.replace('HIDDEN_LIMITS_PER_CIRCUIT={}',
                    'HIDDEN_LIMITS_PER_CIRCUIT='+json.dumps(out,indent=1))
        t=t.replace('HIDDEN_SPREAD={}','HIDDEN_SPREAD='+json.dumps(spreads,indent=1))
        p.write_text(t); print('\nwritten into task_ctx.py')
    return 1 if problems else 0

if __name__=='__main__': sys.exit(main())
