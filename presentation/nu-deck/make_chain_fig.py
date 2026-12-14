#!/usr/bin/env python3
"""The chain search, as one figure: the only real search algorithm in the build.

Left: a worked chain out of the build, with the measured margin before and
after. Right: the five rules of the search, which is what turns a
combinatorial sweep into about one simulation per part.

Nothing is typed in by hand. `worked()` reads the instance record and the
reference margins straight out of
dataset-build/stage4-faults/instances/*/subtle-instances.json, and `cost()`
sums the simulation counts those same files recorded. The script exits rather
than draw a figure that disagrees with them.

    python3 make_chain_fig.py
"""

from __future__ import annotations
import json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from make_pipeline_fig import (Art, render, INK, GREY, FAINT, RED, PAPER,
                               RULE, TINT)                        # noqa: E402

ROOT = HERE.parents[1]
SUBTLE = ROOT / 'dataset-build' / 'stage4-faults' / 'instances'
CIRCUIT = 'lb_opamp_47_9'          # the clearest three-part chain in the set

STEPS = [
    ('Screen every part on its own',
     'keep only the ones that simulate and break nothing'),
    ('Pick one requirement',
     'the one with least margin first'),
    ('Rank the parts by that requirement',
     'how much margin does each one take off THIS number'),
    ('Add them in that order',
     'a part that does not move the number is DROPPED, not spent'),
    ('Stop when the requirement fails',
     'the chain is as short as it can be'),
]


def worked():
    """The three-part chain, its parts, and the margin before and after."""
    f = SUBTLE / CIRCUIT / 'subtle-instances.json'
    d = json.loads(f.read_text())
    ref = d['reference_margins']
    for i in d['instances']:
        if (i.get('generation_method') == 'subtle_chain'
                and i.get('n_faults') == 3):
            spec = i['targeted_spec']
            if any(p['fails_alone'] for p in i['parts']):
                sys.exit(f'{i["name"]}: a part fails alone, so it is not a '
                         f'chain of harmless parts')
            if ref[spec] <= 0:
                sys.exit(f'{CIRCUIT}: the reference already fails {spec}')
            if i['margins_nominal'][spec] >= 0:
                sys.exit(f'{i["name"]}: {spec} does not end up failing')
            return i, spec, ref[spec], i['margins_nominal'][spec]
    sys.exit(f'no three-part chain in {f}')


def cost():
    """Simulations spent and faults kept, across every circuit the pass ran on."""
    sims = kept = chains = 0
    for f in sorted(SUBTLE.glob('*/subtle-instances.json')):
        d = json.loads(f.read_text())
        sims += d['simulations']
        kept += sum(1 for i in d['instances']
                    if i.get('status') in ('retained', 'kept'))
        chains += sum(1 for i in d['instances']
                      if i.get('generation_method') == 'subtle_chain')
    return sims, kept, chains


def short(target):
    """'param_wNormalTransistorPmos16 x0.666…' -> 'wNormalTransistorPmos16 x0.67'."""
    name, _, fac = target.rpartition(' x')
    name = name.replace('param_', '')
    try:
        fac = f'{float(fac):.2f}'.rstrip('0').rstrip('.')
    except ValueError:
        pass
    return name, fac


W, H = 2320, 880
LW = 1270              # left panel width


def build():
    inst, spec, before, after = worked()
    sims, kept, chains = cost()
    a = Art(W, H)

    # ---- left: the worked chain -----------------------------------------
    a.text(0, 30, 'ONE CHAIN, OUT OF THE BUILD', 28, GREY, bold=True,
           mono=True)
    a.box(0, 56, LW, 700, RULE, PAPER, 2, rx=14)
    a.text(30, 112, CIRCUIT, 36, INK, bold=True, mono=True)
    a.text(30, 156, f'target: {spec}', 30, GREY, mono=True)

    # the margin bar: full margin at the reference, nothing left at the end
    BX, BW, BH = 30, LW - 60, 54
    scale = BW / (before - after)
    zero = BX + before * scale                   # where the margin runs out
    a.text(BX, 232, 'margin on that one requirement', 28, GREY)
    a.box(BX, 252, BW, BH, 'none', TINT, 0, rx=8)
    a.box(BX, 252, zero - BX, BH, 'none', '#3C3C3C', 0, rx=8)
    a.box(zero, 252, BX + BW - zero, BH, 'none', RED, 0, rx=8)
    a.line(zero, 244, zero, 252 + BH + 8, INK, 3)
    a.text(BX, 342, f'+{before:.3f} at the reference', 28, INK, mono=True)
    a.text(BX + BW, 342, f'{after:.3f} with all three', 28, RED, 'end',
           mono=True)
    a.text(zero, 384, 'fails here', 26, GREY, 'middle')

    a.text(30, 448, 'the three parts, each measured on its own', 28, GREY)
    for i, p in enumerate(inst['parts']):
        y = 500 + i * 76
        name, fac = short(p['target'])
        a.box(30, y - 36, 46, 46, 'none', '#3C3C3C', 0, rx=8)
        a.text(53, y - 4, str(i + 1), 28, PAPER, 'middle', bold=True,
               mono=True)
        a.text(96, y, f'{name} ×{fac}', 28, INK, mono=True)
        a.text(LW - 30, y, 'passes everything', 26, FAINT, 'end')
    a.text(30, 726, 'Together they fail. Separately, nothing is wrong.', 30,
           RED, bold=True)

    # ---- right: the search ----------------------------------------------
    RX = LW + 70
    a.text(RX, 30, 'HOW THE SEARCH FINDS THEM', 28, GREY, bold=True,
           mono=True)
    for i, (head, body) in enumerate(STEPS):
        y = 112 + i * 128
        a.box(RX, y - 38, 52, 52, 'none', RED, 0, rx=10)
        a.text(RX + 26, y - 2, str(i + 1), 30, PAPER, 'middle', bold=True,
               mono=True)
        a.text(RX + 76, y, head, 34, INK, bold=True)
        a.text(RX + 76, y + 40, body, 27, GREY)
        if i < len(STEPS) - 1:
            a.line(RX, y + 70, W, y + 70, RULE, 2)

    a.box(RX, 756, W - RX, 96, 'none', TINT, 0, rx=12)
    a.text(RX + 28, 796, 'A blind sweep over subsets would simulate most of '
                         'them for nothing:', 28, INK)
    a.text(RX + 28, 832, f'this found {chains} chains, and the whole pass '
                         f'cost {sims} simulations.', 28, RED, bold=True)
    print(f'check: {CIRCUIT} margin {before:+.3f} -> {after:+.3f} on {spec}; '
          f'{chains} chains, {kept} kept, {sims} simulations')
    return a


if __name__ == '__main__':
    render('apx-chain', build(), 2320)
