#!/usr/bin/env python3
"""Response plots built ONLY from simulation output already on disk.

Nothing here runs a simulator. AC curves come from the `ac_out.txt` each evaluator run left
beside its raw files; DC-only circuits have no sweep, so their metrics are drawn against their
limits as bars instead, and the caption says so.
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

REF_GREY='#6b6b6b'; FAULT_RED='#d62728'; LIMIT='#2ca02c'

def read_ac(p):
    """ac_out.txt: freq, |gain| (linear), phase (deg). Returns (f, dB, phase) or None."""
    p=Path(p)
    if not p.exists(): return None
    rows=[]
    for ln in p.read_text().splitlines():
        t=ln.split()
        if len(t)<3: continue
        try: rows.append((float(t[0]),float(t[1]),float(t[2])))
        except ValueError: continue
    if len(rows)<5: return None
    a=np.array(rows)
    # Zero magnitude is the simulator underflowing, not a -600 dB measurement. Plotting it as a
    # number puts a cliff in the figure and squashes the decade that actually matters.
    mag=np.where(a[:,1]>0,a[:,1],np.nan)
    return a[:,0],20*np.log10(mag),a[:,2]

def _limit_lines(ax,spec,key,unit_scale=1.0):
    s=spec.get(key)
    if not s: return
    for v,lab in (((s.get('limit'),'limit') if s['op'] in ('>','<') else (None,None)),
                  ((s.get('lo'),'lo') if s['op']=='between' else (None,None)),
                  ((s.get('hi'),'hi') if s['op']=='between' else (None,None))):
        if v is None: continue
        ax.axhline(v*unit_scale,color=LIMIT,ls='--',lw=1.2,alpha=0.9)
        ax.annotate(f'{key} {lab} {v:.4g}',xy=(0.01,v*unit_scale),xycoords=('axes fraction','data'),
                    fontsize=7,color=LIMIT,va='bottom')

def ac_figure(out,ref,fault=None,spec=None,title='',sub='',metrics=None,ref_metrics=None):
    """Bode magnitude + phase. `ref`/`fault` are (f,dB,phase) tuples; fault may be None."""
    spec=spec or {}
    fig,(a1,a2)=plt.subplots(2,1,figsize=(7.6,5.6),sharex=True,
                             gridspec_kw=dict(height_ratios=[2,1],hspace=0.08))
    f,db,ph=ref
    a1.semilogx(f,db,color=REF_GREY,lw=1.8,label='reference')
    a2.semilogx(f,ph,color=REF_GREY,lw=1.5)
    if fault is not None:
        f2,db2,ph2=fault
        a1.semilogx(f2,db2,color=FAULT_RED,lw=1.8,label='faulty')
        a2.semilogx(f2,ph2,color=FAULT_RED,lw=1.5)
    a1.axhline(0,color='#bbbbbb',lw=0.8)
    if 'gain_dB' in spec: _limit_lines(a1,spec,'gain_dB')
    # Frame the useful band: from the low-frequency gain down to -60 dB. Below that the output
    # is in the noise and the phase it reports is meaningless, so both axes are masked there.
    curves=[c for c in (ref,fault) if c is not None]
    tops=[np.nanmax(c[1]) for c in curves if np.isfinite(c[1]).any()]
    top=(max(tops) if tops else 60)+10
    a1.set_ylim(-60,max(top,20))
    for c,ax_ in ((ref,a2),(fault,a2)):
        pass
    ph_vals=[]
    for c in curves:
        m=np.isfinite(c[1])&(c[1]>-60)
        if m.any(): ph_vals.append(c[2][m])
    if ph_vals:
        allp=np.concatenate(ph_vals)
        lo,hi=np.nanmin(allp),np.nanmax(allp)
        pad=max(10,(hi-lo)*0.1)
        a2.set_ylim(lo-pad,hi+pad)
    fmask=[c[0][np.isfinite(c[1])&(c[1]>-60)] for c in curves]
    fmask=[x for x in fmask if len(x)]
    if fmask:
        a1.set_xlim(min(x.min() for x in fmask),max(x.max() for x in fmask)*3)
    a1.set_ylabel('magnitude (dB)'); a2.set_ylabel('phase (deg)'); a2.set_xlabel('frequency (Hz)')
    a1.grid(True,which='both',alpha=0.25); a2.grid(True,which='both',alpha=0.25)
    a1.legend(loc='lower left',fontsize=8,framealpha=0.9)
    a1.set_title(title,fontsize=10)
    if sub: fig.text(0.012,0.012,sub,fontsize=7.5,color='#444444',va='bottom')
    fig.subplots_adjust(top=0.92,bottom=0.14,left=0.1,right=0.98)
    Path(out).parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out,dpi=130); plt.close(fig)

def metric_bars(out,spec,metrics,ref_metrics=None,title='',sub='',failing=()):
    """For circuits with no AC sweep: each metric against its own limit, normalised so one
    chart can show quantities with different units. 1.0 is the limit."""
    keys=[k for k in spec if (metrics or {}).get(k) is not None or (ref_metrics or {}).get(k) is not None]
    if not keys: return False
    fig,ax=plt.subplots(figsize=(7.6,0.72*len(keys)+2.2))
    y=np.arange(len(keys)); h=0.36
    def norm(v,s):
        if v is None: return None
        if s['op']=='between':
            lo,hi=s['lo'],s['hi']; mid=(lo+hi)/2
            return (v-mid)/((hi-lo)/2) if hi>lo else 0.0   # 0 = centre, +-1 = the band edges
        lim=s['limit']
        return v/lim if lim else 0.0
    for i,k in enumerate(keys):
        s=spec[k]
        rv=norm((ref_metrics or {}).get(k),s); fv=norm((metrics or {}).get(k),s)
        if rv is not None: ax.barh(y[i]+h/2,rv,height=h,color=REF_GREY,label='reference' if i==0 else None)
        if fv is not None:
            ax.barh(y[i]-h/2,fv,height=h,color=FAULT_RED if k in failing else '#9ecae1',
                    label='faulty' if i==0 else None)
    between=any(spec[k]['op']=='between' for k in keys)
    if between:
        ax.axvline(1,color=LIMIT,ls='--',lw=1.2); ax.axvline(-1,color=LIMIT,ls='--',lw=1.2)
        ax.axvline(0,color='#cccccc',lw=0.8)
        ax.set_xlabel('position in the allowed band  (0 = centre, ±1 = band edge)')
    else:
        ax.axvline(1,color=LIMIT,ls='--',lw=1.4)
        ax.set_xlabel('value / limit  (1.0 = the limit)')
    lab=[]
    for k in keys:
        s=spec[k]
        lab.append(f"{k}\n{s['op']} "+(f"{s['lo']:.3g}..{s['hi']:.3g}" if s['op']=='between' else f"{s['limit']:.4g}"))
    ax.set_yticks(y); ax.set_yticklabels(lab,fontsize=8)
    ax.grid(True,axis='x',alpha=0.25); ax.set_title(title,fontsize=10)
    ax.legend(loc='lower right',fontsize=8)
    if sub: fig.text(0.012,0.012,sub,fontsize=7.5,color='#444444',va='bottom')
    fig.subplots_adjust(left=0.26,top=0.9,bottom=0.2,right=0.98)
    Path(out).parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out,dpi=130); plt.close(fig)
    return True

def grid_map(out,grid,title=''):
    """Which of the nine supply/temperature points the fault actually fails at."""
    if not grid: return False
    conds=sorted(grid['conditions'])
    # keys are "<supply>_<temperature>", e.g. "1.62_-40"; the temperature may be negative
    parsed={c:c.rsplit('_',1) for c in conds}
    sup=sorted({v[0] for v in parsed.values()},key=float)
    tmp=sorted({v[1] for v in parsed.values()},key=float)
    M=np.full((len(sup),len(tmp)),np.nan)
    dead=[]   # points that did not simulate at all
    for i,s in enumerate(sup):
        for j,t in enumerate(tmp):
            v=grid['conditions'].get(f'{s}_{t}')
            # A point that did not simulate has failing=None, not an empty list: there is no
            # spec count to draw. Leaving it blank would read as "no data" when in fact it is
            # the worst outcome there is, so mark it and say so in the caption.
            if v is not None and v.get('failing') is not None:
                M[i,j]=len(v['failing'])
            elif v is not None:
                dead.append((i,j))
    fig,ax=plt.subplots(figsize=(4.6,3.0))
    im=ax.imshow(M,cmap='Reds',vmin=0,vmax=max(1,np.nanmax(M)))
    ax.set_xticks(range(len(tmp))); ax.set_xticklabels([f'{t} C' for t in tmp],fontsize=8)
    ax.set_yticks(range(len(sup))); ax.set_yticklabels([s+' V' for s in sup],fontsize=8)
    for i in range(len(sup)):
        for j in range(len(tmp)):
            if not np.isnan(M[i,j]):
                ax.text(j,i,int(M[i,j]),ha='center',va='center',fontsize=10,
                        color='white' if M[i,j]>np.nanmax(M)/2 else '#333333')
    for i,j in dead:
        ax.text(j,i,'x',ha='center',va='center',fontsize=12,color='#111111')
    if dead: title=(title+'  (x = did not simulate)').strip()
    ax.set_title(title,fontsize=9.5)
    fig.colorbar(im,ax=ax,shrink=0.85,label='specs failing')
    fig.tight_layout()
    Path(out).parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out,dpi=130); plt.close(fig)
    return True
