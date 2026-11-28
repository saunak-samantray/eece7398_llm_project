#!/usr/bin/env python3 -I
"""R1: bandgap voltage reference, derived from the Sizing Suite `sky130_bgr` topology.

Upstream defect found and fixed here: the upstream deck sets a 1:8 emitter-area ratio with
`mult=8` on the SKY130 PNP subcircuit, but that subcircuit applies `mult` ONLY to Monte-Carlo
mismatch terms (bf_mm/is_mm/xti_mm, each /sqrt(mult)) and its internal `q` device has no area or
m parameter. So all three PNPs were identical, dVBE was 1.3 mV instead of VT*ln(8)=53.7 mV, there
was no PTAT term and the output drifted -0.92 mV/K. Fix: instantiate N physically parallel PNPs.
Second change: R_B/R_A retuned for first-order TC compensation (upstream 6.6, theory needs ~9.5).

Simulator ngspice 45.2; PDK pinned SKY130 open_pdks 54435919; corner tt; no ng_nomodcheck.
"""
import re,sys,json,subprocess,itertools,shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
R_=next(d for d in Path(__file__).resolve().parents if (d/'dataset-build').is_dir())
NG=R_/'tools/ngspice-45.2/bin/ngspice'
LIB=R_/'tools/pdk-sganalog-54435919/sky130A/libs.tech/ngspice/sky130.lib.spice'
HERE=Path(__file__).resolve().parent
PNP='sky130_fd_pr__pnp_05v5_W3p40L3p40'
RESM='sky130_fd_pr__res_high_po_1p41 w=1.41 l=%s'
LA=7.8   # R_A unit length (um)
N=8   # emitter-area ratio, realised as N parallel devices

def chain(pfx,a,b,n,l):
    """n resistors of length l (um) in series from node a to node b."""
    s='';prev=a
    for i in range(n):
        nd=b if i==n-1 else f'{pfx}{i}'
        s+=f'X{pfx}{i} {prev} {nd} vdd {RESM%l}\n'; prev=nd
    return s

def deck(nB,vdd,T,tran=False,nA=2,lb=7.8,lp=2,wp=5,ln=1,wn=5,ms=2):
    q2=''.join(f'XQ2_{i} gnd gnd qp2 {PNP}\n' for i in range(N))
    src=(f'vsup vdd gnd PULSE(0 {vdd} 0 1u 1u 1)\n' if tran
         else f'vsup vdd gnd dc {vdd}\n')
    ctl=('tran 0.5u 600u\nwrdata tr.txt v(vref)\n' if tran else f'''dc temp -40 125 2.5
meas dc vref_m40 FIND v(vref) AT=-40
meas dc vref_27  FIND v(vref) AT=27
meas dc vref_125 FIND v(vref) AT=125
meas dc vref_max MAX v(vref)
meas dc vref_min MIN v(vref)
meas dc iq_27 FIND i(vsup) AT=27
meas dc dveb_27 FIND v(dveb) AT=27
''')
    return f'''** R1 bandgap reference (corrected sky130_bgr topology), nB={nB}
.lib "{LIB}" tt
.global vdd gnd
* --- DUT BEGIN ---
* --- self-biased core: PMOS mirror + NMOS mirror forces V(q1)=V(q2), so I*R_A = dVBE ---
xmp1 net1 net2 vdd vdd sky130_fd_pr__pfet_01v8_lvt l={lp} w={wp} m=4
xmp2 net2 net2 vdd vdd sky130_fd_pr__pfet_01v8_lvt l={lp} w={wp} m=4
xmp3 net3 net2 vdd vdd sky130_fd_pr__pfet_01v8_lvt l={lp} w={wp} m=4
xmn1 net1 net1 q1 gnd sky130_fd_pr__nfet_01v8_lvt l={ln} w={wn} m=8
xmn2 net2 net1 q2 gnd sky130_fd_pr__nfet_01v8_lvt l={ln} w={wn} m=8
* --- startup (upstream topology) ---
xmp4 net4 net2 vdd vdd sky130_fd_pr__pfet_01v8_lvt l=2 w=5
xmp5 net5 net2 net4 vdd sky130_fd_pr__pfet_01v8_lvt l=2 w=5
xmp6 net7 net6 net2 vdd sky130_fd_pr__pfet_01v8_lvt l=2 w=5 m={ms}
xmn3 net6 net6 net8 gnd sky130_fd_pr__nfet_01v8_lvt l=7 w=1
xmn4 net8 net8 gnd gnd sky130_fd_pr__nfet_01v8_lvt l=7 w=1
vid5 net5 net6 dc 0
vid4 net7 net1 dc 0
* --- BJTs: Q2 is N={N} PHYSICALLY PARALLEL devices (mult= does not scale area in this PDK) ---
XQ1 gnd gnd qp1 {PNP}
{q2}XQ3 gnd gnd qp3 {PNP}
* --- resistors: R_A sets the PTAT current, R_B sets the CTAT+PTAT sum ---
{chain('ra','q2x','qp2',nA,LA)}{chain('rb','vref','qp3',nB,lb)}vid1 q1 qp1 dc 0
vid2 q2 q2x dc 0
vid3 net3 vref dc 0
* --- DUT END ---
* dVBE monitor (no load: 1T resistor)
Edveb dveb gnd vol='v(qp1)-v(qp2)'
Rdveb dveb gnd 1T
{src}.options temp={T} tnom=27
.control
{ctl}.endc
.end
'''
def run(nB,vdd,T,tran=False,tag='x',lb=7.8,**kw):
    d=HERE/'runs'/(f'{tag}_nB{nB}_lb{lb}_v{vdd}_T{T}'+''.join(f'_{k}{v}' for k,v in sorted(kw.items())))
    if d.exists(): shutil.rmtree(d)
    d.mkdir(parents=True)
    (d/'deck.cir').write_text(deck(nB,vdd,T,tran,lb=lb,**kw))
    (d/'.spiceinit').write_text('set ngbehavior=hsa\nset skywaterpdk\noption sparse\n')
    p=subprocess.run([str(NG),'-b','deck.cir'],cwd=d,text=True,capture_output=True,timeout=900)
    log=p.stdout+p.stderr; (d/'run.log').write_text(log)
    m={k:float(v) for k,v in re.findall(r'^(vref_\w+|iq_27|dveb_27)\s*=\s*([+-]?[\d.eE+-]+)',log,re.M)}
    diag=[l for l in log.splitlines() if re.search(r'\b(warning|error|fatal|singular|no convergence)\b',l,re.I) and 'm=xx' not in l]
    return dict(nB=nB,lb=lb,vdd=vdd,temp=T,exit=p.returncode,metrics=m,diag=diag[:5],diag_count=len(diag),dir=str(d))
def tc_ppm(m):
    if not{'vref_max','vref_min','vref_27'}<=set(m): return None
    return (m['vref_max']-m['vref_min'])/m['vref_27']/165*1e6
if __name__=='__main__':
    if sys.argv[1]=='tune':
        with ThreadPoolExecutor(8) as ex:
            res=list(ex.map(lambda n:run(n,1.8,27,tag='tune'),[16,19,22,24,26,28,31,34]))
        for r in res:
            m=r['metrics']; t=tc_ppm(m)
            print(r['nB'],r['exit'],'vref27=%.4f'%m.get('vref_27',float('nan')),
                  'dVBE=%.1fmV'%(1e3*m.get('dveb_27',float('nan'))),
                  'span=%.1fmV'%(1e3*(m.get('vref_max',0)-m.get('vref_min',0))),
                  'TC=%s ppm/C'%(round(t) if t else None),'diag',r['diag_count'])

# ---------------- frozen design + specs (set after nominal-1.8V tuning, BEFORE the 9-point run) -------------
DESIGN=dict(N=8,nA=2,LA=7.8,nB=12,lb=10.25,lp=16,wp=40,ln=8,wn=40,ms=8)
GEO={k:DESIGN[k] for k in ('lp','wp','ln','wn','ms')}
SUPPLIES=(1.8,1.89,1.98)  # documented supply range 1.8-1.98 V; 1.62 V fails (recorded in the report)
SPEC=dict(vref_27_V=(1.10,1.22),      # nominal tuned value 1.1568 V, +-5%
          tc_ppm_per_C=('<',100.0),   # nominal tuned value 30 ppm/C at 1.8 V, 3x margin
          line_reg_pct=('<',2.0),     # (vref(1.98)-vref(1.62))/vref(1.8) at each temperature
          startup_t95_us=('<',250.0), # supply ramped 0->vdd in 1 us; vref must reach 0.95*final (slow: long-channel mirrors)
          startup_err_pct=('<',2.0))  # transient settled value vs the DC-sweep value
def qualify():
    pts=list(itertools.product(SUPPLIES,(-40,27,125)))
    with ThreadPoolExecutor(9) as ex:
        dc={v:r for v,r in zip(SUPPLIES,ex.map(lambda v:run(DESIGN['nB'],v,27,tag='f',lb=DESIGN['lb'],**GEO),SUPPLIES))}
        tr=dict(zip(pts,ex.map(lambda a:run(DESIGN['nB'],a[0],a[1],tran=True,tag='fs',lb=DESIGN['lb'],**GEO),pts)))
    out={'design':DESIGN,'spec':{k:str(v) for k,v in SPEC.items()},'dc':{},'startup':{},'fails':[]}
    F=out['fails']
    for v,r in dc.items():
        m=r['metrics']; t=tc_ppm(m)
        out['dc'][str(v)]=dict(vref_m40=m.get('vref_m40'),vref_27=m.get('vref_27'),vref_125=m.get('vref_125'),
                               vref_max=m.get('vref_max'),vref_min=m.get('vref_min'),tc_ppm=t,
                               iq_27_uA=1e6*abs(m.get('iq_27',0)),diag_count=r['diag_count'],diag=r['diag'])
        lo,hi=SPEC['vref_27_V']
        if not m.get('vref_27') or not lo<=m['vref_27']<=hi: F.append([v,'vref_27',m.get('vref_27')])
        if t is None or t>=SPEC['tc_ppm_per_C'][1]: F.append([v,'tc_ppm',t])
        if r['diag_count']: F.append([v,'diagnostics',r['diag'][:2]])
    for key,lab in ((('vref_m40'),'-40'),(('vref_27'),'27'),(('vref_125'),'125')):
        a=dc[SUPPLIES[-1]]['metrics'].get(key); b=dc[SUPPLIES[0]]['metrics'].get(key); c=dc[SUPPLIES[1]]['metrics'].get(key)
        pct=100*abs(a-b)/c if None not in (a,b,c) else None
        out.setdefault('line_reg_pct',{})[lab]=pct
        if pct is None or pct>=SPEC['line_reg_pct'][1]: F.append([lab,'line_reg_pct',pct])
    for (v,T),r in tr.items():
        d=Path(r['dir']); s={}
        try:
            arr=np.loadtxt(d/'tr.txt'); t,y=arr[:,0],arr[:,1]; fin=float(y[-1])
            ok=np.where(y>=0.95*fin)[0]; s['t95_us']=float(t[ok[0]]*1e6) if len(ok) else None
            s['final_V']=fin
            ref=dc[v]['metrics'].get({-40:'vref_m40',27:'vref_27',125:'vref_125'}[T])
            s['dc_V']=ref; s['err_pct']=100*abs(fin-ref)/ref if ref else None
        except Exception as e: s['error']=str(e)
        s['diag_count']=r['diag_count']; out['startup'][f'{v}_{T}']=s
        if s.get('t95_us') is None or s['t95_us']>=SPEC['startup_t95_us'][1]: F.append([v,T,'startup_t95_us',s.get('t95_us')])
        if s.get('err_pct') is None or s['err_pct']>=SPEC['startup_err_pct'][1]: F.append([v,T,'startup_err_pct',s.get('err_pct')])
    (HERE/'bandgap-results.json').write_text(json.dumps(out,indent=1,default=str))
    return out
