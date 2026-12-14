#!/usr/bin/env python3
"""The generate-and-check pipeline, as one figure.

Top row: where the 1207 candidates come from. Bottom row: the gates each one
has to clear, with what died at each.

Nothing on this figure is typed in by hand. `numbers()` re-derives every count
from dataset-build/stage4-faults/instances/*/*.json, and `check()` reconciles
the survivors against the released dataset-release/dataset.json, so the
picture cannot drift away from the build it claims to describe.

    python3 make_pipeline_fig.py
"""

from __future__ import annotations
import collections, json, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / 'figures'
ROOT = HERE.parents[1]
BUILD = ROOT / 'dataset-build' / 'stage4-faults' / 'instances'
RELEASE = ROOT / 'dataset-release' / 'dataset.json'

INK = '#000000'
GREY = '#6B6B6B'
FAINT = '#9A9A9A'
RED = '#D41B2C'
PAPER = '#FFFFFF'
RULE = '#D4D5D4'
TINT = '#F4F4F3'

SANS = 'Calibri,Carlito,Arial,sans-serif'
MONO = 'Consolas,"Courier New",monospace'

# which generation_method belongs to which way of proposing a candidate
ENUM = {'mirror', 'port_order', 'value_shape', 'gate', 'rail', 'short',
        'flavour', 'mismatch', 'polarity', 'family'}
STACK = {'combined', 'combined_3', 'subtle_chain', 'subtle_single'}

# the gates, in the order verify() applies them (generate.py:96)
GATES = [
    ('does it still\nsimulate?', 'does not simulate',
     'the solver never converges'),
    ('does a spec that\nused to pass now fail?', 'still passes',
     'the change was real and\nthe circuit did not care'),
    ('does the reverse patch\nrestore the reference?', 'not reversible',
     'all 795 that reached this gate\nreversed byte-for-byte'),
    ('is it different from\neverything kept so far?', 'duplicate',
     'the same faulty netlist\narrived twice'),
]


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


class Art:
    def __init__(self, w, h):
        self.p, self.w, self.h = [], w, h

    def box(self, x, y, w, h, stroke, fill=PAPER, sw=2, rx=0):
        self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
                      f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def line(self, x1, y1, x2, y2, c=INK, w=2, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.p.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                      f'stroke="{c}" stroke-width="{w}" stroke-linecap="round"{d}/>')

    def text(self, x, y, s, size=24, c=INK, anchor='start', bold=False,
             mono=False, italic=False):
        self.p.append(
            f'<text x="{x}" y="{y}" font-family=\'{MONO if mono else SANS}\' '
            f'font-size="{size}" fill="{c}" text-anchor="{anchor}"'
            f'{" font-weight=\"bold\"" if bold else ""}'
            f'{" font-style=\"italic\"" if italic else ""}'
            f' xml:space="preserve">{esc(s)}</text>')

    def lines(self, x, y, s, size=24, c=INK, anchor='start', step=34,
              bold=False):
        for i, ln in enumerate(s.split('\n')):
            self.text(x, y + i * step, ln, size, c, anchor, bold)

    def arrow(self, x, y, size=13, c=INK, direction='r'):
        d = {'r': f'M {x},{y - size} l {size * 1.5},{size} l {-size * 1.5},{size} z',
             'd': f'M {x - size},{y} l {size},{size * 1.5} l {size},{-size * 1.5} z'}[direction]
        self.p.append(f'<path d="{d}" fill="{c}"/>')

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'viewBox="0 0 {self.w} {self.h}" width="{self.w}" '
                f'height="{self.h}"><rect width="{self.w}" height="{self.h}" '
                f'fill="{PAPER}"/>' + ''.join(self.p) + '</svg>')


# ----------------------------------------------------------------- the counts

def numbers():
    """Candidates and survivors per source, and what each gate rejected."""
    src = collections.Counter()
    kept_src = collections.Counter()
    rej = collections.Counter()
    for f in sorted(BUILD.glob('*/*.json')):
        for i in json.loads(f.read_text())['instances']:
            m = i.get('generation_method', '?')
            g = ('rules' if m == 'rule_based' else
                 'fuzz' if m == 'fuzzed' else
                 'enum' if m in ENUM else
                 'stack' if m in STACK else None)
            if g is None:
                sys.exit(f'unknown generation_method {m!r} in {f}')
            src[g] += 1
            if i.get('status') in ('retained', 'kept'):
                kept_src[g] += 1
            else:
                r = i.get('reason') or ''
                for _, key, _ in GATES:
                    if key in r:
                        rej[key] += 1
                        break
                else:
                    sys.exit(f'unrecognised rejection reason in {f}: {r[:80]}')
    return src, kept_src, rej


def check(src, kept_src, rej):
    total = sum(src.values())
    kept = sum(kept_src.values())
    if total - sum(rej.values()) != kept:
        sys.exit(f'{total} candidates minus {sum(rej.values())} rejected '
                 f'is not {kept} kept')
    released = len(json.loads(RELEASE.read_text())['instances'])
    if released != kept:
        sys.exit(f'the build kept {kept} but the released dataset holds '
                 f'{released}')
    # the four numbers drawn on the source cards are the whole dataset
    if sum(kept_src[k] for k, _, _ in SRC) != released:
        sys.exit('the four source cards do not add up to the released set')
    print(f'check: {total} candidates, {kept} kept, and the release agrees')


# ----------------------------------------------------------------- the figure

SRC = [('rules', 'Seven rules we wrote',
        'the part an engineer would suspect'),
       ('fuzz', 'Random edits',
        'random, but the same random every run'),
       ('enum', 'Every possible edit',
        'we tried them all, not a sample'),
       ('stack', 'Hard-to-spot edits',
        'no single line looks wrong')]

# one row of the funnel per gate, in the order verify() applies them
FUNNEL = ['1 · does the circuit still run?',
          '2 · does something now fail that used to pass?',
          '3 · can we undo it exactly?',
          '4 · is it one we have not seen?']

W = 2320
SW, SGAP = 560, 26          # source card
ROW1, ROW1H = 46, 196

FUN_Y, FUN_STEP = 390, 76   # the funnel rows
BAR_X, BAR_MAX, BAR_H = 1000, 1180, 46
NUM_X = 940                 # right edge of the rejected count
CNT_X = 2306                # right edge of the survivor count
H = 756


def funnel_rows(src, rej):
    """(label, rejected, still alive) a row, in the order verify() applies them."""
    total = sum(src.values())
    alive = total
    rows = [('everything we tried', None, total)]
    for q, (_, key, _) in zip(FUNNEL, GATES):
        n = rej[key]
        alive -= n
        rows.append((q, n, alive))
    return total, rows


# --- the tests on their own, for the main deck ---------------------------
TW, TH = 2320, 624
T_Y, T_STEP = 120, 112
T_BAR_X, T_BAR_MAX, T_BAR_H = 1120, 1030, 66
T_NUM_X, T_CNT_X = 1060, 2306


def build_tests(src, rej):
    """Slide 8 proper: 1207 in, four tests, 780 out. Nothing else."""
    a = Art(TW, TH)
    a.text(0, 30, 'FOUR TESTS, IN THIS ORDER', 28, GREY, bold=True, mono=True)
    total, rows = funnel_rows(src, rej)
    for i, (label, cut, left) in enumerate(rows):
        y = T_Y + i * T_STEP
        last = i == len(rows) - 1
        a.text(0, y + 6, label, 38, INK, bold=i == 0 or last)
        if cut is not None:
            a.text(T_NUM_X, y + 8, f'\u2212{cut}', 42,
                   RED if cut else FAINT, 'end', bold=True, mono=True)
        w = T_BAR_MAX * left / total
        a.box(T_BAR_X, y - T_BAR_H + 18, T_BAR_MAX, T_BAR_H, 'none', TINT,
              0, rx=8)
        a.box(T_BAR_X, y - T_BAR_H + 18, w, T_BAR_H, 'none',
              RED if last else '#3C3C3C', 0, rx=8)
        a.text(T_CNT_X, y + 8, f'{left} kept' if last else str(left), 42,
               RED if last else INK, 'end', bold=True, mono=True)
    return a


def wrap(text, n):
    out, line = [], ''
    for w in text.split():
        if line and len(line) + 1 + len(w) > n:
            out.append(line); line = w
        else:
            line = f'{line} {w}'.strip()
    out.append(line)
    return out


# --- the four sources on their own, for the main deck --------------------
# one concrete instance of each, so the cards are not four abstractions
EXAMPLE = {'rules': 'e.g. delete the diode load',
           'fuzz':  'e.g. a resistor 10x too big',
           'enum':  'e.g. every port pair, swapped',
           'stack': 'e.g. three harmless changes'}

SX0, SCW, SCGAP = 4, 551, 36
SH = 600


def build_sources(src, kept_src):
    """Slide 8 proper: where the 780 come from, and nothing else."""
    a = Art(W, SH)
    a.text(SX0, 32, 'FOUR WAYS WE BREAK A CIRCUIT', 28, GREY, bold=True,
           mono=True)
    for i, (key, head, body) in enumerate(SRC):
        x = SX0 + i * (SCW + SCGAP)
        a.box(x, 62, SCW, 470, RULE, TINT, 2, rx=14)
        a.text(x + 30, 136, head, 46, INK, bold=True)
        for li, ln in enumerate(wrap(body, 31)):
            a.text(x + 30, 196 + li * 40, ln, 30, GREY)
        n = str(kept_src[key])
        a.text(x + 30, 400, n, 96, RED, bold=True, mono=True)
        a.text(x + 30 + 59 * len(n) + 16, 398, 'faults', 34, GREY)
        a.line(x + 30, 440, x + SCW - 30, 440, RULE, 2)
        a.text(x + 30, 492, EXAMPLE[key], 28, FAINT)
    total = sum(kept_src[k] for k, _, _ in SRC)
    a.text(SX0, 584, f'They add up to {total} \u2014 the whole dataset. Each one '
                     f'had to survive four tests first; the appendix has them.',
           30, GREY)
    return a


def build(src, kept_src, rej):
    a = Art(W, H)

    # ---- row 1: where the candidates come from --------------------------
    a.text(0, 28, 'FOUR WAYS WE BREAK A CIRCUIT', 26, GREY, bold=True,
           mono=True)
    for i, (key, head, body) in enumerate(SRC):
        x = i * (SW + SGAP)
        a.box(x, ROW1, SW, ROW1H, RULE, TINT, 2, rx=12)
        a.text(x + 26, ROW1 + 54, head, 36, INK, bold=True)
        a.text(x + 26, ROW1 + 96, body, 26, GREY)
        n = str(kept_src[key])
        a.text(x + 26, ROW1 + 160, n, 50, RED, bold=True, mono=True)
        a.text(x + 26 + 31 * len(n) + 14, ROW1 + 158, 'faults', 28, GREY)

    # ---- the funnel: one bar a gate, width proportional to survivors ----
    a.text(0, 322, 'FOUR TESTS, IN THIS ORDER', 26, GREY, bold=True,
           mono=True)
    total, rows = funnel_rows(src, rej)

    for i, (label, cut, left) in enumerate(rows):
        y = FUN_Y + i * FUN_STEP
        last = i == len(rows) - 1
        a.text(0, y + 4, label, 30, INK if last or i == 0 else INK,
               bold=i == 0 or last)
        if cut is not None:
            a.text(NUM_X, y + 6, f'\u2212{cut}', 34,
                   RED if cut else FAINT, 'end', bold=True, mono=True)
        w = BAR_MAX * left / total
        a.box(BAR_X, y - BAR_H + 12, BAR_MAX, BAR_H, 'none', TINT, 0, rx=6)
        a.box(BAR_X, y - BAR_H + 12, w, BAR_H, 'none',
              RED if last else '#3C3C3C', 0, rx=6)
        a.text(CNT_X, y + 6, f'{left} kept' if last else str(left), 34,
               RED if last else INK, 'end', bold=True, mono=True)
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
    s, k, r = numbers()
    check(s, k, r)
    render('fig-sources', build_sources(s, k), 2320)
    render('fig-tests', build_tests(s, r), 2320)
    render('fig-pipeline', build(s, k, r), 2320)
