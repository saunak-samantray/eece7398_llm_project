#!/usr/bin/env python3
"""Assemble dataset-release/ from the frozen dataset. Reads only what is already on disk."""
import json,re,sys,os,shutil,hashlib
import sys as _sys; _sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]/'dataset-build/stage4-faults'))
from difficulty import difficulty as _difficulty   # same rule freeze.py writes
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=next(d for d in HERE.parents if (d/'dataset-build').is_dir())
S4=ROOT/'dataset-build/stage4-faults'
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(S4)); sys.path.insert(0,str(S4.parent))
sys.path.insert(0,str(ROOT/'dataset-build/stage5-eval'))
sys.path.insert(0,str(ROOT/'schematic-build'))
import netlist,plots
import explain as EXPL, draw as SCH, layouts as SCHLAY
import faults as FDIFF, why as WHY, roles as ROLES
from patches import apply_any,sha
from task_ctx import Circuit,fmt_req
OUT=ROOT/'dataset-release'
REFSIM=ROOT/'audit/results/work-circuits'

# ---------------------------------------------------------------- operator explanations
# Written once, per operator, and accurate for every instance that operator produced. Instance
# pages add only measured facts. Generating per-instance electrical prose automatically would be
# invention, so the mechanism is explained at the operator level and the data speaks per instance.
OPS={
 'param_scale':("Parameter — device sizing scaled",
   "One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is "
   "untouched: every wire is where it should be, and only a width, length or multiplier is wrong. "
   "Shrinking a width cuts that device's transconductance and drive current; stretching a length "
   "does the same while raising output resistance. These are the faults that survive a glance at "
   "the netlist, because nothing *looks* disconnected."),
 'device_param':("Parameter — device card sizing scaled",
   "Same idea as a `.param` scale, but the circuit writes its sizing inline on the device card "
   "(`w=8 l=1 m=1`), so the number is edited on the device itself."),
 'inline_param':("Parameter — continuation-block sizing scaled",
   "Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing "
   "this way."),
 'passive_scale':("Parameter — passive value scaled",
   "A resistor or capacitor value is multiplied by a factor. In a filter this moves the corner "
   "frequency or the Q directly, since the transfer function is built from these values; in a "
   "reference it changes a current-setting ratio."),
 'break_match':("Parameter — matched pair broken",
   "Two devices that must be identical are given different sizes: the alias that used to point at "
   "a shared master value is replaced by a literal that differs from it. This is the mismatch bug "
   "a layout or a schematic edit introduces in real work. It often moves no visible gain or "
   "bandwidth number at all while shifting input offset, which is exactly why the hidden test "
   "suite measures offset."),
 'pin_swap':("Connectivity — two terminals of one device swapped",
   "Two pins of a single device are exchanged, for example drain with gate. The device is still "
   "present and still connected to the same set of nets, so a net-count check cannot see it, but "
   "the device is now doing a different job in the circuit."),
 'rewire':("Connectivity — one terminal moved to a different net",
   "One terminal is pointed at another net that already exists in the circuit. This is the classic "
   "mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail."),
 'passive_rewire':("Connectivity — passive terminal moved",
   "One end of a resistor or capacitor is moved to a different existing net, changing what the "
   "passive network actually computes."),
 'remove':("Structural — device deleted",
   "A device card is commented out. The device is gone: its bias path, its load, or its "
   "compensation disappears with it. Commenting rather than deleting keeps the change a "
   "single-line edit, which is what makes it exactly reversible."),
 'passive_remove':("Structural — passive deleted",
   "A resistor or capacitor is commented out, removing a branch of the passive network."),
 'type_swap':("Structural — device type replaced by its complement",
   "An nfet becomes a pfet or the reverse. The connections are unchanged, so the netlist still "
   "reads plausibly, but the device now conducts under the opposite gate condition and the stage "
   "usually stops working altogether."),
}
def classify(target):
    t=target
    if re.search(r':\w+<->\w+$',t): return 'pin_swap'
    if re.search(r':(pfet|nfet)->',t): return 'type_swap'
    if re.search(r':terminal\d+->',t): return 'passive_rewire'
    if re.search(r':\w+->',t): return 'rewire'
    if t.endswith(':removed'):
        return 'passive_remove' if re.match(r'^[RCLrcl]',t) else 'remove'
    if ' unmatched from ' in t: return 'break_match'
    if re.search(r' value x[\d.]+$',t): return 'passive_scale'
    if re.match(r'^param_',t): return 'param_scale'
    if re.match(r'^\S+\.\w+$',t): return 'device_param'
    return 'inline_param'

TERMS=('drain','gate','source','bulk')
def touched(target,dev_names,dev_by_name=None):
    """(devices highlighted, nets highlighted) for one patch part.

    Nets are the ones the edit actually moved: the two terminals of a swap, or the old and new
    net of a rewire. Highlighting every net the device sits on would be broader than the truth.
    """
    devs=set(); nets=set()
    head=target.split(':')[0].split()[0]
    if head in dev_names: devs.add(head)
    else:
        base=re.sub(r'^param_[wlmc]','',head)
        base=re.sub(r'\..*$','',base)
        for d in dev_names:
            if d==base or d=='X'+base or d.lstrip('Xx').lower()==base.lower(): devs.add(d)
    dev=(dev_by_name or {}).get(head)
    sw=re.search(r':(\w+)<->(\w+)$',target)
    rw=re.search(r':(\w+)->([\w.]+)$',target)
    if sw and dev:
        for term in sw.groups():
            if term in TERMS and TERMS.index(term)<len(dev.pins): nets.add(dev.pins[TERMS.index(term)])
    elif rw and not re.match(r'(pfet|nfet)$',rw.group(1)):
        nets.add(rw.group(2))
        term=rw.group(1)
        if dev:
            i=TERMS.index(term) if term in TERMS else (int(term[8:]) if term.startswith('terminal') else None)
            if i is not None and i<len(dev.pins): nets.add(dev.pins[i])
    return devs,nets

def condir(nominal):
    """`Circuit.nominal` is a metric key ("1.8_27"); the evaluator's output directory for the
    same point is named "v1.8_T27". They are not interchangeable, and silently missing the
    directory makes every AC plot fall back to a bar chart."""
    sup,_,tmp=nominal.rpartition('_')
    return f'v{sup}_T{tmp}'

def parts_of(patch): return patch['parts'] if patch.get('kind')=='chain' else [patch]

def diff_text(patch):
    out=[]
    for k,p in enumerate(parts_of(patch),1):
        if patch.get('kind')=='chain': out.append(f'--- part {k} of {len(parts_of(patch))}: {p["target"]}')
        out.append('- '+p['old_line'].rstrip('\n'))
        out.append('+ '+p['new_line'].rstrip('\n'))
    return '\n'.join(out)+'\n'

PDK_NOTE={'pinned SKY130 open_pdks 54435919':
            'open_pdks 54435919, file sky130A/libs.tech/ngspice/sky130.lib.spice',
          'LOADBench continuous SKY130 (reduced_sky130_combined)':
            "LOADBench's reduced continuous models, file reduced_sky130_combined/sky130.lib.spice"}

def scrub_paths(tb,pdk):
    """Replace the absolute model-library path with a placeholder.

    The testbench points at a PDK that is far too large to ship, and the path it used
    names this machine and its user. A release that is meant to be handed to someone
    else must not carry either, so the line becomes a placeholder and the README says
    which library to put there.
    """
    if not tb.exists(): return
    txt=tb.read_text()
    new=re.sub(r'(?im)^(\s*\.lib\s+)"[^"]*"',r'\1"{PDK_LIB}"',txt)
    if new!=txt:
        new=('* {PDK_LIB} is a placeholder: point it at '+PDK_NOTE.get(pdk,pdk)+'\n'
             '* It was replaced here so the release carries no path from the machine that built it.\n')+new
        tb.write_text(new)

def has_block_schematic(sname,sdevs,topdevs):
    """A block gets its own schematic only when it is a different circuit from the top
    level (so: the filters' embedded op-amp) and a placement for it exists."""
    m=re.search(r'SimpleOpAmp(\d+_\d+)$',sname or '')
    if not m or f'lb_opamp_{m.group(1)}' not in SCHLAY.LAY or not sdevs: return False
    return {d.name.lower() for d in sdevs}!={d.name.lower() for d in topdevs}

def matched_sets(devs,params):
    """Devices the design sizes as one. In the LOADBench decks this is literal: the
    parameter of one device is defined as the parameter of another, so an edit to one
    moves both. Elsewhere it means the cards carry identical numbers."""
    sig={}
    for d in devs:
        if d.kind not in ('nfet','pfet'): continue
        kv={k.lower():v for k,v in (x.split('=',1) for x in d.raw.split() if '=' in x)
            if k.lower() in ('w','l','m')}
        roots=[]
        for k in ('w','l','m'):
            t=kv.get(k,'1').strip("'\"").strip('{}')
            roots.append((params.get(t) or (t,None))[1] or t)
        sig.setdefault((d.kind,tuple(roots)),[]).append(d.name)
    return sorted((v for v in sig.values() if len(v)>1),key=lambda v:v[0])

def build_circuit(cid,man):
    circ=Circuit(cid)
    spec=circ.spec; vis=spec['visible_specs']
    dut=(circ.ref/'dut.spice').read_text(); par=(circ.ref/'params.cir').read_text()
    cdir=OUT/'circuits'/cid
    (cdir/'reference').mkdir(parents=True,exist_ok=True)
    for f in ('dut.spice','params.cir','spec.json','testbench.cir','evaluator.py'):
        if (circ.ref/f).exists(): shutil.copy2(circ.ref/f,cdir/'reference'/f)
    scrub_paths(cdir/'reference'/'testbench.cir',spec.get('pdk',''))
    devs,nets,ports=netlist.parse(dut)
    dev_names={d.name for d in devs}
    netlist.render(netlist.to_dot(devs,nets,ports,title=f'{cid} — netlist connectivity graph',
        caption='Rendered from dut.spice. Boxes are devices, ellipses are nets,\\n'
                'edge labels are terminal roles (D/G/S/B). Not a drawn schematic.'),
        cdir/'images/topology.svg',engine=netlist.engine_for(len(devs)+len(nets)))
    subs=netlist.subcircuits(dut)
    for sname,(sports,sdevs,snets) in subs.items():
        if not sdevs: continue
        netlist.render(netlist.to_dot(sdevs,snets,sports,title=f'{sname} — embedded subcircuit',
            caption='The block instantiated inside this circuit.'),
            cdir/f'images/subcircuit-{re.sub(chr(92)+"W","_",sname)}.svg',
            engine=netlist.engine_for(len(sdevs)+len(snets)))
    # reference response
    nomdir=REFSIM/cid/'ref'/condir(circ.nominal)
    refac=plots.read_ac(nomdir/'ac_out.txt')
    refres=REFSIM/cid/'ref'/'result.json'
    refmet=(json.loads(refres.read_text())['conditions'].get(circ.nominal,{}) or {}).get('metrics') if refres.exists() else None
    sub=f'source: {cid} reference at {circ.nominal}, simulation output already on disk; nothing re-run'
    if refac: plots.ac_figure(cdir/'images/response.png',refac,spec=vis,
                              title=f'{cid} — reference response at {circ.nominal}',sub=sub)
    else: plots.metric_bars(cdir/'images/response.png',vis,refmet,None,
                            title=f'{cid} — reference metrics (DC-only circuit, no AC sweep)',sub=sub)
    rows=[]
    # ONE dataset: every cohort, not just the frozen 'blatant' default. The files stay apart
    # on disk because each records a different generation run; what ships is their union.
    for inst in circ.instances(source='all'):
        rows.append(build_fault(cid,circ,inst,dut,par,devs,nets,ports,dev_names,vis,refac,refmet,cdir))
    write_circuit_readme(cid,circ,spec,devs,nets,ports,subs,rows,cdir,man,bool(refac))
    return rows

def build_fault(cid,circ,inst,dut,par,devs,nets,ports,dev_names,vis,refac,refmet,cdir):
    name=inst['name']; patch=inst['patch']
    fdir=cdir/'faults'/name
    (fdir/'images').mkdir(parents=True,exist_ok=True)
    base=dut if inst['target_file']=='dut.spice' else par
    faulty=apply_any(base.encode(),patch).decode()
    (fdir/'patch.json').write_text(json.dumps(patch,indent=1))
    (fdir/'change.diff').write_text(diff_text(patch))
    (fdir/('faulty_'+inst['target_file'])).write_text(faulty)
    by_name={d.name:d for d in devs}
    hdev=set(); hnet=set(); kinds=[]
    for p in parts_of(patch):
        d,n=touched(p['target'],dev_names,by_name); hdev|=d; hnet|=n; kinds.append(classify(p['target']))
    ftext=faulty if inst['target_file']=='dut.spice' else dut
    fdevs,fnets,fports=netlist.parse(ftext)
    fpar=faulty if inst['target_file']=='params.cir' else par
    marks,scope=fault_marks(dut,ftext,par,fpar,devs,fdevs)
    cap=' | '.join(f"{p['target']}" for p in parts_of(patch))
    netlist.render(netlist.to_dot(fdevs,fnets,fports,
        title=f'{cid} / {name} — faulty netlist',highlight_dev=hdev,highlight_net=hnet,
        caption=f'Edit: {cap}'.replace('"',"'")),fdir/'images/fault.svg',
        engine=netlist.engine_for(len(fdevs)+len(fnets)))
    # effect
    case=ROOT/inst['case']
    fac=plots.read_ac(case/'faulty'/condir(circ.nominal)/'ac_out.txt')
    sub=f'source: {inst["case"]}/faulty/{condir(circ.nominal)} — stored simulation output, nothing re-run'
    if refac and fac:
        plots.ac_figure(fdir/'images/effect.png',refac,fac,spec=vis,
                        title=f'{name}: reference vs faulty at {circ.nominal}',sub=sub)
    else:
        plots.metric_bars(fdir/'images/effect.png',vis,inst.get('metrics_nominal'),refmet,
                          title=f'{name}: measured metrics vs reference',sub=sub,
                          failing=set(inst['failing_specs']))
    plots.grid_map(fdir/'images/grid.png',inst.get('grid'),
                   title=f'{name}: specs failing at each condition')
    write_fault_readme(cid,inst,kinds,hdev,hnet,vis,fdir,marks,scope)
    return dict(circuit=cid,name=name,category=inst['category'],method=inst['generation_method'],
                difficulty=inst.get('difficulty') or _difficulty(inst),n_faults=inst.get('n_faults',1),
                operators=kinds,targets=[p['target'] for p in parts_of(patch)],
                # the proposal lists the generator seed among the fields each instance stores;
                # a chained fault carries one per link, so this is always a list
                seeds=[p.get('seed') for p in parts_of(patch)],
                failing_specs=inst['failing_specs'],target_file=inst['target_file'],
                conditions_failing=(inst.get('grid') or {}).get('conditions_failing'),
                metrics_nominal=inst.get('metrics_nominal'),
                faulty_sha256=patch['faulty_sha256'],reference_sha256=patch['reference_sha256'])

def fault_marks(ref_dut,bad_dut,ref_par,bad_par,refdevs,baddevs):
    """The one diff that both the picture and the prose are built from.

    Returns (marks, scope). `scope` is 'top' for a fault in the circuit itself, or the
    name of the embedded block when a filter's fault lives inside its op-amp.
    """
    rp=_params_from_text(ref_par); bp=_params_from_text(bad_par)
    m,_=FDIFF.diff(refdevs,baddevs,rp,bp)
    if m: return m,'top'
    rsub=netlist.subcircuits(ref_dut); bsub=netlist.subcircuits(bad_dut)
    for sname,(ports,sdevs,_) in bsub.items():
        if sname not in ROLES.BLOCK: continue
        rs=rsub.get(sname,(None,[],None))[1]
        m2,_=FDIFF.diff(rs,sdevs,rp,bp)
        if m2: return m2,sname
    return {},'top'

def _params_from_text(text):
    import tempfile
    with tempfile.NamedTemporaryFile('w',suffix='.cir',delete=False) as f:
        f.write(text); p=f.name
    try: return SCH.load_params(Path(p))
    finally: os.unlink(p)


def grid_summary(g):
    """(failing_points, total_points, fails_everywhere), or None when no grid was recorded.

    Only instances.json stores these three as fields. The five cohorts added later keep the
    raw per-point grid and no summary, and subtle/combined3 keep no grid at all - so reading
    g['conditions_failing'] crashed the release build on the first expanded instance.
    Deriving it reproduces the stored summary on all 84 instances that do record one.
    """
    c = (g or {}).get('conditions') or {}
    if not c: return None
    stored = (g or {}).get('conditions_failing')
    if stored is not None:
        # .get on all three, not a subscript behind one membership test: a reader (and
        # audit/full_audit.py) can then see at a glance that nothing here can KeyError.
        return stored, (g or {}).get('conditions_total'), (g or {}).get('fails_everywhere')
    total = len(c)
    failing = sum(1 for v in c.values()
                  if (v or {}).get('failing') or not (v or {}).get('simulates', True))
    return failing, total, failing == total

def write_fault_readme(cid,inst,kinds,hdev,hnet,vis,fdir,marks=None,scope='top'):
    p=inst['patch']; parts=parts_of(p); g=inst.get('grid') or {}
    L=[f"# {inst['name']}",'',
       f"**Circuit** `{cid}` | **category** {inst['category']} | **difficulty** {inst.get('difficulty') or _difficulty(inst)} "
       f"| **made by** {inst['generation_method']} | **faults in this instance** {inst.get('n_faults',1)}",'',
       '## What is broken','']
    for i,(q,k) in enumerate(zip(parts,kinds),1):
        t,expl=OPS[k]
        L+= [f"**{'Step '+str(i)+': ' if len(parts)>1 else ''}{t}**",'',
             f"Target: `{q['target']}` in `{inst['target_file']}`",'',expl,'',
             '```diff',f"- {q['old_line'].rstrip()}",f"+ {q['new_line'].rstrip()}",'```','']
    if len(parts)>1:
        L+=["The two edits are applied **in this order**, and step 2 was generated against the "
            "netlist step 1 had already changed, so the pair is a real sequence rather than two "
            "independent edits. Reversal replays them backwards.",'']
    if marks:
        order=[]
        for q in parts_of(p):
            t=q['target'].split(':')[0].split('.')[0].strip().lower()
            for k in marks:
                if k==t and k not in order: order.append(k)
        order+= [k for k in sorted(marks) if k not in order]
        L+=WHY.section(cid,inst,marks,vis,scope,order)
    L+=['## What it does to the circuit','',
        f"Devices touched: {', '.join(sorted(hdev)) or '(a sizing parameter, no topology change)'}"
        +(f" | nets involved: {', '.join(sorted(hnet))}" if hnet else ''),'',
        '| spec | requirement | measured (nominal) | verdict |','|---|---|---|---|']
    met=inst.get('metrics_nominal') or {}
    for k,s in vis.items():
        v=met.get(k); bad=k in inst['failing_specs']
        L.append(f"| `{k}` | {fmt_req(s)} | {('%.6g'%v) if isinstance(v,(int,float)) else '—'} "
                 f"| {'**FAILS**' if bad else 'ok'} |")
    _fs=', '.join('`'+x+'`' for x in inst['failing_specs'])
    L+=['',f"Fails **{len(inst['failing_specs'])} of {len(vis)}** visible specs at nominal: {_fs}.",'']
    _gs = grid_summary(g)
    if _gs:
        _fail, _tot, _everywhere = _gs
        L+=[f"Across the {_tot} supply/temperature points it fails at **{_fail} of {_tot}**"
            +(" — it fails everywhere." if _everywhere else
              " — so a check at nominal alone would not see it at every corner.")+'','![grid](images/grid.png)','']
    L+=['## Images','',
        '![schematic with the fault marked](images/schematic.svg)','',
        'The same schematic as the circuit page, redrawn from the **faulty** netlist. Red is what',
        'changed; a deleted device is left in place in grey and dashed with a ✗ so the gap is',
        'visible. A moved terminal shows the net it is on now, with the net it left beneath it.',
        'Nothing here is drawn from the patch text — the image is built by diffing the faulty',
        'netlist against the reference, and the build fails if that diff disagrees with the',
        'targets recorded for this instance.','',
        '![faulty netlist](images/fault.svg)','',
        'The changed device is outlined in red; nets it touches are orange. Rendered from the '
        'faulty netlist, not a drawn schematic.','',
        '![effect](images/effect.png)','',
        '## Files','',
        '| file | what it is |','|---|---|',
        '| `patch.json` | the reversible patch, with SHA-256 of the netlist before and after |',
        '| `change.diff` | the exact lines removed and added |',
        f"| `faulty_{inst['target_file']}` | the broken file as the agent receives it |",'',
        f"Reference SHA-256 `{p['reference_sha256'][:16]}…` → faulty `{p['faulty_sha256'][:16]}…`. "
        "`verify.py` at the top of this release re-applies the patch and checks both.",'']
    (fdir/'README.md').write_text('\n'.join(L))

def device_table(devs):
    L=['| device | kind | terminals | model / value |','|---|---|---|---|']
    for d in sorted(devs,key=lambda x:x.name):
        pins=', '.join(f'{netlist.MOS_PINS[i]}={p}' if d.kind in ('nfet','pfet') and i<4 else p
                       for i,p in enumerate(d.pins))
        L.append(f"| `{d.name}` | {d.kind} | {pins} | `{d.model or d.value or ''}` |")
    return L

def write_circuit_readme(cid,circ,spec,devs,nets,ports,subs,rows,cdir,man,has_ac):
    vis=spec['visible_specs']; src=spec.get('source',{})
    cm=(man['circuits'].get(cid) or {})
    kept=len(rows)
    L=[f"# {cid}",'',
       f"**Family** {spec['family'].replace('_',' ')} | "
       f"**PDK** {spec['pdk']} | **simulator** {spec['simulator']}",'',
       '## Where this circuit comes from','',
       '| | |','|---|---|']
    for k,v in src.items(): L.append(f"| {k} | {v} |")
    L+=['','## What it is','',describe(cid,spec,devs,subs),'']
    e=EXPL.EXPLAIN.get(cid)
    if e:
        L+=['## How it works','',e['oneline'].strip(),'',e['body'].strip(),'']
        if spec['family']=='two_stage_opamp': L+=[EXPL.OPAMP_COMMON.strip(),'']
    L+=['## Schematic','','![schematic](images/schematic.svg)','',
        'Standard symbols, supply rail at the top, ground at the bottom, signal left to right.',
        'A rounded tag is a named net: two tags carrying the same name are the same wire, which',
        'is how a drawing this size stays free of crossing lines. Device labels give W/L in',
        'micrometres and the multiplier. Only the *placement* of the devices was chosen by hand —',
        'every pin, net and wire is read from `reference/dut.spice` when the image is built, and a',
        'checker reads the finished drawing back and refuses it unless it matches the netlist.','']
    for sname in subs:
        if not has_block_schematic(sname,subs[sname][1],devs): continue
        L+=[f'![{sname} schematic](images/schematic-{sname}.svg)','',
            f'`{sname}` drawn the same way. `{cid}` instantiates it more than once, so an edit',
            'inside this block appears in every instance at the same time.','']
    ms=matched_sets(devs,SCH.load_params(circ.ref/'params.cir'))
    if ms:
        L+=['### Devices sized together','',
            'These groups carry the same size, because the netlist defines one device\'s width,',
            'length and multiplier in terms of another\'s. One edit to that shared number moves',
            'every device in the group — which is why some parameter faults mark more than one',
            'device in the pictures.','',
            '| group | devices |','|---|---|']
        for i,g in enumerate(ms,1): L.append(f"| {i} | `"+'`, `'.join(g)+'` |')
        L.append('')
    L+=['## Connectivity graph','','![topology](images/topology.svg)','',
        f"Rendered from `reference/dut.spice`: **{len(devs)} devices** across **{len(nets)} nets**"
        +(f", with ports `{'`, `'.join(ports)}`" if ports else " (flat deck, no subcircuit ports)")+'.',
        'Boxes are devices, ellipses are nets, edge labels are terminal roles. Supply nets are',
        'pinned to the top of the drawing and ground to the bottom.','',
        'This is the same circuit as the schematic above, drawn a different way: here every net is',
        'a node of its own, so it shows the raw connectivity without any placement decision at all.','']
    for sname in subs:
        if subs[sname][1]:
            L+=[f"![{sname}](images/subcircuit-{re.sub(r'\W','_',sname)}.svg)",'',
                f"`{sname}` is instantiated inside this circuit; the block above is its contents.",'']
    L+=['## Devices','']+device_table(devs)+['',
        '## What it has to achieve','',
        '| spec | requirement | analysis | where the limit comes from |','|---|---|---|---|']
    for k,s in vis.items():
        L.append(f"| `{k}` | {fmt_req(s)} | {s.get('analysis','')} | {s.get('basis',s.get('provenance',''))} |")
    L+=['',f"Verified at **all nine** points: supplies {spec['conditions']['supply_V']} V × "
        f"temperatures {spec['conditions']['temperature_C']} °C, corner `{spec['conditions']['corner']}`. "
        f"The reference passes every spec at every one of them; that is the precondition for "
        f"injecting any fault.",'',
        f"![reference response](images/response.png)",'',
        ('Reference frequency response at the nominal point, with spec limits drawn.' if has_ac
         else 'This circuit has no AC sweep — it is a DC reference — so its metrics are shown against '
              'their allowed bands instead.'),'',
        '## Faults built on this circuit','',
        f"**{kept} retained** out of {cm.get('candidates','?')} candidates generated.",'',
        '| instance | category | made by | difficulty | faults | fails | of 9 points | target |',
        '|---|---|---|---|---|---|---|---|']
    for r in sorted(rows,key=lambda x:x['name']):
        L.append(f"| [`{r['name']}`](faults/{r['name']}/) | {r['category']} | {r['method']} | "
                 f"{r['difficulty']} | {r['n_faults']} | {len(r['failing_specs'])} | "
                 f"{r['conditions_failing'] if r['conditions_failing'] is not None else '—'} | "
                 f"`{'; '.join(r['targets'])}` |")
    L+=['','Each folder holds the patch, the exact diff, the broken file, and images of what changed',
        'and what it did.','']
    (cdir/'README.md').write_text('\n'.join(L))

DESCRIBE={
 'two_stage_opamp':"A two-stage CMOS operational amplifier: a differential input pair drives a "
   "first gain stage, a second common-source stage drives the output, and a compensation capacitor "
   "between the two sets the dominant pole so the loop stays stable. The specs that matter are "
   "open-loop gain, unity-gain frequency, phase margin and output swing — gain and bandwidth trade "
   "against each other, and phase margin is what stops it ringing.",
 'multi_stage_opamp':"A multi-stage amplifier with split-capacitor Miller compensation. More gain "
   "stages buy more gain but add poles, so the compensation network is doing more work than in a "
   "two-stage design and is correspondingly easier to break.",
 'active_filter':"An active RC filter: operational amplifiers plus a resistor/capacitor network "
   "whose values set the transfer function directly. The corner frequency and the stopband "
   "attenuation are properties of those passive values, so a resistor or capacitor that is wrong "
   "moves the response immediately — there is no feedback loop hiding it.",
 'bias_reference':"A self-biased beta-multiplier current reference. It generates a current that is "
   "set by a resistor and a device ratio rather than by the supply voltage, and mirrors copies of "
   "it out. Its job is to stay put: the output current must hold its band across supply and "
   "temperature, and the mirror ratio must track. There is no AC path, so everything is measured "
   "at the DC operating point.",
 'voltage_reference':"A bandgap voltage reference: a PTAT current summed against a base-emitter "
   "voltage to cancel temperature drift and hold an output voltage steady. It is the most tightly "
   "balanced circuit in the set, which is why stacking two faults on it usually stops it "
   "converging rather than merely shifting it off spec.",
}
def describe(cid,spec,devs,subs):
    base=DESCRIBE.get(spec['family'],'')
    extra=''
    if subs and any(subs[s][1] for s in subs):
        s=next(iter(subs))
        extra=(f" This circuit instantiates `{s}` as a block, so a fault inside that block is "
               f"literally the same netlist as the standalone op-amp task; the two are not "
               f"independent designs.")
    return base+extra

VERIFY='''#!/usr/bin/env python3
"""Integrity check for this dataset release. Pure Python: no ngspice, no PDK, no dependencies.

For every fault instance it re-applies the recorded patch to the reference netlist shipped in
this folder and checks both SHA-256 hashes, then reverses it and checks the reference comes back
byte-for-byte. Run:  python3 verify.py
"""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
def sha(b): return hashlib.sha256(b).hexdigest()
def apply_one(data,p,reverse=False):
    old,new=(p['new_line'],p['old_line']) if reverse else (p['old_line'],p['new_line'])
    want=p['faulty_sha256'] if not reverse else p['reference_sha256']
    src=p['reference_sha256'] if not reverse else p['faulty_sha256']
    if sha(data)!=src: raise ValueError('input hash mismatch')
    o=old.encode(); n=new.encode()
    if data.count(o)!=1: raise ValueError('target line is not unique')
    out=data.replace(o,n,1)
    if sha(out)!=want: raise ValueError('output hash mismatch')
    return out
def apply_any(data,patch,reverse=False):
    if patch.get('kind')!='chain': return apply_one(data,patch,reverse)
    ps=patch['parts'][::-1] if reverse else patch['parts']
    out=data
    for p in ps: out=apply_one(out,p,reverse)
    want=patch['reference_sha256'] if reverse else patch['faulty_sha256']
    if sha(out)!=want: raise ValueError('chain hash mismatch')
    return out
d=json.loads((HERE/'dataset.json').read_text())
ok=bad=0; problems=[]
for r in d['instances']:
    ref=HERE/'circuits'/r['circuit']/'reference'/r['target_file']
    patch=json.loads((HERE/'circuits'/r['circuit']/'faults'/r['name']/'patch.json').read_text())
    try:
        f=apply_any(ref.read_bytes(),patch)
        back=apply_any(f,patch,reverse=True)
        if back!=ref.read_bytes(): raise ValueError('reversal did not restore the reference')
        ok+=1
    except Exception as e:
        bad+=1; problems.append(f"{r['circuit']}/{r['name']}: {e}")
print(f'{ok}/{ok+bad} patches apply and reverse exactly')
for p in problems: print('  FAIL',p)
raise SystemExit(1 if bad else 0)
'''

def write_top(man,allrows):
    import collections
    t=man['totals']
    cat=collections.Counter(r['category'] for r in allrows)
    ops=collections.Counter(o for r in allrows for o in r['operators'])
    (OUT/'dataset.json').write_text(json.dumps(dict(
        generated=man['generated'],circuits=sorted({r['circuit'] for r in allrows}),
        totals=t,instances=allrows),indent=1))
    (OUT/'verify.py').write_text(VERIFY)
    # ---- README
    L=['# Circuit debugging dataset','',
       f"**{t['circuits']} analog circuits, {t['instances']} verified fault instances.** "
       f"Frozen {man['generated']}.",'',
       'Every instance is a working circuit with one or two deliberate faults injected into its '
       'SPICE netlist. Each fault is recorded as a reversible, hash-checked patch, so the broken '
       'circuit can always be turned back into the working one byte-for-byte. The dataset exists '
       'to test whether an automated agent can find and repair such faults.','',
       '## What is in here','',
       '| path | what it is |','|---|---|',
       '| `CIRCUITS.md` | the ten circuits, what each one is and what it must achieve |',
       '| `HOW-FAULTS-ARE-MADE.md` | every fault operator, how targets are chosen, and the full combinatorics |',
       '| `circuits/<id>/` | one folder per circuit: reference netlist, images, and all its faults |',
       '| `circuits/<id>/faults/<name>/` | one folder per fault: patch, diff, broken file, images |',
       '| `LICENSE` | how you may use this dataset (CC BY 4.0 for the project\'s own work) |',
       '| `NOTICE.md` | third-party notices you must keep if you pass this dataset on |',
       '| `dataset.json` | every instance, machine-readable |',
       '| `verify.py` | checks the whole release with pure Python — no simulator needed |','',
       'A fault folder holds the patch, the exact diff, the broken file, three images and a page '
       'that explains what the device did, what the edit did to it, and what was measured.','',
       '## Check it yourself','','```bash','python3 verify.py','```','',
       f"It re-applies all {t['instances']} patches to the references shipped here, confirms both "
       'SHA-256 hashes, reverses each one and confirms the reference comes back identical.','',
       '## The numbers','',
       '| | |','|---|---|',
       f"| circuits | {t['circuits']} |",
       f"| fault instances | {t['instances']} |",
       f"| by category | "+', '.join(f"{k} {v}" for k,v in sorted(t['by_category'].items()))+' |',
       f"| by how it was made | "+', '.join(f"{k} {v}" for k,v in sorted(t['by_method'].items()))+' |',
       f"| by difficulty | "+', '.join(f"{k} {v}" for k,v in sorted(t['by_difficulty'].items()))+' |',
       f"| single / double fault | {t['by_fault_count'].get('1')} / {t['by_fault_count'].get('2')} |",
       '',
       '## How each fault was accepted','',
       'A candidate is kept only if all four hold:','',
       '1. the **reference passes every spec at all nine** supply/temperature points — otherwise '
       'generation aborts before any fault is injected;',
       '2. the faulty netlist still **simulates**, but measurably **fails at least one spec** — a '
       'circuit that merely refuses to converge is not a useful debugging task;',
       '3. reversing the patch **restores the reference byte-for-byte** and it passes again;',
       '4. the instance is **distinct** from everything already kept.','',
       f"{t['instances']} of {t['instances']+sum(t['rejections'].values())} candidates survived. "
       'Rejections are kept with their reasons rather than thrown away: '
       +', '.join(f"{v} {k}" for k,v in sorted(t['rejections'].items()))+'.','',
       '## Why each fault breaks what it breaks','',
       'Every fault page carries a **Why this breaks the circuit** section. It is assembled from '
       'three pieces, and each piece is checked on its own:','',
       '1. the **job the device holds** in its circuit — the tail current source, the diode side '
       'of the mirror load, the loss resistor that sets Q — written once per device and checked '
       'against the netlist;',
       '2. the **kind of edit**, taken from diffing the faulty netlist against the reference, not '
       'from the patch text;',
       '3. the **measurement**, read from the frozen record: which specs failed, by how much, and '
       'at how many of the nine supply/temperature points.','',
       'The sentence joining the first two is a general statement about that role under that kind '
       'of edit, so it is true of every instance that combines them. Nothing in it was written '
       'for one instance, and nothing between the mechanism and the measurement is asserted. '
       'Where a fault stacks two edits, the page says plainly that the measurement is of the pair '
       'and does not attribute halves of it.','',
       'As a test of those role claims, each is also tagged with the specs it should most directly '
       'move, and that tag is compared with what actually failed. All 75 top-level instances fail '
       'at least one spec the role predicts, and 50 of them fail only specs the role predicts. '
       'The tags are broad — they name 82% of a circuit\'s specs on average — so the first number '
       'is a weak result and the second is the one worth reading.','',
       '## Reading an image','',
       'Each circuit is drawn two ways, and each fault is drawn the same two ways again with the '
       'break marked.','',
       '**The schematic** uses standard symbols: a supply rail along the top, ground along the '
       'bottom, PMOS devices above and NMOS below, signal running left to right. Rounded tags are '
       'named nets — two tags with the same name are the same wire, which is what keeps a '
       'twenty-four-transistor amplifier free of crossing lines. Device labels carry W/L in '
       'micrometres and the multiplier.','',
       'Only the *placement* of devices in those schematics was chosen by hand. Every pin, every '
       'net and every wire is read out of the netlist when the image is built, and a checker then '
       'reads the finished drawing back and refuses it unless it matches: same devices, same nets '
       'on the same terminals, and no piece of a net left drawn joined to nothing. The schematics '
       'are therefore as trustworthy as the netlists.','',
       'Every schematic is SVG, so it is vector: open it on its own and it stays sharp at any '
       'zoom. The wide ones — `fan_smc`, `lb_opamp_47_9`, `ref_R1_bandgap` — are worth opening '
       'rather than reading inline.','',
       '**The connectivity graph** is the same circuit with no placement decision at all: every '
       'device is a box, every net an ellipse, every edge labelled with its terminal role. It is '
       'the mechanical view, useful when you want to check the schematic rather than read it.','',
       'On a fault page, red marks what changed, a deleted device stays in place in grey and '
       'dashed with a ✗, and a moved terminal shows the net it is on now with the net it left '
       'beneath it. Those marks come from diffing the faulty netlist against the reference, not '
       'from the patch text, and the build fails if the diff disagrees with the targets recorded '
       'for that instance.','',
       'Response plots are built from simulation output captured when the dataset was generated. '
       'Nothing was re-simulated to make this release, so every curve matches the frozen data.','',
       '## Running the circuits yourself','',
       'You do not need a simulator to check the dataset — `verify.py` does that with pure '
       'Python. You do need one to re-measure the circuits.','',
       'Each circuit ships its `dut.spice`, `params.cir`, `testbench.cir`, `spec.json` and '
       '`evaluator.py`. It does **not** ship a PDK: the SKY130 model libraries are far larger '
       'than this release. The `.lib` line in every `testbench.cir` therefore reads '
       '`{PDK_LIB}`, and you substitute the library yourself. Each circuit names which of the '
       'two it needs, at the top of its testbench and in its `spec.json`:','',
       '| PDK | where it comes from |','|---|---|',
       '| pinned SKY130 open_pdks 54435919 | `sky130A/libs.tech/ngspice/sky130.lib.spice`, corner `tt` |',
       '| LOADBench continuous SKY130 | `reduced_sky130_combined/sky130.lib.spice`, corner `tt` |','',
       'The original paths were removed deliberately: they named the machine and the account '
       'this release was built on, and a dataset meant to be handed to someone else should carry '
       'neither.','',
       '## Licences','',
       'Circuit provenance is recorded per circuit in `circuits/<id>/README.md`. LOADBench designs '
       'are CC-BY-4.0 (doi 10.5281/zenodo.21759759); four circuits (`filter_F1`, `filter_F2`, '
       '`bias_B1`, `ref_R1`) are project-authored with limits derived from design equations. '
       'Two different SKY130 PDKs are used across the set and each circuit names which.','']
    (OUT/'README.md').write_text('\n'.join(L))
    # ---- CIRCUITS.md
    L=['# The circuits','',
       'Ten analog circuits across four families. Each passed every specification at all nine '
       'supply/temperature points before any fault was injected.','',
       '| circuit | family | devices | faults | what it is |','|---|---|---|---|---|']
    for cid in sorted({r['circuit'] for r in allrows}):
        c=Circuit(cid); s=c.spec
        d,n,_=netlist.parse((c.ref/'dut.spice').read_text())
        k=len([r for r in allrows if r['circuit']==cid])
        one=DESCRIBE.get(s['family'],'').split('.')[0]+'.'
        L.append(f"| [`{cid}`](circuits/{cid}/) | {s['family'].replace('_',' ')} | "
                 f"{len(d)} | {k} | {one} |")
    # No development/held-out section: this release is ONE dataset. The per-circuit split is
    # still recorded in each circuit's spec.json for anyone reproducing the earlier two-sided
    # evaluation, but the dataset shipped here is not divided.
    L+=['','## Shared sub-circuits','',
        'Some circuits embed others, so they are not independent designs:','',
        '- `filter_F1` embeds two copies of `lb_opamp_1_1`.',
        '- `filter_F2` embeds three copies of `lb_opamp_43_9`.',
        '- `lb_opamp_1_1` (3 nfet / 5 pfet) and `lb_opamp_8_7` (5 nfet / 3 pfet) are exact '
        'complementary duals, checked by device census.','']
    (OUT/'CIRCUITS.md').write_text('\n'.join(L))
    return ops,cat

def write_faults_doc(man,allrows,ops):
    import collections
    t=man['totals']
    per=collections.defaultdict(lambda:collections.Counter())
    for r in allrows:
        for o in r['operators']: per[o][r['circuit']]+=1
    L=['# How the faults are made','',
       'Three things decide what breaks: **which operator** is applied, **which element** it is '
       'applied to, and **whether two operators are stacked**. This page is the whole space.','',
       '## The operators','',
       'Each operator edits exactly one line, so every fault is a single-line change that can be '
       'undone exactly. That is what makes the dataset reversible.','']
    for k,(title,expl) in OPS.items():
        n=sum(per[k].values())
        if not n: continue
        cat={'param_scale':'parameter','device_param':'parameter','inline_param':'parameter',
             'passive_scale':'parameter','break_match':'parameter','pin_swap':'connectivity',
             'rewire':'connectivity','passive_rewire':'connectivity','remove':'structural',
             'passive_remove':'structural','type_swap':'structural'}[k]
        L+=[f"### {title}",'',f"*category:* **{cat}** — *instances in the dataset:* **{n}** "
            f"across {len(per[k])} circuits",'',expl,'']
    L+=['## How a target is chosen','',
        'Two strategies run on every circuit, and they are deliberately different in kind.','',
        '### Rule-based — aimed by hand','',
        'Seven rules look for the elements an engineer would suspect first, identifying them by '
        'their role in the netlist rather than by name:','',
        '| rule | what it looks for | what it does |','|---|---|---|',
        '| `rb1` | the input-pair device (its gate is on `in1`) | shrink its width to 5% |',
        '| `rb2` | a sizing alias shared by a matched pair | replace it with a differing literal |',
        '| `rb3` | the output device (its drain is on `out`) | swap drain with gate |',
        '| `rb4` | a diode-connected device (drain tied to gate) | delete it |',
        '| `rb5` | the first capacitor | scale it ×4 |',
        '| `rb6` | the first resistor | scale it ×0.25 |',
        '| `rb7` | the last passive | delete it |','',
        'A rule that finds nothing is skipped, which is why flat decks and `fan_smc` produce fewer '
        'rule-based faults than the LOADBench op-amps — the role names those rules key on are a '
        'LOADBench convention.','',
        '### Fuzzing — randomised, seeded, reproducible','',
        'The fuzzer draws a category uniformly from parameter / connectivity / structural, then '
        'draws an element. With probability 0.45 it targets the passive network instead of a '
        'transistor, where the circuit has passives. Parameter factors come from a fixed set '
        '(×0.1, ×0.25, ×4, ×10 for devices; ×0.1, ×0.3, ×3, ×10 for passives). Every combination '
        'it has already tried is remembered and never repeated, and it gives up after 400 attempts '
        'rather than loop forever.','',
        'The generator is seeded (`random.Random(2026)`), so the same code produces the same '
        'dataset. Fuzzing is not there to find *better* faults than the rules — it is there to '
        'cover the elements no rule names, and to be a fair sample rather than a curated one.','',
        '### Combined faults — two edits, chained','',
        'A combined fault stacks two single faults that already passed the operators. The rules '
        'are strict:','',
        '- both edits must land in the **same file**;',
        '- they must touch **different elements** — two edits to one device is still one fault site;',
        '- part 2 is **regenerated against the netlist part 1 already changed**, so the pair is a '
        'real sequence and not two independent edits that happen to be bundled;',
        '- the parts are **hash-chained**: part 1\'s output hash must equal part 2\'s input hash. '
        'Reversal replays them backwards and checks the reference comes back.','',
        'Chaining is why combined faults are the least efficient to generate — stacking two edits '
        'roughly doubles the chance of producing a netlist the simulator refuses.','',
        '## The permutations, in numbers','',
        'Per circuit the generator asks for: the rule-based set (up to 7, whichever rules match), '
        '6 or 7 fuzzed candidates, and 3 combined. Every candidate is then put through the four '
        'acceptance gates.','',
        '| generated by | candidates | retained | acceptance |','|---|---|---|---|']
    for m,v in sorted(t['acceptance_by_method'].items()):
        L.append(f"| {m.replace('_',' ')} | {v['candidates']} | {v['retained']} | "
                 f"**{round(v['acceptance_rate']*100)}%** |")
    tot_c=sum(v['candidates'] for v in t['acceptance_by_method'].values())
    L+=[f"| **total** | **{tot_c}** | **{t['instances']}** | **{round(t['instances']/tot_c*100)}%** |",'',
        'Why they differ: rule-based injection is aimed at elements known to matter, so four in '
        'five land. Fuzzing pays for its coverage — about two in five of its candidates either '
        'still meet every spec or will not simulate. Combined faults are hardest of all, and '
        'notably **none** of them were rejected for still passing: two faults always break '
        'something, the question is only whether the result still runs.','',
        '### Why candidates were rejected','','| reason | count |','|---|---|']
    for k,v in sorted(t['rejections'].items()): L.append(f"| {k} | {v} |")
    L+=['','| method | reason | count |','|---|---|---|']
    for k,v in sorted(t['rejections_by_method'].items()):
        m,_,reason=k.partition('/')
        L.append(f"| {m.replace('_',' ')} | {reason} | {v} |")
    L+=['','## Operator coverage per circuit','',
        'Which operators actually produced a retained instance on each circuit. Blank means that '
        'operator never applied there — usually because the circuit has no element of that kind.','']
    cids=sorted({r['circuit'] for r in allrows})
    used=[k for k in OPS if sum(per[k].values())]
    L+=['| circuit | '+' | '.join(k.replace('_',' ') for k in used)+' |',
        '|---|'+'---|'*len(used)]
    for c in cids:
        L.append(f"| `{c}` | "+' | '.join(str(per[k][c]) if per[k][c] else '' for k in used)+' |')
    L+=['','## Difficulty','',
        'Assigned from data already recorded, with no extra simulation:','',
        '| tier | rule | instances |','|---|---|---|',
        f"| easy | every spec fails, or the amplifier is grossly dead (gain below 0 dB) | {t['by_difficulty'].get('easy')} |",
        f"| medium | several specs fail | {t['by_difficulty'].get('medium')} |",
        f"| hard | exactly one spec fails while the rest still look healthy | {t['by_difficulty'].get('hard')} |",'',
        'Difficulty measures **how loud the failure is, not how many faults there are**. A '
        'two-fault instance usually breaks everything at once and lands in *easy*: it is harder to '
        'diagnose completely, because both edits must be found, but easier to notice. Those are '
        'different axes and the dataset keeps them apart.','',
        '## Where faults show up across the nine points','',
        'Every instance was re-run over all nine supply/temperature points, so each one records '
        '*where* it fails:','','| conditions failing | instances |','|---|---|']
    hist=collections.Counter(r['conditions_failing'] for r in allrows if r['conditions_failing'])
    for k in sorted(hist,reverse=True): L.append(f"| {k} of 9 | {hist[k]} |")
    corner=[r for r in allrows if r['conditions_failing'] and r['conditions_failing']<9]
    L+=['',f"**{len(corner)} instances are corner-dependent** — they pass at some of the nine "
        'points and fail at others. Every one of them is a **parameter** fault:','']
    for r in sorted(corner,key=lambda x:(x['circuit'],x['name'])):
        L.append(f"- `{r['circuit']}` / `{r['name']}` — fails at {r['conditions_failing']}/9")
    L+=['','Structural, connectivity and combined faults fail everywhere. Breaking a connection or '
        'deleting a device is not a marginal effect; mis-sizing a transistor is. This is the '
        'measured reason the dataset is graded at nine points rather than one.','']
    (OUT/'HOW-FAULTS-ARE-MADE.md').write_text('\n'.join(L))

BSD3_ANALOGGYM = """BSD 3-Clause License

Copyright (c) 2024, CODA-Team

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its
   contributors may be used to endorse or promote products derived from
   this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE."""

def write_legal(man):
    """LICENSE and NOTICE. Generated here because main() wipes the output directory, so a file
    added by hand would vanish on the next build.

    Attribution is not decoration: LOADBench is CC-BY-4.0, which requires naming the source,
    linking the licence AND stating that changes were made -- and injecting faults is a change.
    AnalogGym is BSD-3-Clause, which requires its copyright notice and licence text to travel
    with any redistribution, so the text is reproduced in full below.
    """
    lb=sorted(c for c,v in man['circuits'].items()
              if 'loadbench' in json.dumps(v).lower() or c.startswith('lb_opamp'))
    (OUT/'LICENSE').write_text(f"""\
Circuit-debugging benchmark -- licence
======================================

The parts of this dataset authored by the project -- the fault generator, the
reversible patches, the schematics and their renderer, the specifications,
the evaluators, the documentation and this packaging -- are released under

    Creative Commons Attribution 4.0 International (CC BY 4.0)
    https://creativecommons.org/licenses/by/4.0/
    Legal code: https://creativecommons.org/licenses/by/4.0/legalcode

You may share and adapt this material, including commercially, provided you
give appropriate credit, link to the licence, and indicate if changes were
made.

This licence covers the project's own contributions ONLY. Several circuits
come from third parties under their own terms, and two of those terms impose
conditions on anyone who redistributes this dataset further. See NOTICE.md,
which is part of this distribution.

No SKY130 process models are redistributed here. Every testbench refers to
them through the placeholder {{PDK_LIB}}; you supply your own copy. See
README.md.

NO WARRANTY. These circuits are a research artefact, not qualified silicon.
""")

    rows=[]
    for cid in sorted(man['circuits']):
        s=json.loads((Circuit(cid).ref/'spec.json').read_text()).get('source',{})
        rows.append((cid,s.get('dataset','project-authored'),s.get('licence','see below')))
    tbl='\n'.join(f'| `{c}` | {d} | {l} |' for c,d,l in rows)

    (OUT/'NOTICE.md').write_text(f"""\
# Third-party notices

This dataset contains material from the sources below. Redistributing it
means carrying these notices with it.

| circuit | source | licence |
|---|---|---|
{tbl}

## LOADBench — CC BY 4.0

{len(lb)} circuits ({', '.join('`'+c+'`' for c in lb)}) are taken from LOADBench.

- DOI: 10.5281/zenodo.21759759
- Licence: Creative Commons Attribution 4.0 International
  <https://creativecommons.org/licenses/by/4.0/>

**Changes were made.** Every one of these circuits has been modified by this
project: reversible faults were injected into copies of the netlists, and the
unmodified reference is kept alongside each fault so the change is visible.
`filter_F1_sallen_key_lp4` and `filter_F2_tow_thomas` are project-authored
networks that *instantiate* LOADBench op-amps as a block, and are therefore
also derivative works of LOADBench material.

CC BY 4.0 requires that this attribution, the licence link and this statement
of changes accompany any further distribution.

## AnalogGym / Open-Source Analog Circuit Sizing Benchmark Suite — BSD 3-Clause

`fan_smc` is derived from the Open-Source Analog Circuit Sizing Benchmark
Suite, upstream `CODA-Team/AnalogGym`, revision
`e8308aa273c1a6737a5dee89178c4d48270ff87e`. `ref_R1_bandgap` is a
project-authored circuit corrected from that suite's `sky130_bgr` topology.

BSD 3-Clause requires the copyright notice, the conditions and the disclaimer
to be retained in redistributions. They are reproduced here in full:

```
{BSD3_ANALOGGYM}
```

## SKY130 PDK — Apache 2.0

The circuits are written against SkyWater SKY130 device models, which are
licensed under Apache 2.0 by SkyWater Technology and Google.

**No model files are redistributed in this dataset.** Each testbench refers to
them through the `{{PDK_LIB}}` placeholder, which you point at your own copy.
See README.md for which models each circuit expects.

## ngspice

Simulated with ngspice 45.2 (<https://ngspice.sourceforge.io/>), which is not
redistributed here. ngspice is licensed under the BSD 3-Clause licence, with
some parts under the GNU LGPL.

## Project-authored circuits

`bias_B1_beta_multiplier`, `ref_R1_bandgap`, `filter_F1_sallen_key_lp4` and
`filter_F2_tow_thomas` were implemented by the project from textbook
topologies and design equations, with provenance recorded in each circuit's
README. They fall under the CC BY 4.0 licence in LICENSE, subject to the
LOADBench and AnalogGym notices above where they build on that material.
""")
    return ['LICENSE','NOTICE.md']


def main():
    man=json.loads((S4/'DATASET-MANIFEST.json').read_text())
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    allrows=[]
    for cid in sorted(man['circuits']):
        rows=build_circuit(cid,man)
        allrows+=rows
        print(f'  {cid:28s} {len(rows):3d} faults')
    ops,cat=write_top(man,allrows)
    write_legal(man)
    write_faults_doc(man,allrows,ops)
    print('  rendering schematics ...')
    import subprocess
    r=subprocess.run([sys.executable,str(ROOT/'schematic-build/build_schematics.py')],
                     capture_output=True,text=True)
    print('  '+r.stdout.strip().replace('\n','\n  '))
    if r.returncode: print(r.stderr); raise SystemExit('schematics did not verify')
    print(f'\n{len(allrows)} instances written to {OUT}')
    # A page may omit one device's explanation when no role has been written for it. That
    # is recorded, never silent: say so here, and leave the list in the release so a reader
    # of the dataset sees the same gap we do.
    import why as _why
    gaps = _why.gap_report()
    if gaps:
        print('\n  EXPLANATION GAPS')
        for line in gaps: print('  ' + line)
        (OUT/'EXPLANATION-GAPS.txt').write_text('\n'.join(gaps) + '\n')
    else:
        print('  every device a fault touches has a written role')
    if netlist.STRAIGHT_EDGE_FALLBACKS:
        n=len(netlist.STRAIGHT_EDGE_FALLBACKS)
        print(f'\n  {n} graph(s) drawn with straight edges: graphviz 2.43 crashes on them')
        print('  with curved edges. Same graph, same nodes and edges; only the lines differ.')
        for f in netlist.STRAIGHT_EDGE_FALLBACKS: print('    '+f)
if __name__=='__main__': main()
