#!/usr/bin/env python3
"""The opening figure: the file on the left, what a person does on the right.

    fig-intro   seven real lines out of a released faulty netlist, beside the
                six steps an engineer takes, with the two that need a
                simulator marked

The netlist lines are not a mock-up. They are copied out of

    dataset-release/circuits/filter_F1_sallen_key_lp4/faults/
        rb6-param-passive-res/faulty_dut.spice

which is the same instance the condition figure on the next slide measures.
One of the seven lines carries the fault, and nothing in the file marks it:
that is the whole point of the slide, so `check()` fails if the drawn lines
stop matching the released file, or if the faulty line is not among them.

    python3 make_intro_fig.py
"""

from __future__ import annotations
import pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from make_sec1_figs import (Art, render, INK, GREY, RED, PAPER,  # noqa: E402
                            RULE)

ROOT = HERE.parents[1]
CASE = ROOT / ('dataset-release/circuits/filter_F1_sallen_key_lp4/faults/'
               'rb6-param-passive-res')

# The body of the filter: the first stage, then the first resistor of the
# second. Everything above this in the file is the op-amp subcircuit, whose
# lines are far too long to set on a slide.
FIRST, LAST = 'R1a', 'R2a'

STEPS = [
    ('1', 'Read the specification.', False),
    ('2', 'Read the netlist as a circuit.', False),
    ('3', 'Simulate. What fails?', True),
    ('4', 'Reason back to a cause.', False),
    ('5', 'Check what is always true.', False),
    ('6', 'Change one thing. Confirm.', True),
]

CARD = '#FAFAFA'
CHIP = '#ECECEC'
W, H = 2260, 770
CW = 1180                     # the netlist card
RX = 1264                     # where the steps begin
# The two red payoff lines live on the slide, not in the figure: set here they
# would have to be wrapped by hand against a fixed canvas width.


def netlist():
    """The drawn lines, taken from the released faulty netlist itself."""
    body = (CASE / 'faulty_dut.spice').read_text().splitlines()
    first = next(i for i, l in enumerate(body) if l.startswith(FIRST + ' '))
    last = next(i for i, l in enumerate(body) if l.startswith(LAST + ' '))
    return body[first:last + 1]


def fig_intro():
    lines = netlist()
    a = Art(W, H)

    # ---- the file ---------------------------------------------------------
    a.box(6, 0, CW, H, RULE, CARD, 2, rx=14)
    a.text(40, 54, 'filter_F1_sallen_key_lp4  /  dut.spice', 26, GREY,
           mono=True)
    a.line(40, 78, CW - 28, 78, RULE, 2)
    y = 200
    for line in lines:
        a.text(40, y, line, 28, INK, mono=True)
        y += 58
    a.text(40, 718, 'Seven lines, copied out of a released fault.',
           26, GREY, italic=True)

    # ---- what a person does ----------------------------------------------
    a.text(RX, 54, 'so here is what a person actually does', 26, GREY)
    y = 108
    for num, said, needs_sim in STEPS:
        fill, edge = (RED, RED) if needs_sim else (CHIP, RULE)
        a.box(RX, y, 58, 58, edge, fill, 2, rx=10)
        a.text(RX + 29, y + 42, num, 32, PAPER if needs_sim else GREY,
               'middle', bold=True, mono=True)
        a.text(RX + 86, y + 41, said, 34, RED if needs_sim else INK,
               bold=needs_sim)
        y += 104
    a.text(RX + 86, 724, 'If it still fails, go round again.', 30, GREY,
           italic=True)
    return a


def check():
    """The lines on the slide have to still be the released file's lines."""
    lines = netlist()
    if len(lines) != 7:
        raise SystemExit(f'expected 7 netlist lines, drew {len(lines)}')
    diff = (CASE / 'change.diff').read_text().splitlines()
    faulty = next(l[2:] for l in diff if l.startswith('+ '))
    if faulty not in lines:
        raise SystemExit(f'the injected line is not on the slide: {faulty!r}')
    healthy = next(l[2:] for l in diff if l.startswith('- '))
    if healthy in lines:
        raise SystemExit('the slide is drawing the healthy netlist')
    longest = max(len(l) for l in lines)
    if longest > 62:
        raise SystemExit(f'a netlist line is {longest} characters and will '
                         f'not fit the card')
    print(f'check: 7 lines from {CASE.name}, carrying {faulty!r}, '
          f'longest {longest} characters')


if __name__ == '__main__':
    check()
    render('fig-intro', fig_intro(), 2260)
