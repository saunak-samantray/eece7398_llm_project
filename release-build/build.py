#!/usr/bin/env python3
"""Assemble dataset-release/ from the frozen dataset. Reads only what is already on disk."""
import json,re,sys,shutil,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=next(d for d in HERE.parents if (d/'dataset-build').is_dir())
S4=ROOT/'dataset-build/stage4-faults'
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(S4)); sys.path.insert(0,str(S4.parent))
sys.path.insert(0,str(ROOT/'dataset-build/stage5-eval'))
import netlist,plots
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

def build_circuit(cid,man):
    circ=Circuit(cid)
    spec=circ.spec; vis=spec['visible_specs']
    dut=(circ.ref/'dut.spice').read_text(); par=(circ.ref/'params.cir').read_text()
    cdir=OUT/'circuits'/cid
    (cdir/'reference').mkdir(parents=True,exist_ok=True)
    for f in ('dut.spice','params.cir','spec.json','testbench.cir','evaluator.py'):
        if (circ.ref/f).exists(): shutil.copy2(circ.ref/f,cdir/'reference'/f)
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
    for inst in circ.instances():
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
    write_fault_readme(cid,inst,kinds,hdev,hnet,vis,fdir)
    return dict(circuit=cid,name=name,category=inst['category'],method=inst['generation_method'],
                difficulty=inst['difficulty'],n_faults=inst.get('n_faults',1),
                operators=kinds,targets=[p['target'] for p in parts_of(patch)],
                failing_specs=inst['failing_specs'],target_file=inst['target_file'],
                conditions_failing=(inst.get('grid') or {}).get('conditions_failing'),
                metrics_nominal=inst.get('metrics_nominal'),
                faulty_sha256=patch['faulty_sha256'],reference_sha256=patch['reference_sha256'])

def write_fault_readme(cid,inst,kinds,hdev,hnet,vis,fdir):
    p=inst['patch']; parts=parts_of(p); g=inst.get('grid') or {}
    L=[f"# {inst['name']}",'',
       f"**Circuit** `{cid}` | **category** {inst['category']} | **difficulty** {inst['difficulty']} "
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
    if g:
        L+=[f"Across the nine supply/temperature points it fails at **{g['conditions_failing']} of "
            f"{g['conditions_total']}**"
            +(" — it fails everywhere." if g['fails_everywhere'] else
              " — so a check at nominal alone would not see it at every corner.")+'','![grid](images/grid.png)','']
    L+=['## Images','',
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
       f"**Family** {spec['family'].replace('_',' ')} | **split** {spec['split']} | "
       f"**PDK** {spec['pdk']} | **simulator** {spec['simulator']}",'',
       '## Where this circuit comes from','',
       '| | |','|---|---|']
    for k,v in src.items(): L.append(f"| {k} | {v} |")
    L+=['','## What it is','',describe(cid,spec,devs,subs),'',
        '## Topology','','![topology](images/topology.svg)','',
        f"Rendered from `reference/dut.spice`: **{len(devs)} devices** across **{len(nets)} nets**"
        +(f", with ports `{'`, `'.join(ports)}`" if ports else " (flat deck, no subcircuit ports)")+'.',
        'Boxes are devices, ellipses are nets, edge labels are terminal roles. Supply nets are',
        'pinned to the top of the drawing and ground to the bottom. This is a connectivity graph',
        'drawn from the netlist, not a hand-drawn schematic — the project has no schematic source.','']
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
        extra=(f" This circuit instantiates `{s}` as a block; a fault inside that block is "
               f"literally the same netlist as the standalone op-amp task, which is why the two "
               f"are pinned to the same side of the development/held-out split.")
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
       '| `dataset.json` | every instance, machine-readable |',
       '| `verify.py` | checks the whole release with pure Python — no simulator needed |','',
       '## Check it yourself','','```bash','python3 verify.py','```','',
       f"It re-applies all {t['instances']} patches to the references shipped here, confirms both "
       'SHA-256 hashes, reverses each one and confirms the reference comes back identical.','',
       '## The numbers','',
       '| | |','|---|---|',
       f"| circuits | {t['circuits']} |",
       f"| fault instances | {t['instances']} |",
       f"| split | {t['by_split']['development']} development / {t['by_split']['held_out']} held-out |",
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
       '## Reading an image','',
       'Circuit pictures are **connectivity graphs rendered from the netlist** — boxes are devices, '
       'ellipses are nets, edge labels are terminal roles (D/G/S/B), supplies sit at the top and '
       'ground at the bottom. They are not hand-drawn schematics; this project has no schematic '
       'source, and presenting a generated layout as one would misrepresent it.','',
       'Response plots are built from simulation output captured when the dataset was generated. '
       'Nothing was re-simulated to make this release, so every curve matches the frozen data.','',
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
       '| circuit | family | split | devices | faults | what it is |','|---|---|---|---|---|---|']
    for cid in sorted({r['circuit'] for r in allrows}):
        c=Circuit(cid); s=c.spec
        d,n,_=netlist.parse((c.ref/'dut.spice').read_text())
        k=len([r for r in allrows if r['circuit']==cid])
        one=DESCRIBE.get(s['family'],'').split('.')[0]+'.'
        L.append(f"| [`{cid}`](circuits/{cid}/) | {s['family'].replace('_',' ')} | {s['split']} | "
                 f"{len(d)} | {k} | {one} |")
    L+=['','## Why the split is drawn where it is','',
        'Circuits that share a netlist cannot sit on opposite sides of the development/held-out '
        'line, or the held-out set would not be held out:','',
        '- `filter_F1` embeds two copies of `lb_opamp_1_1`; both are **development**.',
        '- `filter_F2` embeds three copies of `lb_opamp_43_9`; both are **held-out**.',
        '- `lb_opamp_1_1` (3 nfet / 5 pfet) and `lb_opamp_8_7` (5 nfet / 3 pfet) are exact '
        'complementary duals, checked by device census; both are **development**.','',
        'No group straddles the split.','']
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
    write_faults_doc(man,allrows,ops)
    print(f'\n{len(allrows)} instances written to {OUT}')
if __name__=='__main__': main()
