#!/usr/bin/env python3
"""Parse a SPICE netlist well enough to draw it, and render it with graphviz.

This is NOT a schematic extractor. It produces a connectivity graph: devices are boxes, nets are
ellipses, and an edge means "this device terminal is on this net". Every caption that uses these
images says so. Inferring a human schematic layout from a netlist is a different problem and
guessing at one would misrepresent the source.
"""
import re,subprocess
from pathlib import Path

SUPPLY={'vdd','vdda','vcc','sourcepmos','vpwr','vddio'}
GROUND={'0','gnd','gnda','vss','sourcenmos','vgnd'}
# MOSFET terminal order in SPICE: drain gate source bulk
MOS_PINS=('D','G','S','B')

class Device:
    def __init__(self,name,kind,pins,model=None,value=None,raw=''):
        self.name=name; self.kind=kind; self.pins=pins
        self.model=model; self.value=value; self.raw=raw
    def __repr__(self): return f'<{self.kind} {self.name} {self.pins}>'

def _mos_type(model):
    m=(model or '').lower()
    if 'pfet' in m or 'pmos' in m: return 'pfet'
    if 'nfet' in m or 'nmos' in m: return 'nfet'
    if 'pnp' in m: return 'pnp'
    if 'npn' in m: return 'npn'
    if 'res' in m: return 'res'
    if 'cap' in m: return 'cap'
    if 'diode' in m: return 'diode'
    return 'dev'

def _cards(lines):
    """Split a deck into (top_level_cards, {subckt_name: (ports, cards)})."""
    top=[]; subs={}; cur=None
    for ln in lines:
        s=ln.strip()
        if s.lower().startswith('.subckt'):
            t=s.split(); cur=t[1]; subs[cur]=(t[2:],[]); continue
        if s.lower().startswith('.ends'): cur=None; continue
        if not s or s.startswith(('*','+','.')): continue
        (subs[cur][1] if cur else top).append(s)   # stripped: cards may be indented
    return top,subs

def _devices(cards,subckt_names=()):
    devs=[]
    for ln in cards:
        t=ln.split()
        if not t: continue
        name=t[0]
        if name.upper().startswith('X'):
            kv=[i for i,x in enumerate(t) if '=' in x]
            end=kv[0] if kv else len(t)
            if end-1 < 2: continue
            model=t[end-1]; pins=t[1:end-1]
            kind='sub' if model in subckt_names else _mos_type(model)
            if kind in ('nfet','pfet') and len(pins)!=4: kind='dev'
            devs.append(Device(name,kind,pins,model=model,raw=ln))
        elif re.match(r'(?i)^[RCL]\w*\s',ln) and len(t)>=4:
            devs.append(Device(name,{'r':'res','c':'cap','l':'ind'}[name[0].lower()],
                               t[1:3],value=t[3],raw=ln))
        elif re.match(r'(?i)^[IV]\w*\s',ln) and len(t)>=3:
            devs.append(Device(name,'src',t[1:3],value=' '.join(t[3:]),raw=ln))
    return devs

def parse(dut_text):
    """Return (devices, nets, ports) for the circuit the DUT actually presents.

    A LOADBench op-amp IS a .subckt, so its body is the circuit. A filter is a top-level
    network that INSTANTIATES such a subckt, so the top level is the circuit and the op-amp
    appears as one block. Reading the subckt body in that case would draw the wrong circuit.
    """
    lines=dut_text.splitlines()
    top,subs=_cards(lines)
    if top:
        devs=_devices(top,subckt_names=set(subs)); ports=[]
    else:
        name=next(iter(subs)) if subs else None
        ports,cards=subs[name] if name else ([],[])
        devs=_devices(cards,subckt_names=set(subs))
    nets=sorted({p for d in devs for p in d.pins})
    return devs,nets,ports

def subcircuits(dut_text):
    """Every .subckt definition in the deck: name -> (ports, devices, nets)."""
    _,subs=_cards(dut_text.splitlines()); out={}
    for name,(ports,cards) in subs.items():
        d=_devices(cards,subckt_names=set(subs))
        out[name]=(ports,d,sorted({x for y in d for x in y.pins}))
    return out

def _nid(n): return 'n_'+re.sub(r'\W','_',n)
def _did(n): return 'd_'+re.sub(r'\W','_',n)

STYLE={'nfet':('box','#1f77b4','filled','#dbe9f6'),
       'pfet':('box','#d62728','filled','#fbe0e0'),
       'res' :('box','#7f7f7f','filled','#ededed'),
       'cap' :('box','#2ca02c','filled','#e0f2e0'),
       'ind' :('box','#9467bd','filled','#efe6f7'),
       'src' :('diamond','#8c564b','filled','#f0e6e3'),
       'pnp' :('box3d','#ff7f0e','filled','#fdebd6'),
       'npn' :('box3d','#17becf','filled','#ddf2f5'),
       'diode':('triangle','#bcbd22','filled','#f3f4d9'),
       'sub' :('box3d','#4b0082','filled','#ece6f5'),
       'dev' :('component','#555555','filled','#eeeeee')}

def to_dot(devs,nets,ports,title='',highlight_dev=(),highlight_net=(),caption='',
           hl_colors=None):
    """Build graphviz source. highlight_dev/net are device names / net names to mark."""
    hl_colors=hl_colors or {}
    sup=[n for n in nets if n.lower() in SUPPLY]
    gnd=[n for n in nets if n.lower() in GROUND]
    # Force-directed, not layered. `dot` ranks this graph bipartitely -- every device on one
    # row, every net on the next -- which is unreadable and says nothing about the circuit.
    # neato/sfdp let the topology find its own shape, and an amplifier then actually looks like
    # its stages.
    out=['digraph G {','splines=true;','overlap=prism;','sep="+10";','esep="+4";',
         'graph [fontname="Helvetica",fontsize=11,labelloc=t];',
         'node [fontname="Helvetica",fontsize=9];','edge [fontname="Helvetica",fontsize=7,arrowsize=0.5];']
    if title: out.append(f'label="{title}";')
    for n in nets:
        hl=n in highlight_net
        col=hl_colors.get(('net',n),'#ff7f0e') if hl else ('#444444')
        pen='2.5' if hl else '1'
        if hl: fill='#ffe8cc'
        elif n.lower() in SUPPLY: fill='#ffe0e0'
        elif n.lower() in GROUND: fill='#e2e2e2'
        elif n in ports: fill='#fff6cc'
        else: fill='#ffffff'
        shape='ellipse'
        out.append(f'{_nid(n)} [label="{n}",shape={shape},color="{col}",penwidth={pen},'
                   f'style=filled,fillcolor="{fill}"];')
    for d in devs:
        sh,col,st,fill=STYLE.get(d.kind,STYLE['dev'])
        hl=d.name in highlight_dev
        if hl:
            col=hl_colors.get(('dev',d.name),'#e31a1c'); pen='3.5'; fill='#ffd6d6'
        else: pen='1.2'
        lbl=d.name
        if d.kind in ('nfet','pfet','pnp','npn'): lbl=f'{d.name}\\n{d.kind}'
        elif d.kind=='sub': lbl=f'{d.name}\\n{d.model}'
        elif d.value: lbl=f'{d.name}\\n{d.value}'
        elif d.kind=='dev' and d.model: lbl=f'{d.name}\\n{d.model.split("__")[-1][:22]}'
        out.append(f'{_did(d.name)} [label="{lbl}",shape={sh},color="{col}",penwidth={pen},'
                   f'style="{st}",fillcolor="{fill}"];')
    for d in devs:
        for i,p in enumerate(d.pins):
            role=MOS_PINS[i] if d.kind in ('nfet','pfet') and i<4 else str(i+1)
            hl=d.name in highlight_dev
            col='#e31a1c' if hl else '#777777'
            pen='2.2' if hl else '0.9'
            # gate/source direction only for readability; the graph is undirected in meaning
            out.append(f'{_did(d.name)} -> {_nid(p)} [label="{role}",color="{col}",'
                       f'penwidth={pen},dir=none];')
    if caption:
        safe=caption.replace('"','\\"')
        out.append(f'cap [shape=note,fillcolor="#fffbe6",style=filled,color="#b8a44a",'
                   f'fontsize=9,label="{safe}"];')
    out.append('}')
    return '\n'.join(out)

def engine_for(n_nodes):
    """neato reads best; above ~60 nodes it tangles and sfdp stays legible."""
    return 'neato' if n_nodes<=60 else 'sfdp'

# Graphs that had to be drawn with straight edges. build.py prints this at the end, so a
# picture that differs from the rest is stated in the build output and never silent.
STRAIGHT_EDGE_FALLBACKS=[]

def _run(engine,fmt,out_path,src):
    return subprocess.run([engine,f'-T{fmt}','-o',str(out_path)],input=src,text=True,
                          capture_output=True,timeout=300)

def render(dot_src,out_path,fmt='svg',engine=None):
    """Draw the graph, working around a graphviz crash rather than dying on it.

    graphviz 2.43 corrupts its own heap on some graphs when prism overlap removal runs
    together with curved edges: the same input crashes on roughly half of its runs and
    succeeds on the rest, with a different glibc message each time. It is the drawing
    program failing, not the circuit - the netlist it is given is valid either way.

    So: try a few times, since the crash is intermittent, and if it keeps crashing draw
    that one graph with straight edges, which avoids the bug entirely. Same graph, same
    nodes, same edges; only the curve of the lines differs, and the build says which.
    """
    out_path=Path(out_path); out_path.parent.mkdir(parents=True,exist_ok=True)
    engine=engine or 'neato'
    err=''
    for _ in range(4):
        p=_run(engine,fmt,out_path,dot_src)
        if p.returncode==0: return out_path
        err=p.stderr
    straight=dot_src.replace('splines=true;','splines=line;',1)
    if straight!=dot_src:
        for _ in range(3):
            p=_run(engine,fmt,out_path,straight)
            if p.returncode==0:
                STRAIGHT_EDGE_FALLBACKS.append(str(out_path)); return out_path
            err=p.stderr
    raise RuntimeError(f'dot failed: {err[:300]}')
