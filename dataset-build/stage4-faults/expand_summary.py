#!/usr/bin/env python3
"""Summarise the expanded cohort: what was built, what was rejected and why, and how the
operator mix now compares with the original 153 instances."""
import json,glob,collections,sys,re
from pathlib import Path
HERE=Path(__file__).resolve().parent

def walk(p):
    if 'parts' in p:
        for q in p['parts']: yield from walk(q)
    else: yield p

def old_kind(t,nl):
    if '<->' in t and 'ports' not in t: return 'swap two terminals'
    if re.search(r'(nfet|pfet)->(nfet|pfet)',t): return 'swap transistor type'
    if nl.lstrip().startswith('* removed'): return 'delete a device'
    if '->' in t: return 'move one terminal'
    return 'change a number'

def main():
    new=collections.Counter(); rej=collections.Counter(); rejwhy=collections.Counter()
    percirc=collections.Counter(); fails=collections.Counter(); diff=collections.Counter()
    grid=collections.Counter(); cand=collections.Counter()
    for f in sorted(glob.glob(str(HERE/'instances/*/expanded-instances.json'))):
        cid=f.split('/')[-2]
        for i in json.load(open(f))['instances']:
            m=i['generation_method']; cand[m]+=1
            if i['status']=='retained':
                new[m]+=1; percirc[cid]+=1
                for s in i['failing_specs']: fails[s]+=1
                n=len(i['failing_specs'])
                g=(i.get('metrics_nominal') or {}).get('gain_dB')
                diff['easy' if (g is not None and g<0) or n>=4 else 'hard' if n<=1 else 'medium']+=1
                cf=i.get('conditions_failing')
                if cf is not None: grid[cf]+=1
            else:
                rej[m]+=1; rejwhy[(m,i.get('reason','?').split(':')[0][:46])]+=1
    old=collections.Counter()
    for f in sorted(glob.glob(str(HERE/'instances/*/*instances.json'))):
        if 'expanded' in f: continue
        for i in json.load(open(f)).get('instances',[]):
            if i.get('status')!='retained': continue
            for p in walk(i['patch']): old[old_kind(p.get('target',''),p.get('new_line',''))]+=1
    N=sum(new.values()); O=sum(old.values())
    print(f'EXPANDED COHORT: {N} instances retained from {sum(cand.values())} candidates\n')
    print('by operator')
    for m,v in new.most_common():
        print(f'   {m:12s} {v:4d} retained / {cand[m]:4d} candidates  ({100*v/cand[m]:.0f}%)')
    print('\nrejections')
    for (m,why),v in rejwhy.most_common(14): print(f'   {v:4d}  {m:12s} {why}')
    print('\nper circuit')
    for c,v in percirc.most_common(): print(f'   {c:28s} {v:4d}')
    print('\nspecs broken'); [print(f'   {k:16s} {v:4d}') for k,v in fails.most_common()]
    print('\ndifficulty'); [print(f'   {k:8s} {v:4d}') for k,v in diff.most_common()]
    if grid:
        print('\nconditions failing (of nine)')
        for k in sorted(grid): print(f'   {k} of 9 : {grid[k]:4d}')
    print(f'\nMIX, before and after  (old {O} edits, new {N} edits, combined {O+N})')
    combo=collections.Counter()
    for k,v in old.items(): combo[k]+=v
    label={'port_order':'cross wires at a block boundary','mirror':'reverse a current mirror',
           'flavour':'wrong threshold flavour','family':'wrong passive family',
           'polarity':'swap transistor type','value_shape':'change a number'}
    for k,v in new.items(): combo[label.get(k,k)]+=v
    print(f"   {'edit kind':34s} {'old':>6} {'new':>6} {'total':>6}   {'old %':>6} {'tot %':>6}")
    for k,v in combo.most_common():
        o=old.get(k,0); n=v-o
        print(f'   {k:34s} {o:6d} {n:6d} {v:6d}   {100*o/O:5.1f}% {100*v/(O+N):5.1f}%')
    wire_old=old.get('move one terminal',0)
    wire_new=wire_old+new.get('port_order',0)+new.get('mirror',0)
    print(f'\n   wire errors: {wire_old} of {O} = {100*wire_old/O:.1f}%  ->  '
          f'{wire_new} of {O+N} = {100*wire_new/(O+N):.1f}%   (literature: 25-30%)')
if __name__=='__main__': main()
