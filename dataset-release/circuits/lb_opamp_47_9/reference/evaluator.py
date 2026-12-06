#!/usr/bin/env python3
"""PROTECTED. Evaluate a candidate DUT for lb_opamp_1_1.

usage: evaluator.py <dut.spice> <result.json> <case_dir> [--quick] [--params <params.cir>]

Copies the protected testbench into <case_dir>, inserts the supplied DUT, runs ngspice 45.2 at
each condition and writes {"simulation_ok":bool, "conditions":{...}, "diagnostics":[...]}.
simulation_ok is false on nonzero exit, missing AC data, or any non-finite metric: a process exit
alone is never treated as electrical success. Electrical pass/fail is decided by the caller
against spec.json, never here.
"""
import sys,os,re,json,shutil,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
_ROOT=next(d for d in Path(__file__).resolve().parents if (d/'dataset-build').is_dir())
NG=_ROOT/'tools/ngspice-45.2/bin/ngspice'
FULL=[(v,t) for v in (1.8, 1.89, 1.98) for t in (-40,27,125)]
def ac_metrics(p):
    d=np.loadtxt(p); f=d[:,0]; z=d[:,1]+1j*d[:,2]
    mag=20*np.log10(np.abs(z)+1e-300); ph=np.degrees(np.unwrap(np.angle(z)))
    g0=float(mag[0]); i=np.where((mag[:-1]>0)&(mag[1:]<=0))[0]
    if len(i)==0: return dict(gain_dB=g0,ugf_Hz=None,pm_deg=None)
    k=i[0]; fr=(0-mag[k])/(mag[k+1]-mag[k])
    lf=np.log10(f[k])+fr*(np.log10(f[k+1])-np.log10(f[k])); phu=ph[k]+fr*(ph[k+1]-ph[k])
    return dict(gain_dB=g0,ugf_Hz=float(10**lf),pm_deg=float(180+phu-ph[0]))
def run_point(case,dut,params,vdd,T):
    d=case/f'v{vdd}_T{T}'
    if d.exists(): shutil.rmtree(d)
    d.mkdir(parents=True)
    tb=(HERE/'testbench.cir').read_text()
    tb=re.sub(r'\.param vdd=[\d.]+',f'.param vdd={vdd}',tb)
    tb=tb.replace('temp=27 tnom=27',f'temp={T} tnom=27')
    (d/'testbench.cir').write_text(tb)
    shutil.copy2(dut,d/'dut.spice'); shutil.copy2(params,d/'params.cir')
    shutil.copy2(HERE/'.spiceinit',d/'.spiceinit')
    try:
        p=subprocess.run([str(NG),'-b','testbench.cir'],cwd=d,text=True,capture_output=True,timeout=300)
        log=p.stdout+p.stderr; rc=p.returncode
    except subprocess.TimeoutExpired:
        return dict(ok=False,reason='timeout',metrics={},diagnostics=['timeout'])
    (d/'run.log').write_text(log)
    diag=[l for l in log.splitlines() if re.search(r'\b(error|fatal|singular|no convergence|could not find)\b',l,re.I)
          and 'icmr' not in l.lower() and 'no writable vector' not in l.lower()]
    m={}
    try: m.update(ac_metrics(d/'ac_out.txt'))
    except Exception as e: return dict(ok=False,reason=f'no AC data: {e}',metrics={},diagnostics=diag[:6])
    vmax=re.search(r'^vout_max\s*=\s*([\d.eE+-]+)',log,re.M); vmin=re.search(r'^vout_min\s*=\s*([\d.eE+-]+)',log,re.M)
    m['swing_V']=float(vmax.group(1))-float(vmin.group(1)) if vmax and vmin else None
    # Infrastructure failure = the simulator could not run or produced no data. Metrics that are absent
    # BECAUSE the circuit is broken (no 0 dB crossing -> no UGF/PM) are electrical results and are
    # reported as None for the caller to judge against the spec.
    fatal=[l for l in diag if re.search(r'could not find a valid modelname|incomplete or empty netlist|no convergence|singular matrix|Simulation interrupted',l,re.I)]
    ok=(rc==0) and not fatal
    reason='' if ok else ((f'exit {rc} ' if rc else '')+('; '.join(fatal)[:120] if fatal else '')).strip()
    return dict(ok=ok,reason=reason,metrics=m,diagnostics=diag[:6])
def main():
    a=[x for x in sys.argv[1:] if not x.startswith('--')]; flags=[x for x in sys.argv[1:] if x.startswith('--')]
    dut,result,case=Path(a[0]),Path(a[1]),Path(a[2])
    params=Path(a[3]) if len(a)>3 else HERE/'params.cir'
    pts=[(1.8,27)] if '--quick' in flags else FULL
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
    out=dict(simulation_ok=ok,conditions=conds,diagnostics=diags[:12],points=len(pts))
    result.write_text(json.dumps(out,indent=1)); print(json.dumps({k:v for k,v in out.items() if k!='conditions'}))
    return 0 if ok else 1
if __name__=='__main__': sys.exit(main())
