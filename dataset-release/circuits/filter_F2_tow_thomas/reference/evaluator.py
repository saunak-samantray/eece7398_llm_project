#!/usr/bin/env python3
"""PROTECTED evaluator for marker-split decks (project-authored filters and references).

testbench.cir holds everything outside the DUT markers and includes ./dut.spice and ./params.cir.
Metric extraction is selected by KIND. simulation_ok means the run produced data; metrics absent
because the circuit is broken are electrical results, judged by the caller against spec.json.
"""
import sys,os,re,json,shutil,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
_ROOT=next(d for d in Path(__file__).resolve().parents if (d/'dataset-build').is_dir())
NG=_ROOT/'tools/ngspice-45.2/bin/ngspice'
KIND='F2'
FULL=[(v,t) for v in (1.62, 1.8, 1.98) for t in (-40,27,125)]
def _f1(d):
    f=d[:,0]; g=20*np.log10(np.abs(d[:,1]+1j*d[:,2])+1e-300)
    at=lambda x: float(np.interp(np.log10(x),np.log10(f),g))
    m={'gain_10k_dB':at(1e4),'att_5M_dB':at(5e6)-at(1e4)}
    ref=at(1e4)-3; r=np.where(g<ref)[0]
    if len(r) and r[0]>0:
        i=r[0]; fr=(g[i-1]-ref)/(g[i-1]-g[i])
        m['f3dB_Hz']=float(10**(np.log10(f[i-1])+fr*(np.log10(f[i])-np.log10(f[i-1]))))
    else: m['f3dB_Hz']=None
    return m
def _f2(d):
    f=d[:,0]; o=d[:,1]+1j*d[:,2]; g=20*np.log10(np.abs(o)+1e-300); lf=np.log10(f)
    i=int(np.argmax(g)); m={'peak_gain_dB':float(g[i]),'f0_Hz':float(f[i])}
    ref=g[i]-3
    cross=lambda a,b: 10**(lf[a]+(g[a]-ref)/(g[a]-g[b])*(lf[b]-lf[a]))
    lo=np.where(g[:i]<ref)[0]; hi=np.where(g[i:]<ref)[0]
    m['q']=float(f[i]/(cross(i+hi[0]-1,i+hi[0])-cross(lo[-1],lo[-1]+1))) if len(lo) and len(hi) else None
    o2=d[:,4]+1j*d[:,5]; m['lp_dc_gain_dB']=float(20*np.log10(abs(o2[0])+1e-300))
    return m
EXTRACT={'F1':_f1,'F2':_f2}
def run_point(case,dut,params,vdd,T):
    d=case/f'v{vdd}_T{T}'
    if d.exists(): shutil.rmtree(d)
    d.mkdir(parents=True)
    tb=(HERE/'testbench.cir').read_text()
    tb=re.sub(r'(?im)^\.param vdd=[\d.]+',f'.param vdd={vdd}',tb)
    tb=re.sub(r'temp=-?[\d.]+ tnom=27',f'temp={T} tnom=27',tb)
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
    try: m=EXTRACT[KIND](np.loadtxt(d/'ac_out.txt'))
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
