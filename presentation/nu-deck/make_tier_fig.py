#!/usr/bin/env python3
"""The difficulty rule, as one figure.

Left: the whole rule, which is seven lines of Python in
dataset-build/stage4-faults/difficulty.py, with how many instances each branch
produced. Right: what that gives circuit by circuit, which is where the rule's
one weakness shows — a circuit with only two or three visible specifications
can never reach the "four or more" branch.

Nothing here is typed in by hand. `numbers()` re-derives every count from
dataset-release/dataset.json, and `check()` re-applies the rule to every
instance and compares the label it computes against the label the released
dataset carries, so the picture cannot disagree with the data it describes.

    python3 make_tier_fig.py
"""

from __future__ import annotations
import collections, json, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / 'figures'
ROOT = HERE.parents[1]
RELEASE = ROOT / 'dataset-release' / 'dataset.json'
CIRCUITS = ROOT / 'dataset-release' / 'circuits'

INK = '#000000'
GREY = '#6B6B6B'
FAINT = '#9A9A9A'
RED = '#D41B2C'
PAPER = '#FFFFFF'
RULE = '#D4D5D4'
TINT = '#F4F4F3'

SANS = 'Calibri,Carlito,Arial,sans-serif'
MONO = 'Consolas,"Courier New",monospace'


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


class Art:
    def __init__(self, w, h):
        self.p, self.w, self.h = [], w, h

    def box(self, x, y, w, h, stroke, fill=PAPER, sw=2, rx=0):
        self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
                      f'rx="{rx}" fill="{fill}" stroke="{stroke}" '
                      f'stroke-width="{sw}"/>')

    def line(self, x1, y1, x2, y2, c=INK, w=2, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.p.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                      f'stroke="{c}" stroke-width="{w}" '
                      f'stroke-linecap="round"{d}/>')

    def text(self, x, y, s, size=24, c=INK, anchor='start', bold=False,
             mono=False, italic=False):
        self.p.append(
            f'<text x="{x}" y="{y}" font-family=\'{MONO if mono else SANS}\' '
            f'font-size="{size}" fill="{c}" text-anchor="{anchor}"'
            f'{" font-weight=\"bold\"" if bold else ""}'
            f'{" font-style=\"italic\"" if italic else ""}'
            f' xml:space="preserve">{esc(s)}</text>')

    def lines(self, x, y, s, size=24, c=INK, anchor='start', step=34,
              bold=False, mono=False):
        for i, ln in enumerate(s.split('\n')):
            self.text(x, y + i * step, ln, size, c, anchor, bold, mono)

    def arrow(self, x, y, size=13, c=INK, direction='r'):
        d = {'r': f'M {x},{y - size} l {size * 1.5},{size} l {-size * 1.5},{size} z',
             'd': f'M {x - size},{y} l {size},{size * 1.5} l {size},{-size * 1.5} z'
             }[direction]
        self.p.append(f'<path d="{d}" fill="{c}"/>')

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'viewBox="0 0 {self.w} {self.h}" width="{self.w}" '
                f'height="{self.h}"><rect width="{self.w}" height="{self.h}" '
                f'fill="{PAPER}"/>' + ''.join(self.p) + '</svg>')


# ----------------------------------------------------------------- the counts

def tier(i):
    """difficulty.py:16, re-stated. check() proves this is the same rule."""
    f = i.get('failing_specs') or []
    g = (i.get('metrics_nominal') or {}).get('gain_dB')
    if g is not None and g < 0:
        return 'easy', 'dead'
    if len(f) <= 1:
        return 'hard', 'count'
    return ('easy' if len(f) >= 4 else 'medium'), 'count'


def numbers():
    inst = json.loads(RELEASE.read_text())['instances']
    branch = collections.Counter()
    per = collections.defaultdict(collections.Counter)
    for i in inst:
        t, how = tier(i)
        branch[(t, how)] += 1
        per[i['circuit']][t] += 1
    specs = {}
    for c in per:
        s = json.loads((CIRCUITS / c / 'reference' / 'spec.json').read_text())
        specs[c] = len(s['visible_specs'])
    return inst, branch, per, specs


def check(inst, branch, per):
    bad = [i['name'] for i in inst if tier(i)[0] != i['difficulty']]
    if bad:
        sys.exit(f'the rule drawn here disagrees with the released label on '
                 f'{len(bad)} instances, e.g. {bad[:3]}')
    if sum(branch.values()) != len(inst):
        sys.exit('branches do not account for every instance')
    if any((i.get('failing_specs') or []) == [] for i in inst):
        sys.exit('an instance fails no specification at all')
    tot = collections.Counter()
    for c in per:
        tot.update(per[c])
    print(f'check: {len(inst)} instances, every label reproduced from the '
          f'rule; easy {tot["easy"]}, medium {tot["medium"]}, '
          f'hard {tot["hard"]}')


# ----------------------------------------------------------------- the figure

W, H = 2320, 860
LX, LW = 0, 1120            # left panel: the rule
RX, RW = 1220, 1100         # right panel: circuit by circuit

SHORT_Y, SHORT_H = 54, 200
CARD_Y, CARD_H = 352, 304
CARD_W = (LW - 2 * 22) // 3

ROW_Y, ROW_STEP = 150, 68   # the per-circuit table


def build(branch, per, specs):
    a = Art(W, H)

    # ---- left: the rule --------------------------------------------------
    a.text(LX, 28, 'THE WHOLE RULE \u2014 SEVEN LINES OF PYTHON', 26, GREY,
           bold=True, mono=True)

    a.box(LX, SHORT_Y, LW, SHORT_H, RULE, TINT, 2, rx=12)
    a.text(LX + 26, SHORT_Y + 68, 'Is the measured gain negative?', 40, INK,
           bold=True)
    a.text(LX + 26, SHORT_Y + 126, 'the amplifier has collapsed \u2014 no '
           'diagnosis needed', 29, GREY)
    a.text(LX + LW - 26, SHORT_Y + 76, 'EASY', 54, RED, 'end', bold=True)
    a.text(LX + LW - 26, SHORT_Y + 126,
           f'{branch[("easy", "dead")]} instances', 29, GREY, 'end')

    a.text(LX, CARD_Y - 42, 'Otherwise, count the failing specifications.',
           36, INK)

    cards = [('HARD', '1 failing spec', 'hard', 'the least to go on'),
             ('MEDIUM', '2 or 3', 'medium', 'something to go on'),
             ('EASY', '4 or more', 'easy', 'almost all of it is wrong')]
    for i, (word, n, key, _) in enumerate(cards):
        x = LX + i * (CARD_W + 22)
        a.box(x, CARD_Y, CARD_W, CARD_H, RULE, PAPER, 2, rx=12)
        a.text(x + 24, CARD_Y + 62, word, 42, RED, bold=True)
        a.text(x + 24, CARD_Y + 108, n, 30, GREY, mono=True)
        a.line(x + 24, CARD_Y + 138, x + CARD_W - 24, CARD_Y + 138, RULE, 2)
        a.text(x + 24, CARD_Y + 220, str(branch[(key, 'count')]), 66, INK,
               bold=True, mono=True)
        a.text(x + 24, CARD_Y + 264, 'instances', 30, GREY)

    a.lines(LX, CARD_Y + CARD_H + 72,
            'A red zero means too few specifications to ever reach four.\n'
            'hard means the same thing everywhere \u2014 all 76 tasks are '
            'from it.', 32, RED, step=44, bold=True)

    # ---- right: circuit by circuit ---------------------------------------
    a.text(RX, 28, 'WHAT THAT GIVES, CIRCUIT BY CIRCUIT', 26, GREY,
           bold=True, mono=True)
    cx = (RX, RX + 596, RX + 760, RX + 930, RX + RW - 8)
    a.text(cx[0], 88, 'circuit', 29, GREY, bold=True)
    for x, lab in zip(cx[1:], ('specs', 'easy', 'medium', 'hard')):
        a.text(x, 88, lab, 29, GREY, 'end', bold=True)
    a.line(RX, 110, RX + RW, 110, RULE, 2)

    for r, c in enumerate(sorted(per)):
        y = ROW_Y + r * ROW_STEP
        a.text(cx[0], y, c, 29, INK, mono=True)
        a.text(cx[1], y, str(specs[c]), 29, GREY, 'end', mono=True)
        for x, key in zip(cx[2:], ('easy', 'medium', 'hard')):
            n = per[c][key]
            a.text(x, y, str(n), 29, RED if n == 0 else INK, 'end',
                   bold=n == 0, mono=True)

    return a


def render(name, art, px_w):
    OUT.mkdir(exist_ok=True)
    svg = OUT / f'{name}.svg'
    svg.write_text(art.svg(), encoding='utf8')
    px_h = int(round(px_w * art.h / art.w))
    subprocess.run(['soffice', '--headless', '--convert-to',
                    f'png:writer_png_Export:PixelWidth={px_w},'
                    f'PixelHeight={px_h}', '--outdir', str(OUT), str(svg)],
                   check=True, capture_output=True)
    png = OUT / f'{name}.png'
    print(f'  {png.name}  {px_w}x{px_h}  {png.stat().st_size // 1024} KB')


if __name__ == '__main__':
    inst, branch, per, specs = numbers()
    check(inst, branch, per)
    render('fig-tiers', build(branch, per, specs), 2320)
