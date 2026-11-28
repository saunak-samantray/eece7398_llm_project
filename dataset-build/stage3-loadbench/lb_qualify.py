#!/usr/bin/env python3 -I
"""Qualify LOADBench op-amps under ngspice 45.2 + pinned SKY130, 9 supply x temp points.
Sized point = one row of the dataset's FinalPOFfull.csv (selected on nominal data only, see select_row).
AC metrics (UGF, PM) are computed here from wrdata output with unwrapped phase; other metrics come from
the testbench's own echo lines. No .spiceinit ng_nomodcheck is used."""
import csv,re,sys,json,subprocess,hashlib,shutil,itertools,statistics,math
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
ROOT=next(d for d in Path(__file__).resolve().parents if (d/'dataset-build').is_dir())
LB=ROOT/'dataset-build/loadbench/extracted'
OUT=Path(__file__).resolve().parent/'runs'
NG=ROOT/'tools/ngspice-45.2/bin/ngspice'
PDKLIB=ROOT/'dataset-build/loadbench/reduced_pdk/reduced_sky130_combined/sky130.lib.spice'  # LOADBench's own continuous (unbinned) SKY130 models
SUPPLY=[1.62,1.8,1.98]; TEMP=[-40,27,125]
SPECS={'two':dict(gain=('>',40),ugf=('>',1e7),pm=('>',45),swing=('>',0.5)),
       'three':dict(gain=('>',70),ugf=('>',1e6),pm=('>',45),dc_margin=('>',0.15))}
def kind(n): return 'three' if 'ThreeStage' in n else 'two'
def select_row(name):
    rows=list(csv.DictReader(open(LB/name/'FinalPOFfull.csv'))); k=kind(name); s=SPECS[k]
    ok=[r for r in rows if float(r['dc_gain'])>=s['gain'][1]+8 and float(r['phasemargin'])>=55
        and float(r['ft'])>=3*s['ugf'][1] and float(r['vout_max'])-float(r['vout_min'])>=0.7]
    if not ok: return None,len(rows),0
    ok.sort(key=lambda r:float(r['area'])); return ok[len(ok)//2],len(rows),len(ok)
def params_text(name,row):
    base=(LB/name/'example_run/params.cir').read_text()
    cols={k:float(v) for k,v in row.items() if k.startswith('param_')}
    mm=re.search(r'(?m)^\.param\s+param_w\w+\s*=\s*([\d.eE+-]+)\s*$',base); unit=1.0  # sizes in um: hsa/skywaterpdk sets scale=1e-6; verified by exact reproduction of CSV metrics
    def rep(m):
        n=m.group(1)
        if n not in cols: return m.group(0)
        v=cols[n]
        if n.startswith(('param_l','param_w')): v*=unit
        return f'.param {n}={v:.9g}'
    return re.sub(r'(?m)^\.param\s+(param_\w+)\s*=.*$',rep,base)
def build3(name,vdd,T):
    t=(LB/name/'example_run/CombinedTestBench.cir').read_text()
    sub=re.search(r'\.subckt\s+(\S+)\s+ibias in1 in2 out sourceNmos sourcePmos.*?\.ends[^\n]*',t,re.S|re.I)
    assert sub, name
    opt=f'option reltol=1e-3 vntol=1e-6 abstol=1e-12 temp={T} tnom=27 gmin=1e-12 pivrel=1e-3 maxextiter=5'
    return f'''** DC-feedback open-loop AC bench (project-authored) around LOADBench subckt {sub.group(1)}
.include ./params.cir
.param vdd={vdd}
.param Cload=1e-12
.param ibias=10u
.lib "{PDKLIB}" tt
{sub.group(0)}
Vdd vdd! 0 DC {{vdd}}
Ibias nib 0 DC {{ibias}}
Xop nib inp inn out 0 vdd! {sub.group(1)}
Vcm inp 0 DC {{vdd/2}}
Lfb out inn 1T
Cin inn sig 1T
Vac sig 0 DC 0 AC 1
Cload out 0 {{Cload}}
.control
{opt}
op
echo vout_dc: $&v(out)
ac dec 20 1 1G
wrdata ac_out.txt out
.endc
.end
'''
def build(name,vdd,T):
    t=(LB/name/'example_run/CombinedTestBench.cir').read_text()
    t=re.sub(r'\.lib\s+\S*sky130\.lib\.spice\s+tt',f'.lib "{PDKLIB}" tt',t)
    t=re.sub(r'\.param vdd=[\d.]+',f'.param vdd={vdd}',t)
    t=t.replace('temp=27 tnom=27',f'temp={T} tnom=27')
    t=t.replace('\tac dec 20 1 1G','\tac dec 20 1 1G\n\twrdata ac_out.txt xtb_ac_vtran.out',1)
    assert 'wrdata ac_out.txt' in t and f'temp={T}' in t
    return t
def acmetrics(p):
    d=np.loadtxt(p); f=d[:,0]; z=d[:,1]+1j*d[:,2]
    mag=20*np.log10(np.abs(z)); ph=np.degrees(np.unwrap(np.angle(z)))
    g0=mag[0]; i=np.where((mag[:-1]>0)&(mag[1:]<=0))[0]
    if len(i)==0: return dict(ugf=None,pm=None,gain_ac=float(g0))
    k=i[0]; fr=(0-mag[k])/(mag[k+1]-mag[k]); lf=np.log10(f[k])+fr*(np.log10(f[k+1])-np.log10(f[k]))
    phu=ph[k]+fr*(ph[k+1]-ph[k]); return dict(ugf=float(10**lf),pm=float(180+phu-ph[0]),gain_ac=float(g0),ph0=float(ph[0]))
def num(log,key):
    m=re.search(rf'^{key}\s*[:=]\s*([+-]?\d+\.?\d*(?:[eE][+-]?\d+)?)',log,re.M); return float(m.group(1)) if m else None
def job(a):
    name,vdd,T,row=a[:4]; tag=a[4] if len(a)>4 else ''; d=OUT/name/f'{tag}v{vdd}_T{T}'
    if d.exists(): shutil.rmtree(d)
    d.mkdir(parents=True)
    (d/'params.cir').write_text(params_text(name,row)); (d/'CombinedTestBench.cir').write_text((build3 if kind(name)=='three' else build)(name,vdd,T))
    (d/'.spiceinit').write_text('set ngbehavior=hsa\nset skywaterpdk\noption sparse\n')
    try:
        p=subprocess.run([str(NG),'-b','CombinedTestBench.cir'],cwd=d,text=True,capture_output=True,timeout=900); log=p.stdout+'\n'+p.stderr; rc=p.returncode
    except subprocess.TimeoutExpired: log='TIMEOUT'; rc='timeout'
    (d/'run.log').write_text(log)
    if kind(name)=='three':
        vo=num(log,'vout_dc'); m=dict(vout_dc=vo,dc_margin=None if vo is None else min(vo,vdd-vo))
        try: m.update(acmetrics(d/'ac_out.txt')); m['gain']=m.get('gain_ac')
        except Exception as e: m['ac_error']=str(e)
        diag=[l for l in log.splitlines() if re.search(r'\b(warning|error|fatal|singular|no convergence)\b',l,re.I)]
        return dict(circuit=name,vdd=vdd,temp=T,exit=rc,metrics=m,diag=diag[:6],diag_count=len(diag))
    m=dict(gain=num(log,'dc_gain_db'),psrr=num(log,'psrr'),cmrr=num(log,'cmrr'),slew_pos=num(log,'slew_pos'),slew_neg=num(log,'slew_neg'))
    vmax=re.search(r'^vout_max\s*=\s*([\d.eE+-]+)',log,re.M); vmin=re.search(r'^vout_min\s*=\s*([\d.eE+-]+)',log,re.M)
    m['swing']=float(vmax.group(1))-float(vmin.group(1)) if vmax and vmin else None
    try: m.update(acmetrics(d/'ac_out.txt'))
    except Exception as e: m['ac_error']=str(e)
    diag=[l for l in log.splitlines() if re.search(r'\b(warning|error|fatal|singular|no convergence)\b',l,re.I) and 'plot' not in l]
    return dict(circuit=name,vdd=vdd,temp=T,exit=rc,metrics=m,diag=diag[:6],diag_count=len(diag))
if __name__=='__main__':
    names=sys.argv[1:] or sorted(p.name for p in LB.iterdir())
    jobs=[];sel={}
    for n in names:
        row,tot,nok=select_row(n)
        sel[n]=dict(total_rows=tot,eligible=nok,chosen=None if row is None else {k:float(v) for k,v in row.items() if not k.startswith('param_')})
        if row is None: print('no eligible row',n); continue
        jobs+= [(n,v,T,row) for v,T in itertools.product(SUPPLY,TEMP)]
    with ThreadPoolExecutor(4) as ex: res=list(ex.map(job,jobs))
    OUT.parent.mkdir(exist_ok=True)
    (OUT.parent/'lb-results.json').write_text(json.dumps(dict(selection=sel,results=res,specs=SPECS),indent=1))
    for r in res: print(r['circuit'][-28:],r['vdd'],r['temp'],r['exit'],r['diag_count'],{k:(round(v,3) if isinstance(v,float) else v) for k,v in r['metrics'].items() if k in('gain','ugf','pm','swing')})
