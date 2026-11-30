#!/usr/bin/env python3
"""Work out what a fault did by comparing the two netlists, not by reading its label.

Everything the fault schematic shows -- which device, which terminal, which value --
comes from diffing the faulty file against the reference. The instance record is used
only to cross-check afterwards, in build_schematics.py.
"""
import re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent/'release-build'))
import draw

def sizes(dev):
    out={}
    for x in dev.raw.split():
        if '=' in x:
            k,v=x.split('=',1)
            if k.lower() in ('w','l','m'): out[k.lower()]=v.strip("'\"")
    if dev.value: out['value']=str(dev.value).strip("'\"")
    return out

def diff(ref_devs,bad_devs,ref_params=None,bad_params=None):
    """-> (marks, ghosts). marks[name.lower()] = {kind, pins{geom:(old,new)}, note}"""
    ref={d.name.lower():d for d in ref_devs}
    bad={d.name.lower():d for d in bad_devs}
    marks={}; ghosts=[]
    for k,r in ref.items():
        b=bad.get(k)
        if b is None:
            ghosts.append(r); marks[k]={'name':r.name,'kind':'removed','pins':{},'note':None}; continue
        # a terminal moved
        if [x.lower() for x in r.pins]!=[x.lower() for x in b.pins]:
            pm_ref=draw.pinmap(r); pm_bad=draw.pinmap(b)
            idx={}                      # geometric pin -> index in the SPICE card
            for g,(t,n) in pm_bad.items():
                for i,p in enumerate(b.pins):
                    if p==n and i not in idx.values(): idx[g]=i; break
            pins={}
            for g,i in idx.items():
                if i<len(r.pins) and r.pins[i].lower()!=b.pins[i].lower():
                    pins[g]=(r.pins[i],b.pins[i])
            moved=[i for i in range(min(len(r.pins),len(b.pins)))
                   if r.pins[i].lower()!=b.pins[i].lower()]
            swap=(len(moved)==2 and r.pins[moved[0]].lower()==b.pins[moved[1]].lower()
                  and r.pins[moved[1]].lower()==b.pins[moved[0]].lower())
            terms={g:pm_ref.get(g,('?',''))[0] for g in pins}
            tn=sorted(terms.values())
            # a moved terminal can land on a token that no other device mentions; in SPICE
            # that is a brand-new node with nothing else on it, so the terminal is dangling
            use={}
            for d in bad_devs:
                for q in d.pins: use[q.lower()]=use.get(q.lower(),0)+1
            dang=sorted({new for (old,new) in pins.values() if use.get(new.lower(),0)<2})
            note=('terminals swapped: '+' ↔ '.join(tn)
                  if swap else ', '.join(f'{terms[g]} moved from `{o}` to `{n}`'
                                         for g,(o,n) in sorted(pins.items())))
            marks[k]={'name':b.name,'kind':'swap' if swap else 'rewire','pins':pins,
                      'note':note,'terms':tn,'bulk_only':tn==['bulk'],'dangling':dang}
            continue
        # the device became a different kind of device
        if (r.model or '')!=(b.model or ''):
            marks[k]={'name':b.name,'kind':'type','pins':{},
                      'note':f'{tidy(r.model)} → {tidy(b.model)}'}
            continue
        # a number on the card changed
        sr,sb=sizes(r),sizes(b)
        ch=[f'{k2} {draw.plain(sr[k2])} → {draw.plain(sb[k2])}'
            for k2 in sorted(set(sr)|set(sb)) if sr.get(k2)!=sb.get(k2)]
        if ch: marks[k]={'name':b.name,'kind':'param','pins':{},'note':', '.join(ch)}
    # a change in the shared parameter file touches every device that uses the name
    if ref_params is not None and bad_params is not None:
        for name in sorted(set(ref_params)|set(bad_params)):
            a=(ref_params.get(name) or ('',None))[0]; c=(bad_params.get(name) or ('',None))[0]
            if a==c: continue
            tok=re.compile(r'\b'+re.escape(name)+r'\b')
            for k,b in bad.items():
                if tok.search(b.raw):
                    note=f'{name} {draw.plain(a)} → {draw.plain(c)}'
                    if k in marks: marks[k]['note']=(marks[k]['note'] or '')+'; '+note
                    else: marks[k]={'name':b.name,'kind':'param','pins':{},'note':note}
    return marks,ghosts

def tidy(model):
    m=(model or '').replace('sky130_fd_pr__','')
    return m.split('_01v8')[0] if '_01v8' in m else m
