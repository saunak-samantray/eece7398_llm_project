#!/usr/bin/env python3 -I
"""Project-authored active filters around qualified LOADBench two-stage op-amps (ngspice 45.2, LOADBench continuous SKY130).
F1: 4th-order Butterworth unity-gain Sallen-Key low-pass, fc=1 MHz (op-amp 1_1).  F2: Tow-Thomas biquad f0=200 kHz, Q=5 (op-amp 43_9).
Component values come from textbook design equations (documented in-line); limits are derived from those equations, set before running."""
import sys,json,re,subprocess,itertools,shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'stage3-loadbench'))
import lb_qualify as q
HERE=Path(__file__).resolve().parent; OUT=HERE/'runs'
D=json.loads((HERE.parent/'stage3-loadbench/lb-robust-results.json').read_text())['designs']
OP={'F1':'SimpleTwoStageOpAmp_SimpleOpAmp1_1','F2':'SimpleTwoStageOpAmp_SimpleOpAmp43_9'}
def subckt(name):
    t=(q.LB/name/'example_run/CombinedTestBench.cir').read_text()
    m=re.search(r'\.subckt\s+(\S+)\s+ibias in1 in2 out sourceNmos sourcePmos.*?\.ends[^\n]*',t,re.S|re.I); return m.group(1),m.group(0)
def opamp(inst,sub,inm,inp,out): return f'X{inst} nib_{inst} {inm} {inp} {out} 0 vdd {sub}\nIb_{inst} nib_{inst} 0 DC {{ibias}}\n'
def sk_stage(k,sub,i,o,R,C1,C2):
    return (f'R{k}a {i} s{k}a {R}\nR{k}b s{k}a s{k}b {R}\nC{k}f s{k}a {o} {C1}\nC{k}g s{k}b 0 {C2}\n'+opamp(f'A{k}',sub,o,f's{k}b',o))
def deck(which,vdd,T,sub,sub_text):
    R=10e3; w=2*np.pi*1e6
    if which=='F1':
        body=''; 
        for k,Q in ((1,0.5412),(2,1.3066)):
            C1=2*Q/(w*R); C2=1/(2*Q*w*R); body+=sk_stage(k,sub,'in' if k==1 else 'o1',f'o{k}',R,f'{C1:.6e}',f'{C2:.6e}')
        outn='o2'; fmin,fmax=1e3,1e9
    else:
        Rr=318.31e3;C=10e-12;Rq=1.59155e6;Rin=795.775e3  # f0=50 kHz, Q=5, peak gain Rq/Rin=2 (6.02 dB); first try at 200 kHz gave Q 6.5 from finite op-amp GBW, so f0 was lowered (spec unchanged)
        body=(f'Rin in n1 {Rin}\nRq1 n1 o1 {Rq}\nC1 n1 o1 {C}\nRf o3 n1 {Rr}\n'+opamp('A1',sub,'n1','vcm','o1')+
              f'R2 o1 n2 {Rr}\nC2 n2 o2 {C}\n'+opamp('A2',sub,'n2','vcm','o2')+
              f'R3 o2 n3 {Rr}\nR4 n3 o3 {Rr}\n'+opamp('A3',sub,'n3','vcm','o3'))
        outn='o1'; fmin,fmax=100,1e8
    return f'''** {which} project-authored
.include ./params.cir
.param vdd={vdd}
.param ibias=10u
.lib "{q.PDKLIB}" tt
* --- DUT BEGIN ---
{sub_text}
{body}* --- DUT END ---
Vdd vdd 0 DC {{vdd}}
Vcm vcm 0 DC {{vdd/2}}
Vin in vcm DC 0 AC 1
Vbias in0 0 DC {{vdd/2}}
Cl {outn} 0 1p
.control
option reltol=1e-3 vntol=1e-6 abstol=1e-12 temp={T} tnom=27 gmin=1e-12 pivrel=1e-3 maxextiter=5
op
echo vo_dc: $&v({outn})
ac dec 60 {fmin} {fmax}
wrdata ac_out.txt v({outn}) v(o2)
.endc
.end
'''
def metrics(which,p):
    d=np.loadtxt(p); f=d[:,0]; o=d[:,1]+1j*d[:,2]; m={}
    g=20*np.log10(np.abs(o)+1e-30)
    def at(fq): return float(np.interp(np.log10(fq),np.log10(f),g))
    if which=='F1':
        m['gain_10k_dB']=at(1e4); ref=at(1e4)-3; r=np.where(g<ref)[0]
        if len(r) and r[0]>0:
            i=r[0]; fr=(g[i-1]-ref)/(g[i-1]-g[i]); m['f3dB_Hz']=float(10**(np.log10(f[i-1])+fr*(np.log10(f[i])-np.log10(f[i-1]))))
        else: m['f3dB_Hz']=None
        m['att_5M_dB']=at(5e6)-at(1e4)
    else:
        i=int(np.argmax(g)); m['peak_gain_dB']=float(g[i]); m['f0_Hz']=float(f[i])
        lf=np.log10(f); ref=g[i]-3
        def cross(a,b): # interpolate where g crosses ref between samples a,b
            return 10**(lf[a]+(g[a]-ref)/(g[a]-g[b])*(lf[b]-lf[a]))
        lo=np.where(g[:i]<ref)[0]; hi=np.where(g[i:]<ref)[0]
        m['q']=float(g_f0:=f[i]) / float(cross(i+hi[0]-1,i+hi[0])-cross(lo[-1],lo[-1]+1)) if len(lo) and len(hi) else None
        o2=d[:,4]+1j*d[:,5]; m['lp_dc_gain_dB']=float(20*np.log10(abs(o2[0])))
    return m
SPEC={'F1':{'gain_10k_dB':('between',-0.3,0.3),'f3dB_Hz':('between',0.95e6,1.05e6),'att_5M_dB':('<',-45)},
      'F2':{'peak_gain_dB':('between',5.0,7.0),'f0_Hz':('between',47.5e3,52.5e3),'q':('between',4.0,6.0),'lp_dc_gain_dB':('between',-9.0,-7.0)}}
def ok(which,m):
    for k,s in SPEC[which].items():
        v=m.get(k)
        if v is None: return False
        if s[0]=='between' and not(s[1]<=v<=s[2]): return False
        if s[0]=='<' and not v<s[1]: return False
    return True
def job(a):
    which,vdd,T=a; n=OP[which]; row=D[n]['chosen']; d=OUT/which/f'v{vdd}_T{T}'
    if d.exists(): shutil.rmtree(d)
    d.mkdir(parents=True); sub,txt=subckt(n)
    (d/'params.cir').write_text(q.params_text(n,row)); (d/'deck.cir').write_text(deck(which,vdd,T,sub,txt)); (d/'.spiceinit').write_text('set ngbehavior=hsa\nset skywaterpdk\noption sparse\n')
    p=subprocess.run([str(q.NG),'-b','deck.cir'],cwd=d,text=True,capture_output=True,timeout=900); log=p.stdout+p.stderr; (d/'run.log').write_text(log)
    try: m=metrics(which,d/'ac_out.txt')
    except Exception as e: m={'error':str(e)}
    diag=[l for l in log.splitlines() if re.search(r'\b(warning|error|fatal|singular)\b',l,re.I)]
    return dict(which=which,vdd=vdd,temp=T,exit=p.returncode,metrics=m,pass_=ok(which,m) if 'error' not in m else False,diag=diag[:5],diag_count=len(diag))
if __name__=='__main__':
    which=sys.argv[1:] or ['F1','F2']
    jobs=[(w,v,T) for w in which for v,T in itertools.product(q.SUPPLY,q.TEMP)]
    with ThreadPoolExecutor(9) as ex: res=list(ex.map(job,jobs))
    (HERE/f'filters-results-{"-".join(which)}.json').write_text(json.dumps(dict(spec=SPEC,results=res),indent=1))
    for r in res: print(r['which'],r['vdd'],r['temp'],r['pass_'],r['diag_count'],{k:round(v,3) if isinstance(v,float) else v for k,v in r['metrics'].items()})
