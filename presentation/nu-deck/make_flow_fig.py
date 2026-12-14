#!/usr/bin/env python3
"""fig-flow: what a person actually does when handed a broken circuit.

A flow chart, not a row of boxes: it has a start node, a decision, a way out
and a way back round. The two steps drawn in red are the two that need a
simulator, which is exactly what condition A removes.

The loop goes from step 6 back to step 4, not back to step 3. Step 6 already
runs the circuit, so what you lack after a failed repair is a better guess,
not another measurement.

    python3 make_flow_fig.py        # -> figures/fig-flow.png / .svg
"""

from __future__ import annotations
from make_sec1_figs import Art, render, INK, GREY, RED, PAPER

W, H = 2260, 700

BW, BH, GAP = 320, 230, 36
X0, TOP = 108, 18
EDGE = '#C9CAC8'
SOFT = '#9A9A9A'

STEPS = [
    ('1', ['Find out what', 'it should do'], False),
    ('2', ['Work out what', 'the circuit is'], False),
    ('3', ['Run it, and see', 'what fails'], True),
    ('4', ['Guess which', 'part is wrong'], False),
    ('5', ['Check the rules', 'a good one obeys'], False),
    ('6', ['Change it, and', 'run it again'], True),
]

cx = lambda i: X0 + i * (BW + GAP) + BW / 2


def fig_flow():
    a = Art(W, H)
    mid = TOP + BH / 2

    # start node, the way in
    a.p.append(f'<circle cx="46" cy="{mid}" r="20" fill="{INK}"/>')
    a.line(66, mid, X0 - 26, mid, SOFT, 4)
    a.arrow(X0 - 24, mid, 13, SOFT)

    for i, (n, lines, needs_sim) in enumerate(STEPS):
        x = X0 + i * (BW + GAP)
        if needs_sim:
            a.box(x, TOP, BW, BH, RED, RED, 2, rx=14)
            num_c, txt_c = '#F6B9C0', PAPER
        else:
            a.box(x, TOP, BW, BH, EDGE, PAPER, 2, rx=14)
            num_c, txt_c = GREY, INK
        a.text(x + 24, TOP + 62, n, 42, num_c, bold=True, mono=True)
        for j, ln in enumerate(lines):
            a.text(x + 24, TOP + 142 + j * 44, ln, 30, txt_c)
        if i < len(STEPS) - 1:
            a.line(x + BW + 6, mid, x + BW + GAP - 22, mid, SOFT, 3)
            a.arrow(x + BW + GAP - 20, mid, 12, SOFT)

    # step 6 drops into the decision
    dcx, dcy, dw, dh = cx(5), 430, 180, 108
    a.line(dcx, TOP + BH + 4, dcx, dcy - dh - 14, SOFT, 4)
    a.arrow(dcx, dcy - dh - 12, 13, SOFT, 'd') if False else None
    a.path(f'M {dcx},{dcy - dh - 12} l -13,-18 l 26,0 z', SOFT, 0, SOFT)
    a.path(f'M {dcx},{dcy - dh} L {dcx + dw},{dcy} L {dcx},{dcy + dh} '
           f'L {dcx - dw},{dcy} Z', EDGE, 3, PAPER)
    a.text(dcx, dcy - 8, 'Does it pass', 30, INK, 'middle')
    a.text(dcx, dcy + 34, 'everything now?', 30, INK, 'middle')

    # yes: out of the loop
    a.line(dcx, dcy + dh, dcx, 588, SOFT, 4)
    a.path(f'M {dcx},{600} l -13,-18 l 26,0 z', SOFT, 0, SOFT)
    a.text(dcx + 18, dcy + dh + 44, 'yes', 28, GREY, italic=True)
    a.box(dcx - 150, 600, 300, 76, INK, INK, 2, rx=38)
    a.text(dcx, 650, 'Fixed.', 34, PAPER, 'middle', bold=True)

    # no: back to the guess, because step 6 already measured
    back = cx(3)
    a.line(dcx - dw, dcy, back, dcy, SOFT, 4)
    a.line(back, dcy, back, TOP + BH + 26, SOFT, 4)
    a.arrow(back, TOP + BH + 12, 14, SOFT, 'u')
    a.text((dcx - dw + back) / 2, dcy - 18, 'no, still broken', 28, GREY,
           'middle', italic=True)
    return a


def check(a):
    """Nothing may run off the canvas, and the loop must land on step 4."""
    import re
    svg = a.svg()
    for m in re.finditer(r'x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)"', svg):
        for v, lim in zip(m.groups(), (W, H, W, H)):
            assert 0 <= float(v) <= lim, f'line leaves the canvas: {m.group(0)}'
    assert abs(cx(3) - 1336.0) < 1, 'the "no" arrow no longer points at step 4'
    assert sum(s[2] for s in STEPS) == 2, 'exactly two steps need a simulator'


if __name__ == '__main__':
    art = fig_flow()
    check(art)
    render('fig-flow', art, 2260)
