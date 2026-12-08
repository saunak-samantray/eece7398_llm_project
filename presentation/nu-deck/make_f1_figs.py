#!/usr/bin/env python3
"""Draw the Sallen-Key low-pass filter (filter_F1_sallen_key_lp4) for the talk.

Three figures, all stdlib-only SVG, rasterised with LibreOffice:

    f1-00-reference   the whole filter, both stages, healthy
    f1-01-faults      one stage drawn four times, one fault category per panel
    f1-02-notfault    the same stage twice: a huge edit that is not a fault,
                      and a small edit that is

`check()` re-reads every netlist line quoted in a label out of the released
dataset, so a picture cannot drift away from the data it claims to show.

    python3 make_f1_figs.py
"""

from __future__ import annotations
import pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / 'figures'
REL = (HERE.parents[1] / 'dataset-release' / 'circuits' / 'filter_F1_sallen_key_lp4')

INK = '#000000'
GREY = '#6B6B6B'
FAINT = '#C9CAC8'
RED = '#D41B2C'
PAPER = '#FFFFFF'


def esc(s: str) -> str:
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


class Art:
    def __init__(self, w, h, x0=0, y0=0):
        self.p: list[str] = []
        self.w, self.h, self.x0, self.y0 = w, h, x0, y0

    def line(self, x1, y1, x2, y2, c=INK, w=3, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.p.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                      f'stroke="{c}" stroke-width="{w}" stroke-linecap="round"{d}/>')

    def poly(self, pts, c=INK, w=3, dash=None, close=False):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        s = ' '.join(f'{x},{y}' for x, y in pts)
        tag = 'polygon' if close else 'polyline'
        self.p.append(f'<{tag} points="{s}" fill="none" stroke="{c}" '
                      f'stroke-width="{w}" stroke-linecap="round" '
                      f'stroke-linejoin="round"{d}/>')

    def box(self, x, y, w, h, c=INK, fill=PAPER, sw=3, rx=0, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
                      f'fill="{fill}" stroke="{c}" stroke-width="{sw}"{d}/>')

    def dot(self, x, y, c=INK, r=7):
        self.p.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')

    def text(self, x, y, s, size=24, c=INK, anchor='start', bold=False,
             italic=False, mono=False):
        fam = ('Consolas,"Courier New",monospace' if mono
               else 'Calibri,Carlito,Arial,sans-serif')
        self.p.append(
            f'<text x="{x}" y="{y}" font-family=\'{fam}\' font-size="{size}" '
            f'fill="{c}" text-anchor="{anchor}"'
            f'{" font-weight=\"bold\"" if bold else ""}'
            f'{" font-style=\"italic\"" if italic else ""}>{esc(s)}</text>')

    def tri(self, x, y, size=16, c=INK, direction='r'):
        d = {'r': f'M {x},{y-size} l {size*1.5},{size} l {-size*1.5},{size} z',
             'l': f'M {x},{y-size} l {-size*1.5},{size} l {size*1.5},{size} z'}[direction]
        self.p.append(f'<path d="{d}" fill="{c}"/>')

    def svg(self) -> str:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'viewBox="{self.x0} {self.y0} {self.w} {self.h}" '
                f'width="{self.w}" height="{self.h}">'
                f'<rect x="{self.x0}" y="{self.y0}" width="{self.w}" '
                f'height="{self.h}" fill="{PAPER}"/>'
                + ''.join(self.p) + '</svg>')


# ------------------------------------------------------------------ symbols

def resistor(a: Art, cx, cy, label, sub=None, colour=INK, horizontal=True,
             length=118, thick=36):
    """IEC box resistor sitting on a wire."""
    if horizontal:
        a.box(cx - length / 2, cy - thick / 2, length, thick, colour, PAPER, 3)
    else:
        a.box(cx - thick / 2, cy - length / 2, thick, length, colour, PAPER, 3)
    a.text(cx, cy - thick / 2 - 36, label, 29, colour, 'middle', bold=True)
    if sub:
        a.text(cx, cy - thick / 2 - 10, sub, 25,
               RED if colour == RED else GREY, 'middle')


def cap_v(a: Art, cx, cy, label, sub=None, colour=INK, ghost=False,
          label_side='right'):
    """Capacitor on a vertical wire: two horizontal plates."""
    c = FAINT if ghost else colour
    dash = '8,9' if ghost else None
    half, gap = 42, 13
    a.line(cx - half, cy - gap, cx + half, cy - gap, c, 5, dash)
    a.line(cx - half, cy + gap, cx + half, cy + gap, c, 5, dash)
    tx, anc = (cx + half + 18, 'start') if label_side == 'right' else (cx - half - 18, 'end')
    a.text(tx, cy - 4, label, 29, c, anc, bold=True)
    if sub:
        a.text(tx, cy + 26, sub, 25, FAINT if ghost else
               (RED if colour == RED else GREY), anc)


def cap_h(a: Art, cx, cy, label, sub=None, colour=INK, ghost=False, below=False):
    """Capacitor on a horizontal wire: two vertical plates."""
    c = FAINT if ghost else colour
    dash = '8,9' if ghost else None
    half, gap = 40, 13
    a.line(cx - gap, cy - half, cx - gap, cy + half, c, 5, dash)
    a.line(cx + gap, cy - half, cx + gap, cy + half, c, 5, dash)
    ty = cy + half + 36 if below else cy - half - 34
    a.text(cx, ty, label, 29, c, 'middle', bold=True)
    if sub:
        a.text(cx, ty + (28 if below else 26), sub, 25,
               FAINT if ghost else (RED if colour == RED else GREY), 'middle')


def ground(a: Art, x, y, c=INK):
    for i, w in enumerate((46, 30, 14)):
        a.line(x - w / 2, y + i * 13, x + w / 2, y + i * 13, c, 5)


def opamp(a: Art, x, y, h=150, w=160, name='A1', colour=INK,
          swap=False, plus_wire=True):
    """Triangle with the inverting input on the bottom-left pin.

    The netlist ties in1 (port 1) to the output, so in1 is the inverting
    input; in2 (port 2) carries the signal. `swap` draws them crossed, which
    is what fault po-call-XA1-12 does.
    """
    a.poly([(x, y - h / 2), (x + w, y), (x, y + h / 2)], colour, 3, close=True)
    pin_p, pin_m = y - h / 4, y + h / 4          # + on top, - below
    a.text(x + 22, pin_p + 11, '+', 36, colour, 'start', bold=True)
    a.text(x + 22, pin_m + 13, '−', 40, colour, 'start', bold=True)
    a.text(x + w / 2 - 10, y - h / 2 - 16, name, 30, colour, 'middle', bold=True)
    return pin_p, pin_m, (x + w, y)


# ------------------------------------------------------------------ one stage
#
# Geometry of a single Sallen-Key stage, drawn from its own origin (X, 0).
#
#        C_f
#   in -[Ra]-o-[Rb]-o--+\
#                  |   |  >--o-- out
#                  C_g |-/   |
#                  |   +-----+
#                 gnd

Y_RAIL = 286
Y_FB = 148                 # the feedback capacitor's horizontal run
Y_CG = 360                 # C_g's plates
Y_GND = 432
Y_LOOP = 382               # the output-to-inverting-input return run

X_RA = 120                 # Ra centre
X_NA = 236                 # node between Ra and Rb (the feedback tap)
X_RB = 352
X_NB = 470                 # the op-amp's non-inverting input node
X_AMP = 548                # the triangle's left edge
X_OUT = 772                # the output node
STAGE_W = 840


def stage(a: Art, X, names, vals, *, red=(), gone=(), swap=False, amp='A1',
          show_in=True, in_label='in', out_label='out', newval=None):
    """Draw one stage. names/vals are (Ra, Rb, Cf, Cg) label text.

    red    : subset of {'Ra','Rb','Cf','Cg','amp'} to colour Northeastern red
    gone   : subset to draw ghosted, i.e. the device has been deleted
    swap   : draw the two op-amp inputs crossed
    newval : {key: replacement value text} for a part whose value was changed
    """
    def col(k):
        return RED if k in red else INK

    nv = newval or {}
    vals = [nv.get(k, v) for k, v in zip(('Ra', 'Rb', 'Cf', 'Cg'), vals)]
    yr = Y_RAIL

    # --- the signal rail: in - Ra - node A - Rb - node B ------------------
    if show_in:
        a.line(X + 10, yr, X + X_RA - 59, yr, INK, 3)
        a.tri(X + 16, yr, 15, INK)
        a.text(X - 4, yr - 22, in_label, 27, GREY, 'end')
    else:
        a.line(X + 10, yr, X + X_RA - 59, yr, INK, 3)
    resistor(a, X + X_RA, yr, names[0], vals[0], col('Ra'))
    a.line(X + X_RA + 59, yr, X + X_RB - 59, yr, INK, 3)
    resistor(a, X + X_RB, yr, names[1], vals[1], col('Rb'))
    a.line(X + X_RB + 59, yr, X + X_NB, yr, INK, 3)
    a.dot(X + X_NA, yr)
    a.dot(X + X_NB, yr)

    # --- C_g from node B down to ground ----------------------------------
    gh = 'Cg' in gone
    a.line(X + X_NB, yr, X + X_NB, Y_CG - 13, FAINT if gh else INK, 3,
           '8,9' if gh else None)
    cap_v(a, X + X_NB, Y_CG, names[3], vals[3], col('Cg'), ghost=gh,
          label_side='left')
    a.line(X + X_NB, Y_CG + 13, X + X_NB, Y_GND, FAINT if gh else INK, 3,
           '8,9' if gh else None)
    ground(a, X + X_NB, Y_GND, FAINT if gh else INK)

    # --- the amplifier ----------------------------------------------------
    pin_p, pin_m, out = opamp(a, X + X_AMP, yr, name=amp, colour=col('amp'))
    ox, oy = out

    if swap:
        # The signal now lands on the inverting pin and the feedback on the
        # non-inverting one: the two leads cross just left of the triangle.
        a.poly([(X + X_NB, yr), (X + X_NB, pin_p), (X + X_AMP - 64, pin_p),
                (X + X_AMP, pin_m)], RED, 5)
        a.poly([(X + X_OUT, yr), (X + X_OUT, Y_LOOP),
                (X + X_AMP - 64, Y_LOOP), (X + X_AMP - 64, pin_m),
                (X + X_AMP, pin_p)], RED, 5)
    else:
        a.poly([(X + X_NB, yr), (X + X_NB, pin_p), (X + X_AMP, pin_p)], INK, 3)
        a.poly([(X + X_OUT, yr), (X + X_OUT, Y_LOOP),
                (X + X_AMP - 30, Y_LOOP), (X + X_AMP - 30, pin_m),
                (X + X_AMP, pin_m)], INK, 3)

    # --- the output node and the feedback capacitor -----------------------
    a.line(ox, oy, X + X_OUT, yr, INK, 3)
    a.dot(X + X_OUT, yr)
    a.line(X + X_OUT, yr, X + STAGE_W - 10, yr, INK, 3)
    a.text(X + STAGE_W - 6, yr - 22, out_label, 27, GREY, 'start')

    gf = 'Cf' in gone
    cc = FAINT if gf else col('Cf')
    dd = '8,9' if gf else None
    a.line(X + X_NA, yr, X + X_NA, Y_FB, cc, 3, dd)
    a.line(X + X_NA, Y_FB, X + (X_NA + X_OUT) // 2 - 13, Y_FB, cc, 3, dd)
    cap_h(a, X + (X_NA + X_OUT) // 2, Y_FB, names[2], vals[2], col('Cf'),
          ghost=gf)
    a.line(X + (X_NA + X_OUT) // 2 + 13, Y_FB, X + X_OUT, Y_FB, cc, 3, dd)
    a.line(X + X_OUT, Y_FB, X + X_OUT, yr, cc, 3, dd)


R_LBL = ('R1a', 'R1b', 'C1f', 'C1g')
R_VAL = ('10 kΩ', '10 kΩ', '17.2 pF', '14.7 pF')
R2_LBL = ('R2a', 'R2b', 'C2f', 'C2g')
R2_VAL = ('10 kΩ', '10 kΩ', '41.6 pF', '6.1 pF')


# ------------------------------------------------------------------ figure 1

def fig_reference():
    a = Art(1980, 540, 0, 40)
    stage(a, 100, R_LBL, R_VAL, amp='A1', in_label='in', out_label='o1')
    stage(a, 1030, R2_LBL, R2_VAL, amp='A2', show_in=False,
          in_label='', out_label='out')
    a.line(100 + STAGE_W - 10, Y_RAIL, 1030 + 10, Y_RAIL, INK, 3)
    a.text(100 + 420, 528, 'Stage 1  \u00b7  corner 1 MHz, Q = 0.54', 28,
           GREY, 'middle')
    a.text(1030 + 420, 528, 'Stage 2  \u00b7  corner 1 MHz, Q = 1.31', 28,
           GREY, 'middle')
    return a


# ------------------------------------------------------------------ figure 2

PANEL_W, PANEL_H = 1120, 505
SCALE = 0.70                 # the stage spans y 74..458 before scaling
DROP = 125                   # ... so it lands between the header and the result


def panel(a: Art, px, py, kind, head, edit, result, *, red=(), gone=(),
          swap=False, second=False, newval=None, note=None):
    a.box(px + 10, py + 8, PANEL_W - 20, PANEL_H - 16, '#DADADA', PAPER, 2, rx=10)
    a.text(px + 44, py + 54, kind.upper(), 27, RED, 'start', bold=True, mono=True)
    a.text(px + 44, py + 94, head, 30, INK, 'start', bold=True)
    a.text(px + 44, py + 132, edit, 25, GREY, 'start', mono=True)

    sub = Art(PANEL_W, PANEL_H)
    lbl, val = (R2_LBL, R2_VAL) if second else (R_LBL, R_VAL)
    stage(sub, 64, lbl, val, red=red, gone=gone, swap=swap, newval=newval,
          amp='A2' if second else 'A1',
          in_label='o1' if second else 'in',
          out_label='out' if second else 'o1')
    a.p.append(f'<g transform="translate({px},{py + DROP}) scale({SCALE})">'
               + ''.join(sub.p) + '</g>')
    if note:
        a.text(px + PANEL_W - 52, py + PANEL_H - 66, note, 23, RED, 'end')
    a.text(px + 44, py + PANEL_H - 26, result, 26, RED, 'start', bold=True)


def fig_faults():
    a = Art(2260, 1025)
    cols = (0, 1140)
    rows = (0, 520)
    panel(a, cols[0], rows[0], 'parameter',
          'A value changes. Nothing moves.',
          'R1a  10 kΩ → 2.5 kΩ',
          'corner 995 → 1 151 kHz — out of band',
          red=('Ra',), newval={'Ra': '2.5 kΩ'})
    panel(a, cols[1], rows[0], 'structural',
          'A part is deleted.',
          'C2g  removed',
          'corner 719 kHz, and only −27 dB at 5 MHz',
          gone=('Cg',), red=('Cg',), second=True,
          newval={'Cg': 'gone'})
    panel(a, cols[0], rows[1], 'connectivity',
          'A wire goes somewhere else.',
          'XA1  the amplifier’s two inputs swapped',
          'gain at 10 kHz: 0.0 → −153 dB. The signal is gone.',
          swap=True)
    panel(a, cols[1], rows[1], 'combined',
          'Two or three at once.',
          'C1f ×4  ·  R1a ×0.25  ·  C2g removed',
          'two specs fail — and fixing one of them is not enough',
          red=('Ra', 'Cf'),
          newval={'Ra': '2.5 kΩ', 'Cf': '68.9 pF'},
          note='…  and C2g deleted over in stage 2')
    return a


# ------------------------------------------------------------------ figure 3

GREEN = '#1E7A34'


def fig_notfault():
    a = Art(2260, 540)
    for i, (px, title, note, red, col, nv, result) in enumerate([
            (0, 'A huge edit that is NOT a fault', 'GOOD',
             (), GREEN, None,
             'gain +0.07 dB  ·  corner 994 kHz  ·  −51.3 dB at 5 MHz '
             '— all three still pass'),
            (1140, 'A small edit that IS a fault', 'BAD',
             ('Ra',), RED, {'Ra': '2.5 kΩ'},
             'gain −0.01 dB  ·  corner 1 151 kHz  ·  −45.7 dB at '
             '5 MHz — the corner fails')]):
        a.box(px + 10, 8, PANEL_W - 20, 524, '#DADADA', PAPER, 2, rx=10)
        a.text(px + 44, 60, title, 31, col, 'start', bold=True)
        a.text(px + 44, 100, 'inside the amplifier: an input transistor’s '
               'width → 5% of design' if i == 0 else
               'R1a  10 kΩ → 2.5 kΩ   (one number, one line)',
               25, GREY, 'start', mono=(i == 1))
        sub = Art(PANEL_W, 520)
        stage(sub, 64, R_LBL, R_VAL, red=red, newval=nv, amp='A1',
              out_label='o1')
        if i == 0:
            sub.box(64 + X_AMP - 8, Y_RAIL - 72, 186, 150, col, 'none', 6,
                    rx=12, dash='12,9')
        a.p.append(f'<g transform="translate({px},{DROP - 32}) scale({SCALE})">'
                   + ''.join(sub.p) + '</g>')
        a.text(px + 44, 500, result, 24, col, 'start', bold=True)
    return a


# ------------------------------------------------------------------- checks

QUOTES = [
    ('R1a', 'R1a in s1a 10000.0'),
    ('R1b', 'R1b s1a s1b 10000.0'),
    ('C1f', 'C1f s1a o1 1.722693e-11'),
    ('C1g', 'C1g s1b 0 1.470389e-11'),
    ('R2a', 'R2a o1 s2a 10000.0'),
    ('R2b', 'R2b s2a s2b 10000.0'),
    ('C2f', 'C2f s2a o2 4.159037e-11'),
    ('C2g', 'C2g s2b 0 6.090423e-12'),
    ('XA1', 'XA1 nib_A1 o1 s1b o1 0 vdd SimpleTwoStageOpAmp_SimpleOpAmp1_1'),
    ('XA2', 'XA2 nib_A2 o2 s2b o2 0 vdd SimpleTwoStageOpAmp_SimpleOpAmp1_1'),
]


def check():
    """Every value printed on a figure must still be the released value."""
    spice = (REL / 'reference' / 'dut.spice').read_text()
    have = {}
    for ln in spice.splitlines():
        t = ln.split()
        if t and not ln.startswith(('*', '.', ' ')):
            have[t[0]] = ' '.join(t)
    bad = 0
    for name, quoted in QUOTES:
        if have.get(name) != quoted:
            print(f'MISMATCH {name}: figure quotes\n    {quoted}\n  '
                  f'but the netlist says\n    {have.get(name)}')
            bad += 1
    if bad:
        sys.exit(f'{bad} quoted netlist line(s) no longer match the dataset')
    print(f'check: {len(QUOTES)} netlist lines match {REL.name}')


# ------------------------------------------------------------------- output

def render(name, art, px_w):
    OUT.mkdir(exist_ok=True)
    svg = OUT / f'{name}.svg'
    svg.write_text(art.svg(), encoding='utf8')
    px_h = int(round(px_w * art.h / art.w))
    subprocess.run(
        ['soffice', '--headless', '--convert-to',
         f'png:writer_png_Export:PixelWidth={px_w},PixelHeight={px_h}',
         '--outdir', str(OUT), str(svg)],
        check=True, capture_output=True)
    png = OUT / f'{name}.png'
    print(f'  {png.name}  {px_w}x{px_h}  '
          f'{png.stat().st_size // 1024} KB' if png.is_file() else f'  FAILED {name}')


if __name__ == '__main__':
    check()
    render('f1-00-reference', fig_reference(), 2200)
    render('f1-01-faults', fig_faults(), 2260)
    render('f1-02-notfault', fig_notfault(), 2260)
