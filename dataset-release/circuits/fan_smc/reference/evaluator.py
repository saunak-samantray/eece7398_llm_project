#!/usr/bin/env python3
"""PROTECTED evaluator for fan_smc-style decks (self-contained subckt + .PARAM + testbench).

Supply is set through .PARAM supply_voltage; temperature through an injected .temp, because the
deck's own DC analysis sweeps temperature and cannot carry the operating point. AC metrics come
from wrdata with unwrapped phase. simulation_ok means the run produced data: metrics absent
because the circuit is broken (no 0 dB crossing) are electrical results, not infrastructure errors.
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
    tb=re.sub(r'(?im)^\.PARAM supply_voltage\s*=.*$',f'.PARAM supply_voltage = {vdd}',tb)
    tb=tb.replace('.PARAM supply_voltage',f'.temp {T}\n.PARAM supply_voltage',1)
    (d/'testbench.cir').write_text(tb)
    shutil.copy2(dut,d/'dut.spice'); shutil.copy2(params,d/'params.cir')
    shutil.copy2(HERE/'.spiceinit',d/'.spiceinit')
    try:
        p=subprocess.run([str(NG),'-b','testbench.cir'],cwd=d,text=True,capture_output=True,timeout=600)
        log=p.stdout+p.stderr; rc=p.returncode
    except subprocess.TimeoutExpired:
        return dict(ok=False,reason='timeout',metrics={},diagnostics=['timeout'])
    (d/'run.log').write_text(log)
    diag=[l for l in log.splitlines() if re.search(r'\b(error|fatal|singular|no convergence|could not find)\b',l,re.I)]
    m={}
    try: m.update(ac_metrics(d/'ac_out.txt'))
    except Exception as e: return dict(ok=False,reason=f'no AC data: {e}',metrics={},diagnostics=diag[:6])
    fatal=[l for l in diag if re.search(r'could not find a valid modelname|incomplete or empty netlist|no convergence|singular matrix|Simulation interrupted',l,re.I)]
    ok=(rc==0) and not fatal
    return dict(ok=ok,reason='' if ok else ((f'exit {rc} ' if rc else '')+'; '.join(fatal)[:110]).strip(),
                metrics=m,diagnostics=diag[:6])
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
