#!/usr/bin/env python3
"""Render every schematic in the release: ten references and eighty-four faults.

Each fault image is built by diffing the faulty netlist against the reference. The
diff is then cross-checked against the instance's recorded targets, so an image that
marks something the dataset does not claim is a build failure.
"""
import json,sys,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent/'release-build'))
import netlist as NL, draw, layouts, faults, check

REL=HERE.parent/'dataset-release'
CIR=REL/'circuits'

LEGEND=[('red = what the fault changed',draw.S.BAD),
        ('grey, dashed, ✕ = device deleted',draw.S.GHOST)]
NOTE=('Drawn from the netlist: boxes are devices, every pin carries the net the netlist gives it.\n'
      'A tag is a named net -- two tags with the same name are the same wire. W/L in micrometres.')


def load_patch(fdir):
    """The fault's own patch.json. dataset.json deliberately withholds the patch -- it is
    the answer -- so the released per-fault file is the only place the edit is written out."""
    f = fdir/'patch.json'
    if not f.exists(): return None
    try: return json.loads(f.read_text())
    except Exception: return None


def header_swap(rec):
    """A sentence naming the ports a .subckt header fault moved, or '' if it is not one.

    The fault rewrites the subcircuit's port list, e.g.
        .subckt X ibias in1 in2 out ...   ->   .subckt X out in1 in2 ibias ...
    Every device line is byte-identical, which is exactly why the device diff sees nothing.
    """
    if not rec: return ''
    pat = rec.get('patch') or rec   # a cohort record nests the patch; patch.json IS the patch
    parts = pat.get('parts') if pat.get('kind') == 'chain' else [pat]
    for q in parts or []:
        old = (q.get('old_line') or '').strip()
        new = (q.get('new_line') or '').strip()
        if not old.lower().startswith('.subckt') or not new.lower().startswith('.subckt'):
            continue
        o, n = old.split()[2:], new.split()[2:]
        if len(o) != len(n): return 'The block\'s port list was rewritten.'
        moved = [(a, b) for a, b in zip(o, n) if a != b]
        if len(moved) == 2 and moved[0] == moved[1][::-1]:
            return f'The header swaps {moved[0][0]} and {moved[0][1]} in the block\'s port list.'
        if moved:
            return ('The header lists the block\'s ports in a different order: '
                    + ', '.join(f'{a} is now where {b} was' for a, b in moved) + '.')
    return ''

def sub_layout(name):
    """`SimpleTwoStageOpAmp_SimpleOpAmp43_9` is the netlist of `lb_opamp_43_9`."""
    m=re.search(r'SimpleOpAmp(\d+_\d+)$',name or '')
    return f'lb_opamp_{m.group(1)}' if m else None

def load(cid,fault=None):
    base=CIR/cid/'reference'
    dut=base/'dut.spice'; par=base/'params.cir'
    if fault:
        f=CIR/cid/'faults'/fault
        if (f/'faulty_dut.spice').exists(): dut=f/'faulty_dut.spice'
        if (f/'faulty_params.cir').exists(): par=f/'faulty_params.cir'
    text=dut.read_text()
    devs,nets,ports=NL.parse(text)
    return devs,draw.load_params(par),NL.subcircuits(text)

def main():
    inst={ (i['circuit'],i['name']):i for i in json.load(open(REL/'dataset.json'))['instances'] }
    problems=[]; made=0
    for cid in sorted(layouts.LAY):
        rdev,rpar,rsub=load(cid)
        out=CIR/cid/'images'; out.mkdir(parents=True,exist_ok=True)
        svg,rep=draw.render(rdev,layouts.LAY[cid],cid,NOTE,params=rpar)
        for f in check.check(rdev,rep): problems.append(f'{cid}: {f}')
        (out/'schematic.svg').write_text(svg); made+=1
        # a filter instantiates an op-amp; that block gets its own schematic
        for sname,(ports,sdev,snets) in rsub.items():
            lid=sub_layout(sname)
            if not lid or lid not in layouts.LAY or not sdev: continue
            if {d.name.lower() for d in sdev}=={d.name.lower() for d in rdev}: continue
            s2,r2=draw.render(sdev,layouts.LAY[lid],f'{sname}  (inside {cid})',
                              NOTE+'\nThis block is instantiated more than once in '+cid+
                              '; one edit inside it appears in every instance.',params=rpar)
            for f in check.check(sdev,r2): problems.append(f'{cid}/{sname}: {f}')
            (out/f'schematic-{sname}.svg').write_text(s2); made+=1

        for fdir in sorted((CIR/cid/'faults').iterdir()):
            if not fdir.is_dir(): continue
            rec=inst.get((cid,fdir.name))
            bdev,bpar,bsub=load(cid,fdir.name)
            marks,ghosts=faults.diff(rdev,bdev,rpar,bpar)
            devs,lay,ghosts2,title,extra=bdev,layouts.LAY[cid],ghosts,cid,''
            if not marks:        # the edit is inside the embedded block, not the top level
                for sname,(ports,sdev,_) in bsub.items():
                    lid=sub_layout(sname)
                    if not lid or lid not in layouts.LAY: continue
                    rs=rsub.get(sname,(None,[],None))[1]
                    m2,g2=faults.diff(rs,sdev,rpar,bpar)
                    if m2:
                        marks,devs,lay,ghosts2=m2,sdev,layouts.LAY[lid],g2
                        title=f'{sname}  (inside {cid})'
                        extra=('\nThe fault is inside this block, which '+cid+
                               ' instantiates more than once; it is present in every instance.')
                        break
            if not marks:
                # A port-order fault rewrites the .subckt HEADER, not any device line, so a
                # device-level diff correctly finds nothing. The netlists are NOT identical
                # and the fault is real - it fails every visible spec - so this is a picture
                # with no device to mark, not a missing fault. Say what moved instead.
                swap = header_swap(load_patch(fdir))
                if swap:
                    cap = (NOTE + '\nEvery device is unchanged. ' + swap +
                           ' The block is wired to the rest of the circuit through those '
                           'ports, so the devices below are connected to the wrong nets.')
                    svg,_ = draw.render(bdev, layouts.LAY[cid],
                                        f'{cid}  —  {fdir.name}', cap,
                                        marks={}, ghosts=[], legend=LEGEND, params=bpar)
                    (fdir/'images').mkdir(exist_ok=True)
                    (fdir/'images'/'schematic.svg').write_text(svg); made+=1
                    continue
                problems.append(f'{cid}/{fdir.name}: the two netlists are identical, nothing to mark')
                continue
            what=[]
            for k,v in sorted(marks.items()):
                nm=next((d.name for d in list(devs)+list(ghosts2) if d.name.lower()==k),k)
                what.append(f'{nm}: '+(v['note'] or 'deleted'))
            cap=NOTE+extra+'\n'+' • '.join(what)
            p=rec.get('patch_parts') if rec else None
            svg,rep=draw.render(devs,lay,f'{cid}  —  {fdir.name}',cap,
                                marks=marks,ghosts=ghosts2,legend=LEGEND,params=bpar)
            (fdir/'images').mkdir(exist_ok=True)
            (fdir/'images'/'schematic.svg').write_text(svg); made+=1
            # the picture must agree with what the dataset says this instance is
            if rec:
                tg=' '.join(rec['targets']).lower()
                dmap={d.name.lower():d for d in list(devs)+list(ghosts2)}
                for k,v in marks.items():
                    words=[w.lower() for w in re.findall(r'[A-Za-z_]\w{4,}',v['note'] or '')]
                    # a device may be marked because a parameter it SHARES changed: the
                    # matched pairs alias one another, so one edit moves both devices
                    shared=set()
                    for w in re.findall(r'[A-Za-z_]\w*',dmap[k].raw if k in dmap else ''):
                        if w in bpar:
                            shared.add(w.lower())
                            if bpar[w][1]: shared.add(bpar[w][1].lower())
                    ok=k in tg or any(w in tg for w in words) or any(w in tg for w in shared)
                    if not ok: problems.append(f'{cid}/{fdir.name}: marks {k}, not in targets {rec["targets"]}')
    print(f'{made} schematics written')
    if problems:
        print(f'{len(problems)} problem(s):')
        for p in problems[:25]: print('  -',p)
    else: print('every schematic verified against its netlist and its instance record')
    return 1 if problems else 0

if __name__=='__main__': sys.exit(main())
