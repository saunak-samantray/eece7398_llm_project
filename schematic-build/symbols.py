#!/usr/bin/env python3
"""Schematic symbols as SVG, in a canonical orientation with named pins.

Every symbol returns (svg_body, pins). `pins` maps a terminal name to a point in the
symbol's own frame; `place()` transforms both the drawing and the points together, so a
rotated symbol can never end up with its pins somewhere else.
"""
import math,html

def esc(s): return html.escape(str(s),quote=True)

INK='#1a1a1a'
COL={'nfet':'#1f6fb4','pfet':'#c23b3b','res':'#5a5a5a','cap':'#2a8a3e',
     'pnp':'#d07d1a','npn':'#17a2b8','src':'#7a4b8c','sub':'#4b2e83','dev':'#555555'}
BAD='#d32f2f'      # the fault
GHOST='#9e9e9e'    # a device that is no longer there

class Sym:
    def __init__(self,body,pins,w,h):
        self.body=body; self.pins=pins; self.w=w; self.h=h

def _ln(x1,y1,x2,y2,c=INK,w=2.0,dash=None):
    d=f' stroke-dasharray="{dash}"' if dash else ''
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"{d}/>'

def _poly(pts,c=INK,w=2.0,fill='none'):
    p=' '.join(f'{x:.1f},{y:.1f}' for x,y in pts)
    return f'<polyline points="{p}" fill="{fill}" stroke="{c}" stroke-width="{w}" stroke-linejoin="round"/>'

def _arrow(x,y,ang,c=INK,s=7.0):
    """Filled triangle at (x,y) pointing along `ang` degrees (0 = +x, 90 = +y)."""
    a=math.radians(ang); pts=[]
    for off in (0,140,-140):
        b=a+math.radians(off); r=s if off==0 else s*0.95
        pts.append((x+r*math.cos(b),y+r*math.sin(b)))
    p=' '.join(f'{px:.1f},{py:.1f}' for px,py in pts)
    return f'<polygon points="{p}" fill="{c}" stroke="none"/>'

def _txt(x,y,s,c=INK,size=10,anchor='middle',weight='normal',style='normal'):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="Helvetica,Arial,sans-serif" '
            f'font-size="{size}" fill="{c}" text-anchor="{anchor}" font-weight="{weight}" '
            f'font-style="{style}">{esc(s)}</text>')

def _circle(x,y,r,c=INK,w=2.0,fill='none'):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" stroke="{c}" stroke-width="{w}"/>'

# ---------------------------------------------------------------- MOSFET
def mos(kind,colour=None,ghost=False):
    """Four-terminal MOSFET, channel vertical, gate to the left, bulk to the right.

    Pins are geometric: 'top', 'bot', 'gate', 'bulk'. Which of top/bot is the drain is
    decided by the caller, because a PMOS is drawn source-up and an NMOS source-down.

    The bulk arrow points INTO the channel for an n-channel device (p body, n channel)
    and OUT of it for a p-channel device. That is the junction direction, not a style.
    """
    c=GHOST if ghost else (colour or COL[kind])
    dash='5 4' if ghost else None
    b=[]
    b.append(_ln(0,-24,0,24,c,2.6,dash))            # channel
    b.append(_ln(-11,-24,-11,24,c,2.6,dash))        # gate plate
    b.append(_ln(-11,0,-54,0,c,2.0,dash))           # gate lead
    b.append(_poly([(0,-22),(30,-22),(30,-54)],c,2.0))
    b.append(_poly([(0,22),(30,22),(30,54)],c,2.0))
    b.append(_ln(0,0,60,0,c,2.0,dash))              # bulk lead
    if kind=='nfet': b.append(_arrow(10,0,180,c))   # body -> channel
    else:            b.append(_arrow(22,0,0,c))     # channel -> body
    b.append(_txt(-30,-14,'n' if kind=='nfet' else 'p',c,11,'middle','bold','italic'))
    return Sym(''.join(b),{'top':(30,-54),'bot':(30,54),'gate':(-54,0),'bulk':(60,0)},114,108)

# ---------------------------------------------------------------- passives
def res(colour=None,ghost=False,bulk=False):
    """Vertical resistor. 'bulk' adds the SKY130 poly-resistor's third terminal."""
    c=GHOST if ghost else (colour or COL['res']); dash='5 4' if ghost else None
    pts=[(0,-26)]
    for i in range(6): pts.append((11 if i%2==0 else -11,-26+(i+0.5)*(52/6)))
    pts.append((0,26))
    b=[_ln(0,-48,0,-26,c,2.0,dash),_poly(pts,c,2.4),_ln(0,26,0,48,c,2.0,dash)]
    pins={'top':(0,-48),'bot':(0,48)}
    if bulk:
        b.append(_ln(11,0,40,0,c,1.4,'3 3')); pins['bulk']=(40,0)
    return Sym(''.join(b),pins,80,96)

def cap(colour=None,ghost=False):
    c=GHOST if ghost else (colour or COL['cap']); dash='5 4' if ghost else None
    b=[_ln(0,-44,0,-7,c,2.0,dash),_ln(-20,-7,20,-7,c,3.0),
       _ln(-20,7,20,7,c,3.0),_ln(0,7,0,44,c,2.0,dash)]
    return Sym(''.join(b),{'top':(0,-44),'bot':(0,44)},44,88)

def pnp(colour=None,ghost=False):
    """PNP with the emitter at the top; the emitter arrow points at the base."""
    c=GHOST if ghost else (colour or COL['pnp']); dash='5 4' if ghost else None
    b=[_circle(0,0,27,c,2.0),_ln(-9,-15,-9,15,c,3.0),_ln(-9,0,-50,0,c,2.0,dash),
       _poly([(-9,-9),(15,-26),(15,-52)],c,2.0),
       _poly([(-9,9),(15,26),(15,52)],c,2.0),
       _arrow(-2,-14,215,c)]
    return Sym(''.join(b),{'top':(15,-52),'bot':(15,52),'base':(-50,0)},90,104)

def isrc(colour=None,ghost=False,label=''):
    """Current source. SPICE drives current from the first node to the second one
    inside the source, so the arrow points from the 'top' pin to the 'bot' pin."""
    c=GHOST if ghost else (colour or COL['src']); dash='5 4' if ghost else None
    b=[_circle(0,0,21,c,2.2),_ln(0,-42,0,-21,c,2.0,dash),_ln(0,21,0,42,c,2.0,dash),
       _ln(0,-12,0,8,c,2.0),_arrow(0,12,90,c)]
    return Sym(''.join(b),{'top':(0,-42),'bot':(0,42)},42,84)

def vsrc(colour=None,ghost=False):
    c=GHOST if ghost else (colour or COL['src']); dash='5 4' if ghost else None
    b=[_circle(0,0,21,c,2.2),_ln(0,-42,0,-21,c,2.0,dash),_ln(0,21,0,42,c,2.0,dash),
       _txt(0,-4,'+',c,13),_txt(0,16,'−',c,13)]
    return Sym(''.join(b),{'top':(0,-42),'bot':(0,42)},42,84)

def opamp(colour=None,ghost=False):
    """Triangle. 'inm'/'inp' are marked from the feedback connection in the circuit
    that instantiates it, not from an assumption about the block's internals."""
    c=GHOST if ghost else (colour or COL['sub'])
    b=[f'<polygon points="-34,-48 -34,48 48,0" fill="#ffffff" stroke="{c}" stroke-width="2.4" stroke-linejoin="round"/>',
       _ln(-66,-24,-34,-24,c,2.0),_ln(-66,24,-34,24,c,2.0),_ln(48,0,80,0,c,2.0),
       _txt(-24,-19,'−',c,14,'start'),_txt(-24,30,'+',c,13,'start'),
       _ln(-10,-35,-10,-62,c,1.6),_ln(-10,35,-10,62,c,1.6),
       _ln(8,-26,8,-62,c,1.6,'3 3')]
    return Sym(''.join(b),{'inm':(-66,-24),'inp':(-66,24),'out':(80,0),
                           'vdd':(-10,-62),'vss':(-10,62),'ibias':(8,-62)},146,124)

def block(w,h,colour=None,ghost=False):
    c=GHOST if ghost else (colour or COL['dev'])
    b=[f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="5" fill="#ffffff" stroke="{c}" stroke-width="2.2"/>']
    return Sym(''.join(b),{},w,h)

# ---------------------------------------------------------------- decorations
def ground(x,y,c=INK):
    return (_ln(x,y,x,y+10,c,2.0)+_ln(x-13,y+10,x+13,y+10,c,2.4)+
            _ln(x-8,y+15,x+8,y+15,c,2.4)+_ln(x-3,y+20,x+3,y+20,c,2.4))

def supply(x,y,c=INK):
    return _ln(x,y,x,y-10,c,2.0)+_ln(x-13,y-10,x+13,y-10,c,2.8)

def dot(x,y,c=INK): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="{c}"/>'

def cross(x,y,c=BAD,s=11):
    return (_ln(x-s,y-s,x+s,y+s,c,3.0)+_ln(x-s,y+s,x+s,y-s,c,3.0))

def place(sym,x,y,rot=0,mirror=False):
    """Return (svg, pins) with the symbol moved to (x,y). Pins move with it."""
    t=[f'translate({x:.1f},{y:.1f})']
    if rot: t.append(f'rotate({rot})')
    if mirror: t.append('scale(-1,1)')
    g=f'<g transform="{" ".join(t)}">{sym.body}</g>'
    a=math.radians(rot); ca,sa=math.cos(a),math.sin(a); pins={}
    for k,(px,py) in sym.pins.items():
        if mirror: px=-px
        pins[k]=(x+px*ca-py*sa, y+px*sa+py*ca)
    return g,pins
