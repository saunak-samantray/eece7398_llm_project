#!/usr/bin/env python3
"""Read a finished schematic back and prove it is the netlist.

The drawing is only trustworthy if something independent of the author's placement
checks it. This does that:

  1. the drawn devices are exactly the netlist's devices, each drawn once
  2. every drawn pin carries the net the netlist gives that terminal
  3. every net is electrically whole in the picture -- each group of pins that the
     drawn wires join must carry the net's name, or be a rail, because a reader can
     only join two separate groups if both are labelled
"""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent/'release-build'))
import draw

class UF:
    def __init__(self): self.p={}
    def find(self,x):
        self.p.setdefault(x,x)
        while self.p[x]!=x: self.p[x]=self.p[self.p[x]]; x=self.p[x]
        return x
    def union(self,a,b): self.p[self.find(a)]=self.find(b)

def check(devs,report,ghosts=()):
    fail=[]
    want={d.name.lower():d for d in devs}
    ghost=set(report.get('ghosts',()))
    got={k:v for k,v in report['devices'].items() if k not in ghost}
    if set(got)!=set(want):
        for m in sorted(set(want)-set(got)): fail.append(f'device {m} is in the netlist but not drawn')
        for m in sorted(set(got)-set(want)): fail.append(f'device {m} is drawn but not in the netlist')
    for k in sorted(set(got)&set(want)):
        kind,pins=got[k]
        if [p.lower() for p in pins]!=[p.lower() for p in want[k].pins]:
            fail.append(f'{k}: drawn on {pins}, netlist says {want[k].pins}')

    # pin nets, straight from the netlist's own terminal order
    for p in report['pins']:
        if p['dev'] in ghost: continue
        d=want.get(p['dev'])
        if d is None: continue
        pm=draw.pinmap(d)
        real=dict((t,n) for t,n in pm.values())
        if p['term'] in real and real[p['term']].lower()!=p['net'].lower():
            fail.append(f"{p['dev']}.{p['term']}: drawn as {p['net']}, netlist says {real[p['term']]}")

    # connectivity
    uf=UF()
    for a,b in report['edges']: uf.union(tuple(a),tuple(b))
    rails={(report['rails'][0] or '').lower(),(report['rails'][1] or '').lower()}|draw.GROUND|draw.SUPPLY
    bynet={}
    for p in report['pins']:
        if p['dev'] in ghost: continue
        bynet.setdefault(p['net'].lower(),[]).append(p)
    for net,pins in sorted(bynet.items()):
        if len(pins)<2 or net in rails: continue
        groups={}
        for p in pins: groups.setdefault(uf.find((p['dev'],p['pin'])),[]).append(p)
        if len(groups)==1: continue
        for g,ps in groups.items():
            if not any(x['label'] for x in ps):
                who=', '.join(f"{x['dev']}.{x['term']}" for x in ps)
                fail.append(f'net {net}: {who} is drawn joined to nothing and carries no name')
    return fail
