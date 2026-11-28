#!/usr/bin/env python3 -I
"""B1: self-biased beta-multiplier current reference with resistor kick startup and two mirrored outputs (1x, 2x).
Project-authored from the classic topology (Razavi/Baker/Gray-Meyer). Pinned SKY130 (open_pdks 54435919), ngspice 45.2.
Specs fixed before the 9-point run: Iout1 in [5,20] uA at every point; Iout2/Iout1 in [1.8,2.2]; line sensitivity
Iout1(1.98)/Iout1(1.62) < 1.15 at each temperature; startup from 0 V reaches >0.9x the DC value within 20 us."""
import sys,json,re,subprocess,itertools,shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R_=next(d for d in Path(__file__).resolve().parents if (d/'dataset-build').is_dir())
NG=R_/'tools/ngspice-45.2/bin/ngspice'; LIB=R_/'tools/pdk-sganalog-54435919/sky130A/libs.tech/ngspice/sky130.lib.spice'
HERE=Path(__file__).resolve().parent; OUT=HERE/'runs_bm'
def deck(vdd,T,Rl,tran=False):
    nseg=max(1,round(Rl))
    res=''.join(f'XR{i} {"sR" if i==0 else f"r{i}"} {"r%d"%(i+1) if i<nseg-1 else "0"} 0 sky130_fd_pr__res_high_po_1p41 w=1.41 l=7.8\n' for i in range(nseg))
    src=f'Vdd vdd 0 PULSE(0 {vdd} 0 1u 1u 1)\n' if tran else f'Vdd vdd 0 DC {vdd}\n'
    ctl=('tran 0.1u 40u\nwrdata tr.txt i(vl1)\n' if tran else 'op\nprint i(vl1) i(vl2) i(vdd)\n')
    return f'''** B1 beta-multiplier reference
.lib "{LIB}" tt
{src}
* --- DUT BEGIN ---
XM1 vbn vbn 0 0 sky130_fd_pr__nfet_01v8 w=8 l=1 m=1
XM2 vbp vbn sR 0 sky130_fd_pr__nfet_01v8 w=8 l=1 m=4
{res}XM3 vbp vbp vdd vdd sky130_fd_pr__pfet_01v8 w=16 l=1 m=1
XM4 vbn vbp vdd vdd sky130_fd_pr__pfet_01v8 w=16 l=1 m=1
XMo1 o1 vbp vdd vdd sky130_fd_pr__pfet_01v8 w=16 l=1 m=1
XMo2 o2 vbp vdd vdd sky130_fd_pr__pfet_01v8 w=16 l=1 m=2
Rkick vdd vbn 3Meg
* --- DUT END ---
Vl1 o1 0 DC 0.6
Vl2 o2 0 DC 0.6
.options temp={T} tnom=27
.control
{ctl}.endc
.end
'''
def run(vdd,T,Rl,tran=False,tag='x'):
    d=OUT/f'{tag}_v{vdd}_T{T}'; d.mkdir(parents=True,exist_ok=True)
    (d/'deck.cir').write_text(deck(vdd,T,Rl,tran)); (d/'.spiceinit').write_text('set ngbehavior=hsa\nset skywaterpdk\noption sparse\n')
    p=subprocess.run([str(NG),'-b','deck.cir'],cwd=d,text=True,capture_output=True,timeout=900); log=p.stdout+p.stderr; (d/'run.log').write_text(log)
    diag=[l for l in log.splitlines() if re.search(r'\b(warning|error|fatal|singular)\b',l,re.I) and 'm=xx' not in l]
    return log,d,diag
if __name__=='__main__':
    if sys.argv[1]=='tune':
        for Rl in (3,5,8,12,20):
            log,d,_=run(1.8,27,Rl,tag=f'tune{Rl}'); m=re.findall(r'i\((vl\d|vdd)\)\s*=\s*([-+\d.eE]+)',log); print(Rl,m)
    if sys.argv[1]=='qualify':
        import numpy as np
        pts=list(itertools.product((1.62,1.8,1.98),(-40,27,125))); res={}
        def one(a):
            v,T=a; log,d,diag=run(v,T,3,tag='q')
            m=dict(re.findall(r'i\((vl\d|vdd)\)\s*=\s*([-+\d.eE]+)',log)); i1=-float(m['vl1']) if 'vl1' in m else None
            # sign: current flows out of source into Vl (positive through vl = into + terminal)
            i1=float(m['vl1']) if 'vl1' in m else None; i2=float(m['vl2']) if 'vl2' in m else None
            log2,d2,diag2=run(v,T,3,tran=True,tag='t'); st=None
            try:
                tr=np.loadtxt(d2/'tr.txt'); t=tr[:,0]; y=tr[:,1]; fin=y[-1]; ok=np.where(y>0.9*fin)[0]; st=dict(final=float(fin),t90_us=float(t[ok[0]]*1e6) if len(ok) else None)
            except Exception as e: st=dict(error=str(e))
            return a,dict(i1=i1,i2=i2,startup=st,diag=diag[:3],diag_count=len(diag))
        with ThreadPoolExecutor(9) as ex: out=list(ex.map(one,pts))
        res={f'{a[0]}_{a[1]}':r for a,r in out}; fails=[]
        for (v,T),r in zip(pts,[r for _,r in out]):
            i1,i2=r['i1'],r['i2']
            if i1 is None or not(5e-6<=abs(i1)<=20e-6): fails.append((v,T,'i1 range',i1))
            if i1 and i2 and not(1.8<=i2/i1<=2.2): fails.append((v,T,'ratio',i2/i1))
            s=r['startup']
            if 'error' in s or s['t90_us'] is None or s['t90_us']>20 or abs(abs(s['final'])-abs(i1))>0.1*abs(i1): fails.append((v,T,'startup',s))
        for T in (-40,27,125):
            a=res[f'1.98_{T}']['i1'];b=res[f'1.62_{T}']['i1']
            if not(abs(a)/abs(b)<1.15): fails.append((T,'line',abs(a)/abs(b)))
        (HERE/'bias-bm-results.json').write_text(json.dumps(dict(results=res,fails=fails),indent=1,default=str))
        for k,r in res.items(): print(k,{a:(round(b*1e6,3) if a in('i1','i2') else b) for a,b in r.items() if a in('i1','i2','startup','diag_count')})
        print('FAILS',fails)
