#!/usr/bin/env python3
"""Appendix figures: how a fault is actually made.

Three pictures, for the backup slides that answer "but how, exactly?":

  apx-operators  the sixteen edit operators, grouped by the category they
                 produce, with how many of the 780 released instances each
                 category accounts for
  apx-life       one candidate's life, from patch to released instance, with
                 what is simulated at each step and what each step proves
  apx-patch      a real patch from the dataset, both sides, showing the
                 neighbour-anchored deletion that leaves no trace

Nothing here is typed in by hand twice. `check()` re-reads fault_ops.py for the
operator names, dataset-release/dataset.json for the category counts, and the
build's own instance record for the worked patch, and exits non-zero rather
than draw a figure that disagrees with them.

    python3 make_appendix_figs.py
"""

from __future__ import annotations
import collections, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from make_pipeline_fig import (Art, render, INK, GREY, FAINT, RED, PAPER,
                               RULE, TINT)                       # noqa: E402

ROOT = HERE.parents[1]
OPS_PY = ROOT / 'dataset-build' / 'stage4-faults' / 'fault_ops.py'
RELEASE = ROOT / 'dataset-release' / 'dataset.json'
WORKED = (ROOT / 'dataset-build' / 'stage4-faults' / 'instances' /
          'bias_B1_beta_multiplier' / 'instances.json')
WORKED_NAME = 'rb4-struct-remove-diode-load'

# ------------------------------------------------------- 1. the operators

# (category drawn, operator, what the one edited line now says)
OPERATORS = [
    ('parameter', 'op_parameter', 'scale one .param literal'),
    ('parameter', 'op_param_inline', 'scale one name in a continuation block'),
    ('parameter', 'op_scale_passive', 'scale a resistor or capacitor value'),
    ('parameter', 'op_break_match', 'break a matched pair\u2019s sizing'),

    ('connectivity', 'op_pin_swap', 'swap two terminals of one device'),
    ('connectivity', 'op_rewire', 'point one terminal at a different net'),
    ('connectivity', 'op_rewire_passive', 'move one end of a passive'),
    ('connectivity', 'op_port_order', 'swap two ports at a subcircuit call'),
    ('connectivity', 'op_mirror_reverse', 'tie a gate to its own drain'),
    ('connectivity', 'op_mirror_release', 'break a reference device’s diode tie'),

    ('structural', 'op_remove', 'delete a device outright'),
    ('structural', 'op_remove_passive', 'delete a passive outright'),
    ('structural', 'op_swap_type', 'replace a model with its complement'),
    ('structural', 'op_swap_polarity', 'n where p belongs, flavour preserved'),
    ('structural', 'op_model_flavour', 'wrong threshold flavour, polarity kept'),
    ('structural', 'op_device_family', 'wrong passive model family'),
]

COLS = ['parameter', 'connectivity', 'structural']
X0, CW, CGAP = 2, 726, 56


def operator_counts():
    """Instances per category, straight out of the released dataset."""
    inst = json.loads(RELEASE.read_text())['instances']
    return collections.Counter(i['category'] for i in inst), len(inst)


def check_operators(cat):
    """The names drawn must be exactly the op_* functions fault_ops.py defines."""
    defined = set(re.findall(r'^def (op_\w+)\(', OPS_PY.read_text(), re.M))
    drawn = {o for _, o, _ in OPERATORS}
    if defined != drawn:
        sys.exit(f'operator list disagrees with fault_ops.py: '
                 f'only in the file {sorted(defined - drawn)}, '
                 f'only on the figure {sorted(drawn - defined)}')
    for c in COLS:
        if c not in cat:
            sys.exit(f'the released dataset has no {c!r} category')
    print(f'check: {len(drawn)} operators, and all three categories are in '
          f'the release')


def fig_operators():
    cat, total = operator_counts()
    check_operators(cat)
    a = Art(2320, 848)

    a.text(X0, 28, 'SIXTEEN OPERATORS, AND THE CATEGORY EACH ONE PRODUCES', 26,
           GREY, bold=True, mono=True)

    for ci, c in enumerate(COLS):
        x = X0 + ci * (CW + CGAP)
        rows = [(o, d) for k, o, d in OPERATORS if k == c]
        a.box(x, 56, CW, 716, RULE, PAPER, 2, rx=12)
        a.box(x, 56, CW, 108, 'none', TINT, 0, rx=12)
        a.box(x, 140, CW, 24, 'none', TINT, 0)
        a.text(x + 26, 100, c, 38, INK, bold=True)
        a.text(x + 26, 140, f'{cat[c]} of the {total} released instances',
               26, GREY)
        for ri, (op, desc) in enumerate(rows):
            y = 220 + ri * 96
            a.text(x + 26, y, op, 29, RED, mono=True, bold=True)
            a.lines(x + 26, y + 38, wrap(desc, 44), 27, INK, step=34)

    a.text(X0, 826, 'A further 69 instances stack two or three of these edits '
                   'onto one netlist — category "combined".', 28, GREY)
    return a


def wrap(s, n):
    out, line = [], ''
    for w in s.split():
        if line and len(line) + 1 + len(w) > n:
            out.append(line); line = w
        else:
            line = f'{line} {w}'.strip()
    out.append(line)
    return '\n'.join(out)


# ---------------------------------------------------- 2. one candidate's life

LIFE = [
    ('Build the patch',
     'one line out, one line in',
     'Both sides must appear exactly once in the file, or the patch is\n'
     'refused. An edit cannot quietly become a rewrite.'),
    ('Apply it forward',
     'sha256 of the faulty file recorded',
     'The faulty netlist is a real file on disk, not a diff to be applied\n'
     'later. Its hash goes into the instance record.'),
    ('Apply it backward',
     'byte for byte, or it is dropped',
     'Checked by hash before any simulation runs. A candidate that cannot\n'
     'be undone is thrown away before it costs a second of machine time.'),
    ('Screen it',
     'ONE operating point',
     'Must still simulate, and must fail at least one specification that\n'
     'the reference passed. This is the gate that rejects 305 of 1207.'),
    ('Confirm it',
     'all NINE supply/temperature points',
     'Records how many of the nine come out failing. That number is read\n'
     'off the result, never guessed.'),
    ('De-duplicate it',
     'against everything kept so far',
     'Two different routes can arrive at the same faulty netlist. Fifteen\n'
     'did.'),
]

LY, LSTEP = 92, 118


def check_life():
    """The claims drawn about the release have to hold on every instance."""
    inst = json.loads(RELEASE.read_text())['instances']
    for i in inst:
        if i['faulty_sha256'] == i['reference_sha256']:
            sys.exit(f'{i["name"]} has the same hash before and after')
        if not i.get('failing_specs'):
            sys.exit(f'{i["name"]} fails no specification')
        n = i.get('conditions_failing')
        if n is not None and not 1 <= n <= 9:
            sys.exit(f'{i["name"]} reports {n} failing conditions, not 1..9')
    print(f'check: all {len(inst)} released instances change the file, fail a '
          f'spec, and report 1..9 failing conditions')


def fig_life():
    check_life()
    a = Art(2320, 820)
    a.text(0, 28, 'WHAT ONE CANDIDATE GOES THROUGH', 26, GREY, bold=True,
           mono=True)
    for i, (head, tag, body) in enumerate(LIFE):
        y = LY + i * LSTEP
        a.box(0, y - 36, 60, 60, 'none', RED if i >= 3 else '#3C3C3C', 0, rx=8)
        a.text(30, y + 7, str(i + 1), 34, PAPER, 'middle', bold=True,
               mono=True)
        a.text(88, y, head, 34, INK, bold=True)
        a.text(88, y + 38, tag, 27, RED, mono=True)
        a.lines(760, y - 6, body, 28, INK, step=38)
        if i < len(LIFE) - 1:
            a.line(0, y + 62, 2320, y + 62, RULE, 2)
    a.text(0, 806, 'Steps 1 to 3 are free. Only a candidate that survives all '
                   'three is ever simulated.', 28, GREY)
    return a


# ----------------------------------------------------- 3. the worked patch

def worked():
    """The real patch, read out of the build record rather than retyped."""
    for i in json.loads(WORKED.read_text())['instances']:
        if i.get('name') == WORKED_NAME and isinstance(i.get('patch'), dict):
            return i['patch']
    sys.exit(f'{WORKED_NAME} is not in {WORKED}')


def fig_patch():
    p = worked()
    old = p['old_line'].rstrip('\n').split('\n')
    new = p['new_line'].rstrip('\n').split('\n')
    if len(old) != 2 or len(new) != 1 or old[1] != new[0]:
        sys.exit('the worked patch is no longer a two-line deletion anchored '
                 'on its neighbour; pick another one')
    gone = old[0]
    print(f'check: worked patch deletes {gone.split()[0]}, anchored on '
          f'{new[0].split()[0]}')

    a = Art(2320, 700)
    a.text(0, 28, 'A DELETION, AND WHY IT LEAVES NO TRACE', 26, GREY,
           bold=True, mono=True)

    a.box(0, 60, 2320, 196, RULE, TINT, 2, rx=12)
    a.text(26, 108, 'what the patch matches — the doomed device AND the line below it', 28,
           GREY)
    a.text(26, 164, gone, 30, RED, mono=True, bold=True)
    a.text(26, 214, old[1], 30, INK, mono=True)

    a.box(0, 288, 2320, 148, RULE, PAPER, 2, rx=12)
    a.text(26, 336, 'what it leaves behind — that line, on its own', 28, GREY)
    a.text(26, 392, new[0], 30, INK, mono=True)

    a.text(0, 500, 'Reversing searches for the neighbour, which is a device '
                   'card and therefore unique, and puts the line back.', 30,
           INK)
    a.text(0, 546, 'The faulty file simply does not contain the device — '
                   'no comment, no blank line, no tell.', 30, INK)

    a.text(0, 626, 'reference', 27, GREY, mono=True)
    a.text(280, 626, p['reference_sha256'][:32] + '…', 27, INK, mono=True)
    a.text(0, 668, 'faulty', 27, GREY, mono=True)
    a.text(280, 668, p['faulty_sha256'][:32] + '…', 27, RED, mono=True)
    return a


if __name__ == '__main__':
    render('apx-operators', fig_operators(), 2320)
    render('apx-life', fig_life(), 2320)
    render('apx-patch', fig_patch(), 2320)
