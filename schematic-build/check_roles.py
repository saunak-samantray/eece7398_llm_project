#!/usr/bin/env python3
"""Test the hand-written role claims against the netlists and the measured data.

1. every device named in roles.py exists in the circuit it is filed under
2. every spec a role claims to control is a real visible spec of that circuit
3. every device the 84 faults touch has a role at all
4. and the claim that earns its keep: when a fault breaks a device, at least one of the
   specs that device's role says it controls is among the specs that actually failed.
   A miss is not automatically wrong -- a broken circuit can fail things its broken
   device does not directly set -- so misses are listed for reading, not swallowed.
"""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent/'release-build'))
import netlist as NL, draw, faults, layouts, roles as R, build_schematics as BS

REL=HERE.parent/'dataset-release'
bad=0; checked=0

specs={}
for cid in sorted(layouts.LAY):
    specs[cid]=set(json.loads((REL/'circuits'/cid/'reference'/'spec.json').read_text())['visible_specs'])

# 1 + 2
for cid,table in sorted(R.ROLES.items()):
    devs,_,_=NL.parse((REL/'circuits'/cid/'reference'/'dut.spice').read_text())
    names={d.name.lower() for d in devs}
    for dev,(cls,phrase,controls) in sorted(table.items()):
        checked+=2
        if dev.lower() not in names:
            print(f'{cid}: roles.py names {dev}, which is not in that netlist'); bad+=1
        extra=set(controls)-specs[cid]
        if extra:
            print(f'{cid}/{dev}: claims specs that circuit does not have: {sorted(extra)}'); bad+=1

# 3 + 4
inst={(i['circuit'],i['name']):i for i in json.loads((REL/'dataset.json').read_text())['instances']}
hit=miss=exact=0; misses=[]; sizes=[]
for cid in sorted(layouts.LAY):
    rdev,rpar,rsub=BS.load(cid)
    for fdir in sorted((REL/'circuits'/cid/'faults').iterdir()):
        if not fdir.is_dir(): continue
        rec=inst[(cid,fdir.name)]
        bdev,bpar,bsub=BS.load(cid,fdir.name)
        marks,_=faults.diff(rdev,bdev,rpar,bpar); scope='top'
        if not marks:
            for sn,(p_,sd,_) in bsub.items():
                if sn not in R.BLOCK: continue
                m2,_=faults.diff(rsub.get(sn,(None,[],None))[1],sd,rpar,bpar)
                if m2: marks,scope=m2,sn; break
        controls=set()
        for k,v in marks.items():
            checked+=1
            r=R.role(cid,v['name'],scope)
            if r is None:
                print(f'{cid}/{fdir.name}: {v["name"]} has no role'); bad+=1; continue
            controls|=set(r[2])
        if scope!='top': continue          # block roles name the op-amp's specs, not the filter's
        checked+=1
        sizes.append(len(controls)/max(1,len(specs[cid])))
        if set(rec['failing_specs'])<=controls: exact+=1
        if controls & set(rec['failing_specs']): hit+=1
        else:
            miss+=1; misses.append((cid,fdir.name,sorted(controls),rec['failing_specs']))

print(f'\n{checked} checks, {bad} failed')
n=hit+miss
print(f'role-to-failure agreement: {hit} of {n} top-level instances ({100*hit/n:.0f}%) have at '
      f'least one failing spec among the ones their role claims to control;')
print(f'                           {exact} of {n} ({100*exact/n:.0f}%) have EVERY failing spec '
      f'inside that set.')
print(f'claim specificity: a role names {100*sum(sizes)/len(sizes):.0f}% of its circuit\'s '
      f'visible specs on average — the lower this is, the more the agreement above is worth.')
for m in misses: print('  no overlap:',m[0],m[1],'| role says',m[2],'| actually failed',m[3])
sys.exit(1 if bad else 0)
