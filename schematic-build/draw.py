#!/usr/bin/env python3
"""Turn a parsed netlist plus an authored placement into a schematic.

The placement says which column and row a device sits in. NOTHING else about the drawing
is authored: every pin's net, every wire and every label comes out of the netlist at
render time, and `check.py` reads the result back to prove it.
"""
import sys,hashlib,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'release-build'))
import netlist as NL
import symbols as S

COLW=252; ROWH=176; MARGIN=150

SUPPLY={'vdd','vdda','vcc','sourcepmos','vpwr','vddio'}
GROUND={'0','gnd','gnda','vss','sourcenmos','vgnd'}

PALETTE=['#1f6fb4','#c23b3b','#2a8a3e','#d07d1a','#7a4b8c','#0f8a8a','#a0522d',
         '#4b2e83','#b03060','#556b2f','#2f4f6f','#8b6508']

def netcolour(n):
    n=n.lower()
    if n in SUPPLY or n in GROUND: return '#555555'
    h=int(hashlib.md5(n.encode()).hexdigest()[:8],16)
    return PALETTE[h%len(PALETTE)]

def short(n,limit=22):
    """Long LOADBench net names do not fit a tag. Keep the ends, drop the middle."""
    return n if len(n)<=limit else n[:limit-9]+'…'+n[-8:]

# ---------------------------------------------------------------- pin naming
POLARITY={}

def pinmap(dev):
    """Geometric pin name -> (terminal name, net), for the device as it will be drawn."""
    p=dev.pins; k=dev.kind
    if k in ('nfet','pfet'):
        d,g,s,b=(p+['?']*4)[:4]
        if k=='pfet': return {'top':('source',s),'bot':('drain',d),'gate':('gate',g),'bulk':('bulk',b)}
        return {'top':('drain',d),'bot':('source',s),'gate':('gate',g),'bulk':('bulk',b)}
    if k=='pnp':
        c,b,e=(p+['?']*3)[:3]
        return {'top':('emitter',e),'base':('base',b),'bot':('collector',c)}
    if k=='res' and len(p)==3:
        return {'top':('terminal1',p[0]),'bot':('terminal2',p[1]),'bulk':('bulk',p[2])}
    if k in ('res','cap','ind'):
        return {'top':('terminal1',p[0]),'bot':('terminal2',p[1])}
    if k=='src':
        return {'top':('node+',p[0]),'bot':('node-',p[1])}
    if k=='sub':
        q=(p+['?']*6)[:6]
        inv=POLARITY.get(dev.name.lower(),'in1')      # which input the loop closes onto
        a,b_=(q[1],q[2]) if inv=='in1' else (q[2],q[1])
        na,nb=('in1','in2') if inv=='in1' else ('in2','in1')
        return {'ibias':('ibias',q[0]),'inm':(na,a),'inp':(nb,b_),
                'out':('out',q[3]),'vss':('sourceNmos',q[4]),'vdd':('sourcePmos',q[5])}
    return {f'p{i}':(f'pin{i}',n) for i,n in enumerate(p)}

def opamp_polarity(dev,devs):
    """Which op-amp input the circuit closes its feedback onto. That input is the
    inverting one: the reference circuit is a verified, stable active filter, which a
    positive-feedback connection could not be. Derived here, never assumed."""
    p=(dev.pins+['?']*6)[:6]; in1,in2,out=p[1],p[2],p[3]
    def fed(n):
        if n.lower()==out.lower(): return True
        for d in devs:
            if d is dev or d.kind=='sub': continue
            low=[x.lower() for x in d.pins]
            if n.lower() in low and out.lower() in low: return True
        return False
    if fed(in1) and not fed(in2): return 'in1'
    if fed(in2) and not fed(in1): return 'in2'
    return 'in1'

def symbol_for(dev,ghost=False,colour=None):
    k=dev.kind
    if k in ('nfet','pfet'): return S.mos(k,colour,ghost)
    if k=='res': return S.res(colour,ghost,bulk=len(dev.pins)==3)
    if k in ('cap','ind'): return S.cap(colour,ghost)
    if k=='pnp': return S.pnp(colour,ghost)
    if k=='src': return S.vsrc(colour,ghost) if dev.name.lower().startswith('v') else S.isrc(colour,ghost)
    if k=='sub': return S.opamp(colour,ghost)
    return S.block(90,70,colour,ghost)

# ---------------------------------------------------------------- the drawing
class Drawing:
    def __init__(self):
        self.parts=[]; self.wires=[]; self.record=[]; self.bounds=[1e9,1e9,-1e9,-1e9]
    def add(self,svg): self.parts.append(svg)
    def box(self,x,y,pad=0):
        b=self.bounds
        b[0]=min(b[0],x-pad); b[1]=min(b[1],y-pad); b[2]=max(b[2],x+pad); b[3]=max(b[3],y+pad)
    def wire(self,pts,c=S.INK,w=2.0,dash=None):
        for x,y in pts: self.box(x,y)
        self.add(S._poly(pts,c,w) if not dash else
                 ''.join(S._ln(pts[i][0],pts[i][1],pts[i+1][0],pts[i+1][1],c,w,dash)
                         for i in range(len(pts)-1)))
    def tag(self,x,y,text,net,direction,bad=False,note=None,small=False):
        """A named-net flag: a stub from the pin and a rounded tag carrying the name."""
        c=S.BAD if bad else netcolour(net)
        size=8 if small else 9.5
        t=short(text); w=max(26,len(t)*size*0.62+12); h=16 if small else 18
        dx,dy={'up':(0,-26),'down':(0,26),'left':(-26,0),'right':(26,0)}[direction]
        ex,ey=x+dx,y+dy
        self.add(S._ln(x,y,ex,ey,c,1.6))
        if direction=='up':    bx,by=ex-w/2,ey-h
        elif direction=='down':bx,by=ex-w/2,ey
        elif direction=='left':bx,by=ex-w,ey-h/2
        else:                  bx,by=ex,ey-h/2
        self.add(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{w:.1f}" height="{h}" rx="{h/2}" '
                 f'fill="#ffffff" stroke="{c}" stroke-width="{2.0 if bad else 1.3}"/>')
        self.add(S._txt(bx+w/2,by+h-5,t,c,size,'middle','bold' if bad else 'normal'))
        self.box(bx,by); self.box(bx+w,by+h)
        if note:
            ny=by-5 if direction=='up' else by+h+11
            self.add(S._txt(bx+w/2,ny,note,S.BAD,8.5,'middle','bold'))
            self.box(bx+w/2,ny+4)
    def svg(self,title,caption,legend=()):
        x0,y0,x1,y1=self.bounds
        x0-=40; y0-=60; x1+=40; y1+=40
        cap_h=22*len(caption.split('\n')) if caption else 0
        leg_h=20 if legend else 0
        w=x1-x0; h=y1-y0+cap_h+leg_h
        out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.0f} {y0:.0f} {w:.0f} {h:.0f}" '
             f'width="{min(1500,w):.0f}" role="img">',
             f'<rect x="{x0:.0f}" y="{y0:.0f}" width="{w:.0f}" height="{h:.0f}" fill="#ffffff"/>',
             S._txt(x0+20,y0+30,title,S.INK,16,'start','bold')]
        out+=self.parts
        yy=y1+6
        for i,(txt,col) in enumerate(legend):
            out.append(S._txt(x0+20+i*210,yy+10,txt,col,9.5,'start','bold'))
        if legend: yy+=leg_h
        for i,line in enumerate(caption.split('\n') if caption else []):
            out.append(S._txt(x0+20,yy+16+i*15,line,'#444444',10,'start'))
        out.append('</svg>')
        return '\n'.join(out)

# ---------------------------------------------------------------- parameters
def load_params(path):
    """`.param` definitions with aliases resolved -> name -> (value, alias).

    Handles both styles in this dataset: one assignment per `.param` line, and a
    `.PARAM` card continued over `+` lines with several assignments on each.
    """
    raw={}
    if path and Path(path).exists():
        lines=[]
        for ln in Path(path).read_text().splitlines():
            t=ln.strip()
            if not t: continue
            if t.startswith('+') and lines: lines[-1]+=' '+t[1:]
            else: lines.append(t)
        for ln in lines:
            if not ln.lower().startswith('.param'): continue
            for m in re.finditer(r"([A-Za-z_]\w*)\s*=\s*('[^']*'|\"[^\"]*\"|\S+)",ln[6:]):
                raw[m.group(1)]=m.group(2).strip("'\"")
    out={}
    for k in raw:
        seen=[]; v=raw[k]
        while v in raw and v not in seen:
            seen.append(v); v=raw[v]
        out[k]=(v, seen[-1] if seen else None)
    return out

def param_value(tok,params):
    """Resolve `{param_x}`, `param_x`, `4*SOME_PARAM` or a literal to (display, alias)."""
    t=str(tok).strip().strip("'\"").strip('{}')
    if t in params: return params[t]
    sub=t; hit=None
    for k in sorted(params,key=len,reverse=True):
        if re.search(r'\b'+re.escape(k)+r'\b',sub):
            sub=re.sub(r'\b'+re.escape(k)+r'\b',params[k][0],sub); hit=hit or params[k][1] or k
    if sub!=t and re.fullmatch(r'[\d.eE+\-*/() ]+',sub):
        try: return (f'{eval(sub,{"__builtins__":{}},{}):g}',hit)
        except Exception: pass
    return (t,None)

def size_label(dev,params=None):
    params=params or {}
    if dev.kind in ('nfet','pfet'):
        kv={}
        for x in dev.raw.split():
            if '=' in x:
                k,v=x.split('=',1)
                if k.lower() in ('w','l','m'): kv[k.lower()]=v
        if not kv.get('w'): return '',None
        w,aw=param_value(kv['w'],params); l,_=param_value(kv.get('l','') or '',params)
        m,_=param_value(kv.get('m','1'),params)
        s=f'{plain(w)}/{plain(l)}' if l else plain(w)
        if plain(m) not in ('1',''): s+=f' \u00d7{plain(m)}'
        return s,aw
    if dev.kind in ('res','cap','ind','src') and dev.value:
        v,a=param_value(dev.value,params); return num(v),a
    return '',None

def plain(v):
    """Device geometry is in micrometres; an SI prefix on 0.66 helps nobody."""
    v=str(v).strip().strip("'\"").strip('{}')
    try: return f'{float(v):g}'
    except ValueError: return v if len(v)<=14 else v[:7]+'\u2026'+v[-5:]

def num(v):
    v=str(v).strip().strip("'\"").strip('{}')
    if v.lower().startswith('dc '): v=v[3:].strip()
    try: f=float(v)
    except ValueError: return v if len(v)<=16 else v[:8]+'\u2026'+v[-6:]
    if f==0: return '0'
    for u,sc in (('f',1e-15),('p',1e-12),('n',1e-9),('u',1e-6),('m',1e-3),
                 ('',1.0),('k',1e3),('M',1e6),('G',1e9)):
        if sc<=abs(f)<sc*1000: return f'{f/sc:.4g}{u}'
    return f'{f:g}'

def owner_of(param):
    """`param_wNormalTransistorNmos4` -> `XNormalTransistorNmos4`, when that is what it is."""
    if not param or not param.startswith('param_'): return None
    rest=param[len('param_'):]
    return 'X'+rest[1:] if rest[:1] in 'wlmc' else None

# ---------------------------------------------------------------- stack mode
def render(devs,lay,title,caption,marks=None,ghosts=(),legend=(),params=None):
    """marks: device name -> {'kind':..., 'pins':{geometric_pin:(old,new)}, 'note':str}

    Returns (svg, report). The report is what check.py reads back: every device drawn,
    every pin's net, and how that pin was connected.
    """
    marks=marks or {}; params=params or {}
    global COLW,ROWH
    COLW=lay.get('colw',252); ROWH=lay.get('rowh',176)
    POLARITY.clear()
    for x in list(devs)+list(ghosts):
        if x.kind=='sub': POLARITY[x.name.lower()]=opamp_polarity(x,devs)
    d=Drawing()
    by={x.name.lower():x for x in devs}
    rail_top=lay.get('rail_top'); rail_bot=lay.get('rail_bot')
    cols=lay.get('cols',[]); extra=lay.get('extra',[])
    # the ground rail must sit under the LOWEST device, wherever it was placed
    maxrow=max([len(c['devs'])-1 for c in cols]+[0]+[e['row'] for e in extra])
    minrow=min([0]+[e['row'] for e in extra])
    def xy(col,row): return MARGIN+col*COLW, MARGIN+row*ROWH

    placed=[]
    for ci,c in enumerate(cols):
        for ri,nm in enumerate(c['devs']):
            if nm is not None: placed.append((nm,ci,ri,c))
    for e in extra: placed.append((e['dev'],e['col'],e['row'],e))

    ghost_by={g.name.lower():g for g in ghosts}
    drawn={}; rail_y=MARGIN+minrow*ROWH-128; gnd_y=MARGIN+maxrow*ROWH+140

    for nm,ci,ri,cfg in placed:
        dev=by.get(nm.lower()); ghost=False
        if dev is None:
            dev=ghost_by.get(nm.lower())
            if dev is None: raise KeyError(f'{nm} is placed but is in neither netlist')
            ghost=True
        mk=marks.get(nm.lower(),{})
        bad=(not ghost) and mk.get('kind') in ('param','type','rewire','swap')
        sym=symbol_for(dev,ghost=ghost,colour=S.BAD if bad else None)
        x,y=xy(ci,ri); rot=cfg.get('rot',0) if 'dev' in cfg else 0
        g,pins=S.place(sym,x,y,rot=rot)
        d.add(g); d.box(x-sym.w/2,y-sym.h/2); d.box(x+sym.w/2,y+sym.h/2)
        drawn[nm.lower()]=(dev,ghost,x,y,pins,sym)
        col=S.GHOST if ghost else (S.BAD if bad else S.INK)
        top=y-sym.h/2
        d.add(S._txt(x,top-30,dev.name+('  \u2715 REMOVED' if ghost else ''),col,10.5,'middle','bold'))
        sz,alias=size_label(dev,params)
        if sz: d.add(S._txt(x,top-18,sz,S.GHOST if ghost else '#666666',9))
        own=owner_of(alias)
        if own and own.lower()!=dev.name.lower():
            d.add(S._txt(x,top-7,'matched to '+own,'#8a8a8a',8,'middle','normal','italic'))
        d.box(x,top-34)
        if ghost: d.add(S.cross(x,y))
        if mk.get('note'):
            d.add(S._txt(x,y+sym.h/2+18,mk['note'],S.BAD,9,'middle','bold')); d.box(x,y+sym.h/2+24)

    prime(drawn)
    # ---- decide what every pin does, before drawing any of it
    plan=[]
    for nm,ci,ri,cfg in placed:
        dev,ghost,x,y,pins,sym=drawn[nm.lower()]
        pm=pinmap(dev); mk=marks.get(nm.lower(),{})
        src_net=next((n for g,(t,n) in pm.items() if t=='source'),None)
        for gname,(term,net) in pm.items():
            if gname not in pins: continue
            low=net.lower(); bad=gname in mk.get('pins',{}); how='free'
            if gname in ('top','vdd') and rail_top and low==rail_top.lower(): how='rail_top'
            elif gname in ('bot','vss','coll','base') and (low in GROUND or (rail_bot and low==rail_bot.lower())): how='rail_bot'
            elif gname=='bulk' and src_net and low==src_net.lower() and not bad: how='bulk_tie'
            elif gname=='top':
                up=neighbour(placed,ci,ri,-1)
                if up and _NETCACHE[up].get('bot','').lower()==low: how='stack_up'
            elif gname=='bot':
                dn=neighbour(placed,ci,ri,+1)
                if dn and _NETCACHE[dn].get('top','').lower()==low: how='stack_down'
            plan.append(dict(dev=nm.lower(),pin=gname,term=term,net=net,how=how,bad=bad,
                             pos=pins[gname],ghost=ghost,mk=mk,ci=ci,ri=ri))

    # An authored wire is only drawn if the netlist in front of us still puts those two
    # pins on one net. In the reference that is a hard error; under a fault it means the
    # fault broke that very connection, so the wire goes and the pins get named flags.
    good=[]
    for a,b in lay.get('wires',[]):
        da,pa=a.split('.'); db,pb=b.split('.')
        na=pinmap(drawn[da.lower()][0])[pa][1]; nb=pinmap(drawn[db.lower()][0])[pb][1]
        if na.lower()==nb.lower(): good.append((a,b))
        elif not marks:
            raise ValueError(f'layout asks for a wire {a}-{b}, but the netlist has them on {na} and {nb}')
    wired_pins={(x.split('.')[0].lower(),x.split('.')[1]) for w in good for x in w}
    edges=[]
    # ---- draw the wires
    for p in plan:
        px,py=p['pos']; ink=S.GHOST if p['ghost'] else S.INK
        if p['how']=='rail_top':
            d.wire([(px,py),(px,rail_y)],ink); d.add(S.dot(px,rail_y,ink))
            edges.append(((p['dev'],p['pin']),('#rail_top','')))
        elif p['how']=='rail_bot':
            d.wire([(px,py),(px,gnd_y)],ink); d.add(S.dot(px,gnd_y,ink))
            edges.append(((p['dev'],p['pin']),('#rail_bot','')))
        elif p['how']=='bulk_tie':
            dev,_,_,_,pins,_=drawn[p['dev']]
            sp=pins.get('top' if dev.kind=='pfet' else 'bot')
            d.wire([(px,py),(px+20,py),(px+20,sp[1]),(sp[0],sp[1])],'#9a9a9a',1.5)
            d.add(S.dot(sp[0],sp[1],'#9a9a9a'))
            edges.append(((p['dev'],'bulk'),(p['dev'],'top' if dev.kind=='pfet' else 'bot')))
        elif p['how']=='stack_up':
            up=neighbour(placed,p['ci'],p['ri'],-1); ux,uy=drawn[up][4]['bot']
            mid=(py+uy)/2
            d.wire([(px,py),(px,mid),(ux,mid),(ux,uy)],S.BAD if p['bad'] else netcolour(p['net']))
            edges.append(((p['dev'],'top'),(up,'bot')))
    for a,b in good:
        da,pa=a.split('.'); db,pb=b.split('.')
        na=pinmap(drawn[da.lower()][0])[pa][1]
        p1=drawn[da.lower()][4][pa]; p2=drawn[db.lower()][4][pb]
        viay=lay.get('wire_y',{}).get(f'{a}-{b}',(p1[1]+p2[1])/2)
        c=netcolour(na)
        d.wire([p1,(p1[0],viay),(p2[0],viay),p2],c)
        d.add(S.dot(*p1,c)); d.add(S.dot(*p2,c))
        edges.append(((da.lower(),pa),(db.lower(),pb)))
    # ---- labels: every free pin, every broken pin, and one flag per otherwise unnamed net
    DIR={'gate':'left','base':'left','inm':'left','inp':'left','ibias':'up','bulk':'right',
         'top':'up','vdd':'up','bot':'down','vss':'down','out':'right'}
    # a reader can only join two separately drawn pieces of one net if BOTH carry its
    # name, so the fallback label is placed per connected group, not per net
    uf={}
    def find(x):
        uf.setdefault(x,x)
        while uf[x]!=x: uf[x]=uf[uf[x]]; x=uf[x]
        return x
    for a,b in edges: uf[find(tuple(a))]=find(tuple(b))
    named=set(); labelled=set(); done=set()
    for p in plan:
        px,py=p['pos']; note=None
        if p['bad']:
            old,new=p['mk']['pins'][p['pin']]
            note=f'was {short(old,16)}' if old.lower()!=new.lower() else None
        free=p['how']=='free' and (p['dev'],p['pin']) not in wired_pins
        if free or p['bad']:
            off=18 if not free else 0
            dx,dy={'up':(0,-off),'down':(0,off),'left':(-off,0),'right':(off,0)}[DIR.get(p['pin'],'right')]
            d.tag(px+dx,py+dy,p['net'],p['net'],DIR.get(p['pin'],'right'),p['bad'],note,
                  small=(p['pin']=='bulk'))
            named.add(p['net'].lower()); labelled.add((p['dev'],p['pin']))
            done.add((p['net'].lower(),find((p['dev'],p['pin']))))
    rails_low={(rail_top or '').lower(),(rail_bot or '').lower()}|GROUND|SUPPLY
    for p in plan:
        low=p['net'].lower(); key=(low,find((p['dev'],p['pin'])))
        if low in rails_low or key in done: continue
        px,py=p['pos']
        side=DIR.get(p['pin'],'right')
        if p['pin'] in ('top','bot'): side='left'   # the stack wire already occupies up/down
        d.tag(px,py,p['net'],p['net'],side,False,None,small=True)
        named.add(low); labelled.add((p['dev'],p['pin'])); done.add(key)
    # ---- rails
    x0,_,x1,_=d.bounds
    if rail_top:
        d.wire([(x0-10,rail_y),(x1+10,rail_y)],S.INK,3.0)
        d.add(S.supply(x0+10,rail_y)); d.add(S._txt(x0+28,rail_y-14,rail_top,S.INK,11,'start','bold'))
    d.wire([(x0-10,gnd_y),(x1+10,gnd_y)],S.INK,3.0)
    d.add(S.ground(x0+10,gnd_y)); d.add(S._txt(x0+28,gnd_y+22,rail_bot or 'gnd',S.INK,11,'start','bold'))
    for ci,c in enumerate(cols):
        if c.get('label'):
            d.add(S._txt(MARGIN+ci*COLW,gnd_y+48,c['label'],'#777777',10,'middle','bold'))
            d.box(MARGIN+ci*COLW,gnd_y+54)
    report=dict(devices={k:(v[0].kind,v[0].pins) for k,v in drawn.items()},
                ghosts=sorted(k for k,v in drawn.items() if v[1]),
                pins=[dict(dev=p['dev'],pin=p['pin'],term=p['term'],net=p['net'],how=p['how'],
                           label=(p['dev'],p['pin']) in labelled) for p in plan],
                edges=[[list(a),list(b)] for a,b in edges],
                named=sorted(named),rails=[rail_top,rail_bot])
    return d.svg(title,caption,legend),report

def neighbour(placed,ci,ri,step):
    """Nearest device above or below in the same column, skipping empty rows."""
    best=None
    for nm,c,r,_ in placed:
        if c!=ci or (r-ri)*step<=0: continue
        if best is None or abs(r-ri)<abs(best[1]-ri): best=(nm,r)
    return best[0].lower() if best else None

_NETCACHE={}
def prime(drawn):
    _NETCACHE.clear()
    for k,v in drawn.items():
        _NETCACHE[k]={g:n for g,(t,n) in pinmap(v[0]).items()}
