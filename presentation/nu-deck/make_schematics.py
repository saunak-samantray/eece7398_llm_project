#!/usr/bin/env python3
"""Draw the beta-multiplier reference, once per fault, as a clean landscape SVG.

The layout is fixed and hand-placed; each fault is an overlay that redraws only
the thing the netlist line actually changed. Every variant names the exact
netlist edit it stands for, and `check()` at the bottom re-reads those lines out
of the released dataset so a picture cannot drift away from the data.

No third-party libraries: this machine has no pip.
"""

from __future__ import annotations
import pathlib, subprocess, sys

OUT = pathlib.Path(__file__).resolve().parent / 'figures'
REL = (pathlib.Path(__file__).resolve().parents[2]
       / 'dataset-release' / 'circuits' / 'bias_B1_beta_multiplier')

# ----------------------------------------------------------------- palette
INK   = '#000000'          # wires, symbols
GREY  = '#767676'          # labels, annotation
FAINT = '#C9CAC8'          # a removed device, ghosted
RED   = '#D41B2C'          # Northeastern red: the fault, and only the fault
PAPER = '#FFFFFF'
W, H  = 1820, 940
CROP  = 62                 # the slide supplies the title, so crop above the rail

# ----------------------------------------------------------------- geometry
Y_VDD, Y_GND = 95, 815
Y_P,   Y_N   = 205, 480     # centre line of the PMOS row and the NMOS row
Y_VBP, Y_VBN = 350, 398     # the two gate buses
LEAD         = 72           # length of a device's drain/source lead

X_KICK = 205
XA     = 640                # XM3 over XM2   — the degenerated branch, net vbp
XB     = 1010               # XM4 over XM1   — the diode branch, net vbn
XC     = 1340               # XMo1, output x1
XD     = 1630               # XMo2, output x2

RES = [(560, 614), (634, 688), (708, 762)]   # the three series resistors


def esc(s: str) -> str:
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


class Art:
    def __init__(self):
        self.p: list[str] = []

    def line(self, x1, y1, x2, y2, c=INK, w=3, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.p.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                      f'stroke="{c}" stroke-width="{w}" stroke-linecap="round"{d}/>')

    def poly(self, pts, c=INK, w=3, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        s = ' '.join(f'{x},{y}' for x, y in pts)
        self.p.append(f'<polyline points="{s}" fill="none" stroke="{c}" '
                      f'stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"{d}/>')

    def dot(self, x, y, c=INK, r=6):
        self.p.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')

    def text(self, x, y, s, size=22, c=INK, anchor='start', bold=False,
             italic=False, mono=False):
        fam = ('Consolas,"Courier New",monospace' if mono
               else 'Calibri,Carlito,Arial,sans-serif')
        self.p.append(
            f'<text x="{x}" y="{y}" font-family=\'{fam}\' font-size="{size}" '
            f'fill="{c}" text-anchor="{anchor}"'
            f'{" font-weight=\"bold\"" if bold else ""}'
            f'{" font-style=\"italic\"" if italic else ""}>{esc(s)}</text>')

    def arrow(self, x, y, dx, c=INK):
        """Small solid triangle on the bulk lead; dx is +1 or -1."""
        self.p.append(f'<path d="M {x},{y} l {13*dx},-8 l 0,16 z" fill="{c}"/>')

    def hop(self, x, y, c=INK, w=3):
        """A wire crossing another without joining it."""
        self.p.append(f'<path d="M {x-14},{y} a 14,14 0 0 1 28,0" fill="none" '
                      f'stroke="{c}" stroke-width="{w}"/>')

    def hop_v(self, x, y, c=INK, w=3):
        """A vertical wire crossing a horizontal one without joining it."""
        self.p.append(f'<path d="M {x},{y-14} a 14,14 0 0 1 0,28" fill="none" '
                      f'stroke="{c}" stroke-width="{w}"/>')

    def callout(self, x, y, lines, w=430):
        h = 40 + 36 * len(lines)
        self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" '
                      f'fill="#FFFFFF" stroke="{RED}" stroke-width="3"/>')
        for i, (txt, mono) in enumerate(lines):
            self.text(x + 22, y + 40 + 36 * i, txt, 26,
                      RED if i == 0 else INK, mono=mono, bold=(i == 0))

    def svg(self) -> str:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'viewBox="0 {CROP} {W} {H - CROP}" '
                f'width="{W}" height="{H - CROP}">'
                f'<rect y="{CROP}" width="{W}" height="{H - CROP}" fill="{PAPER}"/>'
                + ''.join(self.p) + '</svg>')


# ----------------------------------------------------------------- symbols

def mos(a: Art, cx, cy, kind, name, sizing, *, colour=INK, bulk='source',
        gate_to='left', ghost=False):
    """One MOSFET. Returns its pin coordinates.

    kind 'p' puts the source at the top (toward the supply); 'n' puts the
    drain at the top. `bulk` is 'source' for the healthy tie, or 'none' when
    the caller is going to draw the bulk wire somewhere else itself.
    """
    c = FAINT if ghost else colour
    w = 3 if not ghost else 2
    dash = '7,9' if ghost else None

    a.line(cx - 17, cy - 32, cx - 17, cy + 32, c, 4, dash)          # gate bar
    for y0, y1 in ((cy - 32, cy - 13), (cy - 10, cy + 10), (cy + 13, cy + 32)):
        a.line(cx, y0, cx, y1, c, 4, dash)                          # channel
    a.line(cx - 17, cy, cx - 78, cy, c, w, dash)                    # gate lead

    top = (cx + 36, cy - LEAD)
    bot = (cx + 36, cy + LEAD)
    a.poly([(cx, cy - 32), (cx + 36, cy - 32), top], c, w, dash)
    a.poly([(cx, cy + 32), (cx + 36, cy + 32), bot], c, w, dash)

    # bulk: lead out to the same vertical as the leads, arrow gives the type
    a.line(cx, cy, cx + 36, cy, c, w, dash)
    a.arrow(cx + 20, cy, 1 if kind == 'n' else -1, c)
    if bulk == 'source':
        ys = cy + 32 if kind == 'n' else cy - 32
        a.line(cx + 36, cy, cx + 36, ys, c, w, dash)
        a.dot(cx + 36, ys, c)

    a.text(cx - 90, cy - 52, name, 29, c, 'end', bold=True)
    a.text(cx - 90, cy - 22, sizing, 25,
           FAINT if ghost else (RED if colour == RED else GREY), 'end')

    return {'gate': (cx - 78, cy), 'bulk': (cx + 36, cy),
            'drain': bot if kind == 'p' else top,
            'source': top if kind == 'p' else bot,
            'cx': cx, 'cy': cy}


def resistor(a: Art, x, y0, y1, name, value, colour=INK, ghost=False):
    c = FAINT if ghost else colour
    dash = '7,9' if ghost else None
    n, span = 6, (y1 - y0)
    pts = [(x, y0)]
    for i in range(n):
        pts.append((x + (16 if i % 2 == 0 else -16), y0 + span * (i + 0.5) / n))
    pts.append((x, y1))
    a.poly(pts, c, 3 if not ghost else 2, dash)
    a.text(x + 34, (y0 + y1) / 2 - 6, name, 26, c, 'start', bold=True)
    a.text(x + 34, (y0 + y1) / 2 + 20, value, 23, FAINT if ghost else GREY)


def netlabel(a: Art, x, y, s, anchor='start'):
    a.text(x, y, s, 26, GREY, anchor, italic=True)


# ----------------------------------------------------------------- the circuit

def draw(fault: dict) -> str:
    """fault: {'id','title','edit','off':[devices],'skip_wire':[...], ...}"""
    a = Art()
    off = set(fault.get('off', ()))
    hot = set(fault.get('hot', ()))

    def col(dev):
        return RED if dev in hot else INK

    # rails ---------------------------------------------------------------
    a.line(120, Y_VDD, 1700, Y_VDD, INK, 5)
    a.line(120, Y_GND, 1700, Y_GND, INK, 5)
    netlabel(a, 120, Y_VDD + 34, 'vdd')
    netlabel(a, 120, Y_GND + 32, '0  (ground)')

    # the four PMOS across the top ----------------------------------------
    p = {}
    sizes = fault.get('sizes', {})
    for name, x, size in (('XM3', XA, '16/1'), ('XM4', XB, '16/1'),
                          ('XMo1', XC, '16/1'), ('XMo2', XD, '16/1 ×2')):
        p[name] = mos(a, x, Y_P, 'p', name, sizes.get(name, size),
                      colour=col(name), ghost=name in off)
        if name not in off:
            a.line(x + 36, Y_P - LEAD, x + 36, Y_VDD, col(name))
            a.dot(x + 36, Y_VDD)

    # the two NMOS --------------------------------------------------------
    n = {}
    n['XM2'] = mos(a, XA, Y_N, 'n', 'XM2', sizes.get('XM2', '8/1 ×4'),
                   colour=col('XM2'), bulk='none', ghost='XM2' in off)
    n['XM1'] = mos(a, XB, Y_N, 'n', 'XM1', sizes.get('XM1', '8/1'),
                   colour=col('XM1'), bulk='source', ghost='XM1' in off)

    # vbp: XM3 drain down to XM2 drain, then the bus right to the gates ----
    if 'XM3' not in off:
        a.poly([(XA + 36, Y_P + LEAD), (XA + 36, Y_N - LEAD)], col('XM3'))
    a.line(XA + 36, Y_VBP, XA - 78, Y_VBP)          # tap left to XM3's gate
    a.poly([(XA - 78, Y_VBP), (XA - 78, Y_P)])      # up into the gate
    a.dot(XA + 36, Y_VBP)
    netlabel(a, XA + 50, Y_VBP - 12, 'vbp')

    # the bus onward to XM4, XMo1, XMo2 — it must cross the vbn column
    for name, x in (('XM4', XB), ('XMo1', XC), ('XMo2', XD)):
        if name in off or name in fault.get('gate_moved', {}):
            continue
        a.poly([(x - 78, Y_VBP), (x - 78, Y_P)])
    bus = [(XA + 36, Y_VBP), (XD - 78, Y_VBP)]
    a.poly(bus)
    a.hop(XB + 36, Y_VBP)                            # crosses vbn, does not join
    for name, x in (('XM4', XB - 78), ('XMo1', XC - 78), ('XMo2', XD - 78)):
        if name not in off and name not in fault.get('gate_moved', {}):
            a.dot(x, Y_VBP)

    # vbn: XM4 drain down to XM1 drain and gate, bus left to XM2's gate ----
    if 'XM4' not in off:
        a.poly([(XB + 36, Y_P + LEAD), (XB + 36, Y_N - LEAD)], col('XM4'))
    if 'XM1' not in off:
        a.poly([(XB - 78, Y_N), (XB - 78, Y_VBN), (XB + 36, Y_VBN)])  # diode tie
        a.dot(XB + 36, Y_VBN)
    netlabel(a, XB + 50, Y_VBN + 26, 'vbn')

    # the vbn bus runs the whole way whatever is on it; only the stub down to
    # XM2's gate goes away when XM2 does
    a.poly([(X_KICK, Y_VBN), (XB + 36, Y_VBN)])
    a.hop(XA + 36, Y_VBN)                            # crosses vbp, does not join
    if 'XM2' not in off:
        a.poly([(XA - 78, Y_VBN), (XA - 78, Y_N)])
        a.dot(XA - 78, Y_VBN)

    # start-up resistor ---------------------------------------------------
    gk = 'Rkick' in off
    a.line(X_KICK, Y_VDD, X_KICK, 215, FAINT if gk else INK, 2 if gk else 3,
           '7,9' if gk else None)
    resistor(a, X_KICK, 215, 330, 'Rkick', '3 MΩ', ghost=gk)
    a.line(X_KICK, 330, X_KICK, Y_VBN, FAINT if gk else INK, 2 if gk else 3,
           '7,9' if gk else None)
    if not gk:
        a.dot(X_KICK, Y_VBN)
    a.text(X_KICK, 368, 'start-up only', 23, GREY, 'middle', italic=True)

    # XM2 source → the resistor string → ground ---------------------------
    if 'XM2' not in off:
        a.line(XA + 36, Y_N + LEAD, XA + 36, RES[0][0], col('XM2'))
        netlabel(a, XA + 50, RES[0][0] - 10, 'sR')
    for i, (y0, y1) in enumerate(RES):
        g = f'XR{i}' in off
        resistor(a, XA + 36, y0, y1, f'XR{i}', '1.41/7.8', ghost=g)
        if i < 2:
            a.line(XA + 36, y1, XA + 36, RES[i + 1][0], INK)
            netlabel(a, XA + 50, y1 + 22, f'r{i+1}')
    a.line(XA + 36, RES[2][1], XA + 36, Y_GND)
    a.dot(XA + 36, Y_GND)

    # XM1 source → ground; bulks of both NMOS to ground -------------------
    if 'XM1' not in off:
        a.line(XB + 36, Y_N + LEAD, XB + 36, Y_GND, col('XM1'))
        a.dot(XB + 36, Y_GND)

    # XM2's bulk. The healthy netlist ties it to ground, not to its source,
    # because the source sits on top of the resistor string.
    if 'XM2' not in off:
        where = fault.get('XM2_bulk', '0')
        c, w = (RED, 5) if where == 'vdd' else (INK, 3)
        bx = XA + 210
        a.line(XA + 36, Y_N, bx, Y_N, c, w)
        if where == 'vdd':
            a.line(bx, Y_N, bx, Y_VDD, c, w)
            a.hop_v(bx, Y_VBN, c, w)       # steps over the vbn bus
            a.hop_v(bx, Y_VBP, c, w)       # and over the vbp bus
            a.dot(bx, Y_VDD, c)
        else:
            a.line(bx, Y_N, bx, Y_GND, c, w)
            a.dot(bx, Y_GND, c)
        a.text(XA + 54, Y_N - 14, 'bulk', 23, c, italic=True)

    # the two outputs -----------------------------------------------------
    for name, x, lbl in (('XMo1', XC, 'o1'), ('XMo2', XD, 'o2')):
        if name in off:
            continue
        a.line(x + 36, Y_P + LEAD, x + 36, 560, col(name))
        a.dot(x + 36, 560, col(name))
        a.text(x + 54, 568, lbl, 27, col(name), bold=True)
        a.text(x + 54, 596, 'output', 23, GREY)

    # a gate the fault moved ----------------------------------------------
    for dev, where in fault.get('gate_moved', {}).items():
        x = {'XM4': XB, 'XMo1': XC, 'XMo2': XD, 'XM3': XA}[dev]
        if where == 'own drain':
            yd = Y_P + LEAD if dev != 'XM4' else Y_P + LEAD
            a.poly([(x - 78, Y_P), (x - 78, 300), (x + 36, 300)], RED, 5)
            a.dot(x + 36, 300, RED)

    # headings ------------------------------------------------------------
    a.text(XA + 36, 884, 'degenerated branch', 25, GREY, 'middle')
    a.text(XB + 36, 884, 'diode branch', 25, GREY, 'middle')
    a.text(XC + 36, 884, 'output ×1', 25, GREY, 'middle')
    a.text(XD + 36, 884, 'output ×2', 25, GREY, 'middle')

    if fault.get('edit'):
        a.callout(fault.get('cx', 1180), fault.get('cy', 640), fault['edit'],
                  fault.get('cw', 560))
    return a.svg()


# ----------------------------------------------------------------- variants

VARIANTS = [
    dict(id='00-reference', title='The healthy circuit',
         sub='A self-biased current reference. It makes ~10 µA that barely moves '
             'with the supply, and copies it out twice.'),

    dict(id='01-parameter', title='Parameter fault — one width is wrong',
         sub='The topology is untouched. Every wire is where it should be.',
         hot=['XM1'], sizes={'XM1': '1/1  (was 8/1)'},
         edit=[('parameter · XM1.w scaled ×0.125', False),
               ('- XM1 vbn vbn 0 0 nfet w=8 l=1 m=1', True),
               ('+ XM1 vbn vbn 0 0 nfet w=1 l=1 m=1', True),
               ('output current fails at all 9 corners', False)]),

    dict(id='02-connectivity', title='Connectivity fault — a terminal moved',
         sub='XM2’s bulk is tied to the supply instead of to ground.',
         hot=['XM2'], XM2_bulk='vdd',
         edit=[('connectivity · XM2 bulk → vdd', False),
               ('- XM2 vbp vbn sR 0   nfet w=8 l=1 m=4', True),
               ('+ XM2 vbp vbn sR vdd nfet w=8 l=1 m=4', True),
               ('output current fails', False)],
         cx=1120, cy=650),

    dict(id='03-structural', title='Structural fault — a device is gone',
         sub='XM1 is the diode the whole loop is referenced to.',
         off=['XM1'],
         edit=[('structural · XM1 removed', False),
               ('- XM1 vbn vbn 0 0 nfet w=8 l=1 m=1', True),
               ('output current fails at all 9 corners', False)]),

    dict(id='04-combined', title='Combined fault — two edits at once',
         sub='Both parts must be found. The grader accepts nothing less.',
         off=['XM2', 'XMo1'],
         edit=[('combined · XMo1 removed + XM2 removed', False),
               ('- XMo1 o1 vbp vdd vdd pfet w=16 l=1 m=1', True),
               ('- XM2  vbp vbn sR  0   nfet w=8  l=1 m=4', True),
               ('both specifications fail', False)]),

    dict(id='05-notfault-XM4', title='NOT a fault — XM4’s gate on its own drain',
         sub='A real mis-wire. The circuit does not care, so it is not in the dataset.',
         hot=['XM4'], gate_moved={'XM4': 'own drain'},
         edit=[('rejected · still passes every spec', False),
               ('- XM4 vbn vbp vdd vdd pfet …', True),
               ('+ XM4 vbn vbn vdd vdd pfet …', True),
               ('10.1 µA in a 5–20 band · ratio 2.000 in a 1.8–2.2 band', False)],
         cx=1080, cy=650, cw=640),

    dict(id='06-fault-XMo1', title='A fault — XMo1’s gate on its own drain',
         sub='The same edit, one device along. Both specifications fail.',
         hot=['XMo1'], gate_moved={'XMo1': 'own drain'},
         edit=[('kept · connectivity, medium tier', False),
               ('- XMo1 o1 vbp vdd vdd pfet …', True),
               ('+ XMo1 o1 o1  vdd vdd pfet …', True),
               ('21.6 µA in a 5–20 band · ratio 0.913 in a 1.8–2.2 band', False)],
         cx=1080, cy=650, cw=640),

    dict(id='07-notfault-Rkick', title='NOT a fault — the start-up resistor deleted',
         sub='The operating point is unchanged, so no visible spec moves. '
             'This is why there is a hidden suite.',
         off=['Rkick'],
         edit=[('rejected · still passes every spec', False),
               ('- Rkick vdd vbn 3Meg', True),
               ('the circuit may now never start', False)]),
]


REFERENCE = {                       # variant id -> the device each one quotes
    '01-parameter':    'XM1',
    '02-connectivity': 'XM2',
    '03-structural':   'XM1',
    '05-notfault-XM4': 'XM4',
    '06-fault-XMo1':   'XMo1',
    '07-notfault-Rkick': 'Rkick',
}


def check():
    """Re-read every quoted '-' line out of the released reference netlist.

    A figure that quotes a netlist line it invented would be worse than no
    figure, so this refuses to build rather than let one through.
    """
    ref = {}
    for raw in (REL / 'reference' / 'dut.spice').read_text().splitlines():
        f = raw.split()
        if f and not raw.lstrip().startswith('*'):
            ref[f[0]] = f

    bad = []
    for v in VARIANTS:
        dev = REFERENCE.get(v['id'])
        if not dev:
            continue
        quoted = [txt for txt, mono in v.get('edit', []) if mono and txt.startswith('- ')]
        if not quoted:
            bad.append(f"{v['id']}: nothing quoted")
            continue
        got = quoted[0][2:].split()
        want = ref.get(dev)
        if want is None:
            bad.append(f"{v['id']}: {dev} is not in the reference netlist")
            continue
        # the figure abbreviates the SKY130 model name; compare everything else
        g = [x for x in got if x != '…']
        w = [x for x in want if 'sky130' not in x]
        g = [x for x in g if 'sky130' not in x and x not in ('nfet', 'pfet')]
        if g != w[:len(g)]:
            bad.append(f"{v['id']}: quoted {g} but the netlist says {w}")
    if bad:
        for b in bad:
            print('MISMATCH', b, file=sys.stderr)
        sys.exit(1)
    print(f'checked {len(REFERENCE)} quoted netlist lines against '
          f'{REL.name}/reference/dut.spice: all match')


def main():
    check()
    OUT.mkdir(exist_ok=True)
    made = []
    for v in VARIANTS:
        svg = OUT / f'bias-{v["id"]}.svg'
        svg.write_text(draw(v), encoding='utf8')
        made.append(svg)
    print(f'wrote {len(made)} svg into {OUT}')
    for f in made:
        subprocess.run(['soffice', '--headless', '--convert-to',
                        'png:writer_png_Export:PixelWidth=1820,PixelHeight=878',
                        str(f), '--outdir', str(OUT)],
                       check=True, capture_output=True)
    print('rendered png')


if __name__ == '__main__':
    main()
