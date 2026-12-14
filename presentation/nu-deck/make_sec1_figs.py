#!/usr/bin/env python3
"""The two figures for the opening of the talk.

    fig-loop         the six steps a person takes, with the two that need a
                     simulator marked — the two the experiment removes
    fig-conditions   what each condition actually receives back, drawn light
                     to sit on the template's white layout

The condition B and C panels are not mock-ups. They are what
dataset-build/stage5-eval/simulate.py prints, for a real fault instance:
filter_F1_sallen_key_lp4 / rb6-param-passive-res (R1a x0.25). The metric
values come from dataset-release/dataset.json and the verdicts and deviation
column are recomputed here with that file's own formulas, so `check()` fails
if either drifts.

    python3 make_sec1_figs.py
"""

from __future__ import annotations
import json, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / 'figures'
ROOT = HERE.parents[1]
REL = ROOT / 'dataset-release'

INK = '#000000'
GREY = '#6B6B6B'
RED = '#D41B2C'
PAPER = '#FFFFFF'
RULE = '#D4D5D4'
# The three condition panels. These were a dark palette until the slide moved
# onto the template's white layout; the names are kept so the drawing code
# below reads the same either way.
DARK = PAPER
CARD = '#FAFAFA'
EDGE = '#D4D5D4'
ONDARK = '#1A1A1A'
DIM = '#6B6B6B'
GREEN = '#1E7B34'

MONO = 'Consolas,"Courier New",monospace'
SANS = 'Calibri,Carlito,Arial,sans-serif'


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


class Art:
    def __init__(self, w, h, bg=PAPER):
        self.p, self.w, self.h, self.bg = [], w, h, bg

    def box(self, x, y, w, h, stroke, fill='none', sw=3, rx=0, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
                      f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def line(self, x1, y1, x2, y2, c=INK, w=3, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.p.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                      f'stroke="{c}" stroke-width="{w}" stroke-linecap="round"{d}/>')

    def path(self, d, c=INK, w=3, fill='none', dash=None):
        dd = f' stroke-dasharray="{dash}"' if dash else ''
        self.p.append(f'<path d="{d}" fill="{fill}" stroke="{c}" '
                      f'stroke-width="{w}" stroke-linecap="round"{dd}/>')

    def text(self, x, y, s, size=24, c=INK, anchor='start', bold=False,
             mono=False, italic=False):
        self.p.append(
            f'<text x="{x}" y="{y}" font-family=\'{MONO if mono else SANS}\' '
            f'font-size="{size}" fill="{c}" text-anchor="{anchor}"'
            f'{" font-weight=\"bold\"" if bold else ""}'
            f'{" font-style=\"italic\"" if italic else ""}'
            f' xml:space="preserve">{esc(s)}</text>')

    def arrow(self, x, y, size=16, c=INK, direction='r'):
        d = {'r': f'M {x},{y - size} l {size * 1.4},{size} l {-size * 1.4},{size} z',
             'l': f'M {x},{y - size} l {-size * 1.4},{size} l {size * 1.4},{size} z',
             'u': f'M {x - size},{y} l {size},{-size * 1.4} l {size},{size * 1.4} z'}[direction]
        self.p.append(f'<path d="{d}" fill="{c}"/>')

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'viewBox="0 0 {self.w} {self.h}" width="{self.w}" '
                f'height="{self.h}">'
                f'<rect width="{self.w}" height="{self.h}" fill="{self.bg}"/>'
                + ''.join(self.p) + '</svg>')


# ------------------------------------------------------------------- figure 1

STEPS = [
    ('1', ['Read the', 'specification.'], False),
    ('2', ['Read the netlist', 'as a circuit.'], False),
    ('3', ['Simulate.', 'What fails?'], True),
    ('4', ['Reason back', 'to a cause.'], False),
    ('5', ['Check what is', 'always true.'], False),
    ('6', ['Change one thing.', 'Confirm.'], True),
]

BW, BH, GAP = 338, 340, 42
X0 = 11                      # keep the end boxes inside the canvas
TOP = 40
LOOP = 448                   # the return arc from step 6 back to step 3
RULE_Y = 548


def fig_loop():
    """Six steps, with the two that need a simulator filled solid.

    The contrast is the argument: those two are exactly what condition A
    removes, so they are drawn as a different kind of object, not as the
    same box with a different border.
    """
    a = Art(2260, 640)
    for i, (n, lines, needs_sim) in enumerate(STEPS):
        x = X0 + i * (BW + GAP)
        if needs_sim:
            a.box(x, TOP, BW, BH, RED, RED, 2, rx=14)
            num_c, txt_c = '#F6B9C0', PAPER
        else:
            a.box(x, TOP, BW, BH, '#C9CAC8', PAPER, 2, rx=14)
            num_c, txt_c = GREY, INK
        a.text(x + 28, TOP + 70, n, 46, num_c, bold=True, mono=True)
        for j, ln in enumerate(lines):
            a.text(x + 28, TOP + 166 + j * 48, ln, 34, txt_c)
        if i < len(STEPS) - 1:
            a.line(x + BW + 8, TOP + BH / 2, x + BW + GAP - 24,
                   TOP + BH / 2, '#B9BAB8', 3)
            a.arrow(x + BW + GAP - 22, TOP + BH / 2, 13, '#B9BAB8')

    # the loop: step 6 sends you back to step 3 until it is right
    y0 = TOP + BH
    x6, x3 = X0 + 5 * (BW + GAP) + BW / 2, X0 + 2 * (BW + GAP) + BW / 2
    a.path(f'M {x6},{y0} L {x6},{LOOP} L {x3},{LOOP} L {x3},{y0 + 24}',
           '#9A9A9A', 4)
    a.arrow(x3, y0 + 10, 14, '#9A9A9A', 'u')
    a.text((x6 + x3) / 2, LOOP + 48, 'until it passes', 32, GREY, 'middle',
           italic=True)

    a.line(0, RULE_Y, 2260, RULE_Y, RULE, 2)
    a.text(0, RULE_Y + 58, 'The two filled steps are the only two that need '
           'a simulator \u2014 and those are exactly what we take away.',
           40, RED, bold=True)
    return a


# ------------------------------------------------------------------- figure 2

CASE = ('filter_F1_sallen_key_lp4', 'rb6-param-passive-res')
SPECS = {
    'gain_10k_dB': {'op': 'between', 'lo': -0.3, 'hi': 0.3},
    'f3dB_Hz': {'op': 'between', 'lo': 950000.0, 'hi': 1050000.0},
    'att_5M_dB': {'op': '<', 'limit': -45},
}


def _req(s):
    if s['op'] == 'between':
        return f"between {s['lo']:g} and {s['hi']:g}"
    return f"{s['op']} {s['limit']:g}"


def _eng(v):
    for div, suf in ((1e6, 'M'), (1e3, 'k')):
        if abs(v) >= div:
            return f'{v / div:g}{suf}'
    return f'{v:g}'


def _req_short(s):
    """The target column, abbreviated. The caption says so."""
    if s['op'] == 'between':
        return f"{_eng(s['lo'])} .. {_eng(s['hi'])}"
    return f"{s['op']} {_eng(s['limit'])}"


def _ok(v, s):
    if s['op'] == 'between':
        return s['lo'] <= v <= s['hi']
    return v > s['limit'] if s['op'] == '>' else v < s['limit']


def _dev(v, s):
    if s['op'] == 'between':
        if v < s['lo']:
            return (v - s['lo']) / abs(s['lo']) * 100 if s['lo'] else None
        if v > s['hi']:
            return (v - s['hi']) / abs(s['hi']) * 100 if s['hi'] else None
        mid = (s['lo'] + s['hi']) / 2
        return (v - mid) / abs(mid) * 100 if mid else 0.0
    return (v - s['limit']) / abs(s['limit']) * 100 if s['limit'] else None


def metrics():
    d = json.loads((REL / 'dataset.json').read_text())
    for i in d['instances']:
        if (i['circuit'], i['name']) == CASE:
            return i['metrics_nominal'], i['failing_specs']
    sys.exit(f'instance not found: {CASE}')


def short(v, n=10):
    s = repr(v)
    return s if len(s) <= n else s[:n] + '…'


PW = (518, 754, 936)
PH = 760
PY = 92


def panel_frame(a, x, w, tag, head, said):
    """Each panel leads with the one sentence that matters, in plain words.
    The terminal text underneath is the evidence, not the message."""
    a.box(x, PY, w, PH - PY - 56, EDGE, CARD, 2, rx=14)
    a.text(x + 30, 50, tag, 30, RED, bold=True, mono=True)
    a.text(x + 30, PY + 58, head, 40, INK, bold=True)
    for i, ln in enumerate(said.split('\n')):
        a.text(x + 30, PY + 118 + i * 44, ln, 32, ONDARK)
    a.line(x + 30, PY + 190, x + w - 30, PY + 190, EDGE, 2)


def fig_conditions():
    m, failing = metrics()
    a = Art(2260, PH, DARK)
    xs = [6, 544, 1318]
    top = PY + 236

    # ---- A ---------------------------------------------------------------
    x = xs[0]
    panel_frame(a, x, PW[0], 'CONDITION A', 'no simulator',
                'You get nothing back.\nYou reason it out.')
    a.text(x + 30, top - 12, 'the tools it has', 26, DIM)
    y = top + 24
    for t in ('read_task', 'submit_candidate'):
        a.text(x + 30, y, '\u2713  ' + t, 28, ONDARK, mono=True)
        y += 52
    a.text(x + 30, y, '\u2717  simulate', 28, RED, mono=True)
    a.text(x + 30, y + 86, 'Not disabled, not', 27, DIM)
    a.text(x + 30, y + 122, 'rate-limited. It is', 27, DIM)
    a.text(x + 30, y + 158, 'not on the list.', 27, DIM)

    # ---- B ---------------------------------------------------------------
    x = xs[1]
    panel_frame(a, x, PW[1], 'CONDITION B', 'raw numbers',
                'You get numbers about your own fix.\n'
                'Whether they are good is your problem.')
    a.text(x + 30, top - 12, 'simulate, on the agent\u2019s own repair',
           26, DIM)
    a.text(x + 30, top + 20, '$ simulate', 28, GREEN, mono=True)
    a.text(x + 30, top + 60, '[call 1/5] candidate 1', 24, DIM, mono=True)
    y = top + 118
    for k in SPECS:
        a.text(x + 30, y, f'{k} = {m[k]!r}', 26, ONDARK, mono=True)
        y += 52

    # ---- C ---------------------------------------------------------------
    x = xs[2]
    panel_frame(a, x, PW[2], 'CONDITION C', 'pass / fail table',
                'You get a verdict on your own fix.\n'
                'Same run, same numbers, already graded.')
    a.text(x + 30, top - 12, 'simulate, on the agent\u2019s own repair',
           26, DIM)
    a.text(x + 30, top + 20, '$ simulate', 28, GREEN, mono=True)
    a.text(x + 30, top + 60, '[call 1/5] candidate 1', 24, DIM, mono=True)
    y = top + 110
    # all five columns the harness actually prints (simulate.py:82)
    cx = (x + 30, x + 280, x + 500, x + 800, x + PW[2] - 30)
    anc = ('start', 'start', 'start', 'end', 'end')
    for i, h in enumerate(('metric', 'value', 'target', 'deviation',
                           'result')):
        a.text(cx[i], y, h, 25, DIM, mono=True, anchor=anc[i])
    a.line(x + 30, y + 18, x + PW[2] - 30, y + 18, EDGE, 2)
    y += 60
    for k, s_ in SPECS.items():
        v = m[k]
        ok = _ok(v, s_)
        d = _dev(v, s_)
        a.text(cx[0], y, k, 26, ONDARK, mono=True)
        a.text(cx[1], y, short(v), 26, ONDARK, mono=True)
        a.text(cx[2], y, _req_short(s_), 26, ONDARK, mono=True)
        a.text(cx[3], y, 'n/a' if d is None else f'{d:+.1f}%', 26, ONDARK,
               'end', mono=True)
        a.text(cx[4], y, 'PASS' if ok else 'FAIL', 27,
               GREEN if ok else RED, 'end', bold=True, mono=True)
        y += 52

    a.text(6, PH - 14,
           'One real call, shown three times: filter_F1 / '
           'rb6-param-passive-res, R1a \u00d70.25. Values truncated and '
           'targets abbreviated to fit.', 24, DIM)
    return a


# --------------------------------------------------------------------- checks

def check():
    """The B and C panels have to agree with the dataset and with the
    harness's own pass rule, or they are a mock-up pretending to be a record."""
    m, failing = metrics()
    spec = json.loads((REL / 'circuits' / CASE[0] / 'reference' /
                       'spec.json').read_text())['visible_specs']
    bad = []
    for k, s in SPECS.items():
        got = spec.get(k, {})
        if s['op'] != got.get('op'):
            bad.append(f'{k}: op {s["op"]!r} vs {got.get("op")!r}')
        for f in ('lo', 'hi', 'limit'):
            if f in s and s[f] != got.get(f):
                bad.append(f'{k}.{f}: {s[f]} vs {got.get(f)}')
    drawn = sorted(k for k, s in SPECS.items() if not _ok(m[k], s))
    if drawn != sorted(failing):
        bad.append(f'FAIL marks {drawn} but the dataset says {sorted(failing)}')
    if bad:
        print('\n'.join('MISMATCH ' + b for b in bad))
        sys.exit(f'{len(bad)} mismatch(es) against the released dataset')
    print(f'check: {len(SPECS)} specs and the {len(failing)} failing mark(s) '
          f'match {CASE[1]}')


# --------------------------------------------------------------------- output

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
    check()
    render('fig-loop', fig_loop(), 2260)
    render('fig-conditions', fig_conditions(), 2260)
