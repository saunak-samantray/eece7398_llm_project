#!/usr/bin/env python3
"""PROTECTED evaluator for flat reference circuits (bias / voltage reference).

These are DC circuits, so the testbench runs one operating point per supply/temperature condition
and reads the quantities named in PROBES. Startup behaviour is deliberately NOT a visible metric:
it belongs to the hidden suite, which must use analyses no feedback condition exposes.
"""
import sys,os,re,json,shutil,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE=Path(__file__).resolve().parent
_ROOT=next(d for d in Path(__file__).resolve().parents if (d/'dataset-build').is_dir())
NG=_ROOT/'tools/ngspice-45.2/bin/ngspice'
KIND='R1'
FULL=[(v,t) for v in (1.8, 1.89, 1.98) for t in (-40,27,125)]
def _num(log,pat):
    m=re.search(pat,log,re.M|re.I)
    return float(m.group(1)) if m else None
def extract(log):
    if KIND=='B1':
        i1=_num(log,r'^\s*i\(vl1\)\s*=\s*([-\d.eE+]+)'); i2=_num(log,r'^\s*i\(vl2\)\s*=\s*([-\d.eE+]+)')
        m={'iout1_A':abs(i1) if i1 is not None else None}
        m['mirror_ratio']=abs(i2/i1) if (i1 and i2) else None
        return m
    v=_num(log,r'^\s*v\(vref\)\s*=\s*([-\d.eE+]+)'); idd=_num(log,r'^\s*i\(vsup\)\s*=\s*([-\d.eE+]+)')
    return {'vref_V':v,'iq_A':abs(idd) if idd is not None else None}
def run_point(case,dut,params,vdd,T):
    d=case/f'v{vdd}_T{T}'
    if d.exists(): shutil.rmtree(d)
    d.mkdir(parents=True)
    tb=(HERE/'testbench.cir').read_text()
    tb=tb.replace('__VDD__',str(vdd)).replace('__TEMP__',str(T))
    (d/'testbench.cir').write_text(tb)
    shutil.copy2(dut,d/'dut.spice')
    if Path(params).exists(): shutil.copy2(params,d/'params.cir')
    shutil.copy2(HERE/'.spiceinit',d/'.spiceinit')
    try:
        p=subprocess.run([str(NG),'-b','testbench.cir'],cwd=d,text=True,capture_output=True,timeout=600)
        log=p.stdout+p.stderr; rc=p.returncode
    except subprocess.TimeoutExpired:
        return dict(ok=False,reason='timeout',metrics={},diagnostics=['timeout'])
    (d/'run.log').write_text(log)
    diag=[l for l in log.splitlines() if re.search(r'\b(error|fatal|singular|no convergence|could not find)\b',l,re.I)]
    m=extract(log)
    fatal=[l for l in diag if re.search(r'could not find a valid modelname|incomplete or empty netlist|no convergence|singular matrix|Simulation interrupted',l,re.I)]
    ok=(rc==0) and not fatal and any(v is not None for v in m.values())
    reason='' if ok else ((f'exit {rc} ' if rc else '')+('; '.join(fatal)[:110] if fatal else 'no measurable output')).strip()
    return dict(ok=ok,reason=reason,metrics=m,diagnostics=diag[:6])
def main():
    a=[x for x in sys.argv[1:] if not x.startswith('--')]; flags=[x for x in sys.argv[1:] if x.startswith('--')]
    dut,result,case=Path(a[0]),Path(a[1]),Path(a[2])
    params=Path(a[3]) if len(a)>3 else HERE/'params.cir'
    pts=[FULL[len(FULL)//2]] if '--quick' in flags else FULL
    case.mkdir(parents=True,exist_ok=True); conds={}; ok=True; diags=[]
    # The grid points are independent: each runs its own ngspice in its own directory and
    # shares nothing. Running several at once cannot change a result, so they are folded back
    # in grid order below. Serial unless EVALUATOR_POINT_WORKERS says otherwise.
    _n = max(1, int(os.environ.get('EVALUATOR_POINT_WORKERS') or 1))
    if _n > 1 and len(pts) > 1:
        with ThreadPoolExecutor(min(_n, len(pts))) as _ex:
            _rs = list(_ex.map(lambda p: run_point(case, dut, params, *p), pts))
    else:
        _rs = [run_point(case, dut, params, vdd, T) for vdd, T in pts]
    for (vdd, T), r in zip(pts, _rs):
        conds[f'{vdd}_{T}'] = r
        if not r['ok']: ok=False; diags+= r['diagnostics'] or [r['reason']]
    result.write_text(json.dumps(dict(simulation_ok=ok,conditions=conds,diagnostics=diags[:12],points=len(pts)),indent=1))
    return 0 if ok else 1
if __name__=='__main__': sys.exit(main())
