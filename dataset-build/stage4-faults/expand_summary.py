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
    # key on the TARGET, not the marker text: make_deletion no longer leaves `* removed X`
    # behind, so the marker test silently reclassified every deletion as a number change.
    if t.endswith(':removed') or nl.lstrip().startswith('* removed'): return 'delete a device'
    if '->' in t: return 'move one terminal'
    return 'change a number'

def main():
    new=collections.Counter(); rej=collections.Counter(); rejwhy=collections.Counter()
    percirc=collections.Counter(); fails=collections.Counter(); diff=collections.Counter()
    grid=collections.Counter(); cand=collections.Counter()
    for f in sorted(glob.glob(str(HERE/'instances/*/expanded-*.json'))):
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
           'polarity':'swap transistor type','value_shape':'change a number',
           'gate':'gate on the wrong signal','rail':'source or bulk on the wrong rail',
           'short':'two nodes shorted together','mismatch':'matched pair broken'}
    for k,v in new.items(): combo[label.get(k,k)]+=v
    if not (O+N):
        print('   no instances found - has any pass written a cohort file yet?'); return
    pc=lambda x,d: f'{100*x/d:5.1f}%' if d else '    -'
    print(f"   {'edit kind':34s} {'old':>6} {'new':>6} {'total':>6}   {'old %':>6} {'tot %':>6}")
    for k,v in combo.most_common():
        o=old.get(k,0); n=v-o
        print(f'   {k:34s} {o:6d} {n:6d} {v:6d}   {pc(o,O)} {pc(v,O+N)}')
    # Two different claims, kept apart on purpose.
    # "wrong signal source" is the literature's own category (25-30% of real design errors,
    # Van Campenhout et al. 1998): a terminal moved to a node it does not belong on. Only
    # op_rewire's gate/short shapes and the original move-one-terminal edits are that.
    # "connectivity" is the broader class, which also covers port order, mirror reversal and
    # terminal swaps. Reporting the broad number against the literature's narrow one would
    # overstate the match.
    wss_old=old.get('move one terminal',0)
    wss_new=new.get('gate',0)+new.get('short',0)          # NOT 'rail': see the note above -
    conn_old=wss_old+old.get('swap two terminals',0)      # a wrong rail is a supply/bias error
    conn_new=wss_new+new.get('rail',0)+new.get('port_order',0)+new.get('mirror',0)
    print(f'\n   wrong signal source (the literature\'s own category, 25-30% of real errors)')
    print(f'      {wss_old} of {O} = {pc(wss_old,O)}   ->   {wss_old+wss_new} of {O+N} = {pc(wss_old+wss_new,O+N)}')
    print(f'   all connectivity faults (broader: also port order, mirror, terminal swaps)')
    print(f'      {conn_old} of {O} = {pc(conn_old,O)}   ->   {conn_old+conn_new} of {O+N} = {pc(conn_old+conn_new,O+N)}')
if __name__=='__main__': main()
