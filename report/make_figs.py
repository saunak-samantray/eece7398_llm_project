#!/usr/bin/env python3
"""Every figure in the report, drawn from report/part2-rows.csv.

    python3 report/part2_results.py && python3 report/make_figs.py

Output is vector PDF in report/figures/, which is what IEEEtran wants: it scales
without blurring and the text stays selectable.

Two block diagrams describe the method; four charts describe the result. The charts
read the same per-run rows the tables are built from, so a figure cannot quietly
disagree with a table.

Colour. Conditions keep one fixed assignment everywhere:

    A  no simulator      #14477D   dark blue
    B  raw values        #00806A   teal
    C  pass/fail table   #F0A202   amber

Checked rather than eyeballed, in OKLab with the Vienot-Brettel-Mollon dichromacy
simulation: worst adjacent-pair separation is 19.1 for normal vision (floor 15) and
15.3 under the worst of protanopia, deuteranopia and tritanopia (target 8). The three
also separate in lightness -- L* 40, 54, 77, minimum gap 14 -- so the figures survive
a greyscale print, and every bar additionally carries a hatch, so identity is never
colour alone.
"""
import csv
import math
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / 'figures'
OUT.mkdir(exist_ok=True)

COND = ('A', 'B', 'C')
COLOR = {'A': '#14477D', 'B': '#00806A', 'C': '#F0A202'}
HATCH = {'A': '', 'B': '///', 'C': '...'}
LABEL = {'A': 'A  no simulator', 'B': 'B  raw values', 'C': 'C  pass/fail table'}

INK = '#1A1A1A'          # text
MUTED = '#595959'        # secondary text
GRID = '#D6D6D6'         # recessive grid
BOX = '#F2F2F2'          # block-diagram fill
EDGE = '#8C8C8C'         # block-diagram edge

plt.rcParams.update({
    'font.family': 'serif',
    'font.serif': ['Liberation Serif', 'Times New Roman', 'DejaVu Serif'],
    'pdf.fonttype': 42,
    'font.size': 8,
    'axes.labelsize': 8,
    'axes.titlesize': 8.5,
    'xtick.labelsize': 7.5,
    'ytick.labelsize': 7.5,
    'legend.fontsize': 7.5,
    'axes.edgecolor': MUTED,
    'axes.labelcolor': INK,
    'text.color': INK,
    'xtick.color': MUTED,
    'ytick.color': MUTED,
    'axes.linewidth': 0.6,
    'xtick.major.width': 0.6,
    'ytick.major.width': 0.6,
    'figure.dpi': 200,
    'savefig.bbox': 'tight',
    'savefig.pad_inches': 0.02,
})

COL = 3.45      # IEEEtran single column, inches
WIDE = 7.16     # IEEEtran across both columns


def wilson(k, n, z=1.959963985):
    if n == 0:
        return (float('nan'),) * 2
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


def rows():
    with open(HERE / 'part2-rows.csv', newline='', encoding='utf-8') as fh:
        for r in csv.DictReader(fh):
            for k in ('tokens', 'wall_s', 'turns', 'cost_usd'):
                r[k] = float(r[k]) if r[k] not in ('', 'None') else None
            for k in ('verified', 'visible', 'hidden', 'timed_out', 'n_faults',
                      'solved_of_six'):
                r[k] = int(r[k])
            yield r


def tidy(ax, grid='y'):
    """Recessive grid, no top/right spines. The data should be the loudest thing."""
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    if grid:
        ax.grid(axis=grid, color=GRID, linewidth=0.5, zorder=0)
        ax.set_axisbelow(True)


def box(ax, x, y, w, h, text, fc=BOX, ec=EDGE, fontsize=7, weight='normal', lw=0.7):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle='round,pad=0.005,rounding_size=0.02',
                                linewidth=lw, facecolor=fc, edgecolor=ec, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center',
            fontsize=fontsize, color=INK, weight=weight, zorder=3, linespacing=1.35)


def arrow(ax, x1, y1, x2, y2, style='-|>', color=MUTED, lw=0.8, ls='-'):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                                 mutation_scale=8, linewidth=lw, color=color,
                                 linestyle=ls, shrinkA=0, shrinkB=2, zorder=1))


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    return fig, ax


# ------------------------------------------------------------------ figure 1
def fig_pipeline():
    """How a fault instance is made, and what each gate throws away."""
    fig, ax = canvas(WIDE, 2.45)

    ax.text(0.012, 0.955, 'Six steps in benchmark construction',
            fontsize=8, color=INK, weight='bold')
    ax.text(0.012, 0.885,
            'A fault is kept only if the circuit it was injected into was healthy first, '
            'the fault actually breaks something, and the patch reverses exactly.',
            fontsize=6.8, color=MUTED)

    y, h, w = 0.58, 0.22, 0.138
    steps = [
        ('1. Source\ncircuit', 'LOADBench,\nAnalogGym,\nauthored'),
        ('2. Set visible\nlimits', 'metrics, stimuli\nand tolerance\nbands'),
        ('3. Nine-point\nreference run', '3 supplies\n$\\times$ 3 temperatures,\nall must pass'),
        ('4. Inject\nfaults', 'one to three\nfaults per\npatch'),
        ('5. Re-simulate\nthe faulty pair', 'must run, and\nmust break at\nleast one spec'),
        ('6. Reverse and\ncompare', 'must restore the\nreference byte\nfor byte'),
    ]
    xs = np.linspace(0.012, 0.012 + 5 * 0.1645, 6)
    for x, (title, sub) in zip(xs, steps):
        box(ax, x, y, w, h, title, fc='white', fontsize=7.4, weight='bold')
        ax.text(x + w / 2, y - 0.045, sub, ha='center', va='top',
                fontsize=6.4, color=MUTED, linespacing=1.35)
    for x1, x2 in zip(xs[:-1], xs[1:]):
        arrow(ax, x1 + w, y + h / 2, x2, y + h / 2)

    # What each of the last two gates discards. Drawn below the captions so that
    # nothing overlaps: the dashed arrows start under the caption block.
    ax.text(0.012, 0.185, 'rejected at the gate', fontsize=7, color=INK,
            weight='bold', va='center')
    red = '#B04A3A'
    # Step 5's label goes to the left of its arrow and step 6's to the right, so the
    # two cannot run into each other however long they are.
    for x, lab, side in ((xs[4] + w / 2, 'did not simulate, or still passed\n'
                                         'every visible specification', 'right'),
                         (xs[5] + w / 2, 'failed byte\ncomparison', 'left')):
        arrow(ax, x, 0.255, x, 0.145, color=red, ls=(0, (2.2, 1.8)))
        dx = -0.014 if side == 'right' else 0.014
        ax.text(x + dx, 0.195, lab, ha=side, va='center',
                fontsize=6.4, color=red, linespacing=1.35)
    fig.savefig(OUT / 'fig-pipeline.pdf')
    plt.close(fig)


# ------------------------------------------------------------------ figure 2
def fig_harness():
    """One task, start to grade, and the single thing the conditions change."""
    fig, ax = canvas(WIDE, 3.0)

    ax.text(0.015, 0.965, 'One task, from workspace to verdict',
            fontsize=8, color=INK, weight='bold')

    y, h = 0.74, 0.16
    stages = [
        (0.015, 0.15, 'Throwaway\nworkspace',
         'faulty netlist pair\n+ visible limits\n(no reference, no\npatch, no grader)'),
        (0.215, 0.145, 'Leak check',
         'asserts no protected\nfile and no pre-fault\nline is present'),
        (0.410, 0.170, 'Agent\n(fixed prompt)',
         '900 s, 30 turns,\n5 submissions,\nno shell, no web,\nno edit tool'),
        (0.635, 0.150, 'Isolated\ngrader',
         'nine-point visible\nsuite + applicable\nhidden checks'),
        (0.835, 0.150, 'Verified\nrepair?',
         'yes only if every\napplicable check\npasses'),
    ]
    for x, w, title, sub in stages:
        box(ax, x, y, w, h, title, fc='white', fontsize=7.4, weight='bold')
        ax.text(x + w / 2, y - 0.028, sub, ha='center', va='top',
                fontsize=6.4, color=MUTED, linespacing=1.35)
    for (x1, w1, *_), (x2, *_) in zip(stages[:-1], stages[1:]):
        arrow(ax, x1 + w1, y + h / 2, x2, y + h / 2)

    ax.text(0.015, 0.47, 'the only difference between conditions',
            fontsize=7, color=INK, weight='bold', va='center')

    tools = [('A', 'read_task, submit_candidate', 'no simulator at all'),
             ('B', '+ simulate',
              'returns each visible metric as a bare number'),
             ('C', '+ simulate',
              'returns each metric with its target interval, its\n'
              'deviation, and a pass or fail mark')]
    yy = 0.37
    for c, tool, desc in tools:
        ax.add_patch(FancyBboxPatch((0.015, yy - 0.018), 0.026, 0.055,
                                    boxstyle='round,pad=0.004,rounding_size=0.01',
                                    facecolor=COLOR[c], edgecolor='none', zorder=2))
        ax.text(0.028, yy + 0.009, c, ha='center', va='center', fontsize=7.5,
                color='white' if c != 'C' else INK, weight='bold', zorder=3)
        ax.text(0.052, yy + 0.028, tool, fontsize=7, color=INK, va='center')
        ax.text(0.052, yy - 0.002, desc, fontsize=6.5, color=MUTED, va='top',
                linespacing=1.35)
        yy -= 0.125

    ax.text(0.555, 0.40,
            'B and C run the identical measurement at the identical single\n'
            'operating point -- nominal supply, 27 \u00b0C. They differ only in\n'
            'how the result is written out. Neither names a faulty component,\n'
            'and neither reveals a hidden check.\n\n'
            'The eight non-nominal grid points the grader uses are simulated\n'
            'by no condition, so no condition can see the test it is scored on.',
            fontsize=6.8, color=MUTED, va='top', linespacing=1.5)
    fig.savefig(OUT / 'fig-harness.pdf')
    plt.close(fig)


# ------------------------------------------------------------------ figure 3
def fig_rates(data):
    """Repair rate per condition, both passes side by side, with Wilson intervals."""
    fig, ax = plt.subplots(figsize=(COL, 2.25))
    tidy(ax)

    width = 0.36
    for i, c in enumerate(COND):
        for j, p in enumerate(('1', '2')):
            sel = [r for r in data if r['condition'] == c and r['pass'] == p]
            k, n = sum(r['verified'] for r in sel), len(sel)
            lo, hi = wilson(k, n)
            x = i + (j - 0.5) * width
            ax.bar(x, 100 * k / n, width * 0.92, color=COLOR[c],
                   alpha=1.0 if j == 0 else 0.55, hatch=HATCH[c],
                   edgecolor='white', linewidth=0.6, zorder=3)
            ax.errorbar(x, 100 * k / n, yerr=[[100 * k / n - 100 * lo],
                                              [100 * hi - 100 * k / n]],
                        fmt='none', ecolor=INK, elinewidth=0.7, capsize=2,
                        capthick=0.7, zorder=4)
            # above the interval, not on top of its cap
            ax.text(x, 100 * hi + 1.8, f'{100*k/n:.1f}', ha='center', va='bottom',
                    fontsize=6.6, color=INK, zorder=5)
            ax.text(x, 3, f'run {p}', ha='center', va='bottom', fontsize=6.2,
                    color=INK, rotation=90, zorder=5,
                    bbox=dict(facecolor='white', edgecolor='none', pad=1.0))

    ax.set_xticks(range(3))
    ax.set_xticklabels([LABEL[c].replace('  ', '\n') for c in COND], fontsize=7)
    ax.set_ylabel('verified repair rate (%)')
    ax.set_ylim(0, 100)
    ax.set_yticks(range(0, 101, 20))
    fig.savefig(OUT / 'fig-rates.pdf')
    plt.close(fig)


# ------------------------------------------------------------------ figure 4
def fig_interaction(data):
    """The whole result in one picture: the gap lives on the quiet faults."""
    fig, ax = plt.subplots(figsize=(COL, 2.45))
    tidy(ax)

    groups = ['blatant', 'subtle']
    width = 0.26
    ticks = []
    for gi, g in enumerate(groups):
        for ci, c in enumerate(COND):
            sel = [r for r in data if r['subtlety'] == g and r['condition'] == c]
            k, n = sum(r['verified'] for r in sel), len(sel)
            x = gi + (ci - 1) * width
            ticks.append(x)
            ax.bar(x, 100 * k / n, width * 0.9, color=COLOR[c], hatch=HATCH[c],
                   edgecolor='white', linewidth=0.6, zorder=3)
            ax.text(x, 100 * k / n + 1.6, f'{100*k/n:.0f}', ha='center',
                    va='bottom', fontsize=6.6, color=INK, zorder=4)

    # Bars are named directly rather than through a legend: identity is then never
    # colour alone, and nothing floats over the data.
    ntask = {g: len({(r['circuit'], r['instance']) for r in data
                     if r['subtlety'] == g}) for g in groups}
    ax.set_xticks(ticks)
    ax.set_xticklabels(list(COND) * len(groups), fontsize=7.5)
    for gi, g in enumerate(groups):
        ax.annotate(f'{g}\n({ntask[g]} tasks)', xy=(gi, 0), xycoords=('data', 'axes fraction'),
                    xytext=(0, -20), textcoords='offset points',
                    ha='center', va='top', fontsize=7.2, color=INK)
    ax.set_ylabel('verified repair rate (%)')
    ax.set_ylim(0, 106)
    ax.set_yticks(range(0, 101, 20))
    ax.annotate('A no simulator     B raw values     C pass/fail table',
                xy=(0.5, 0), xycoords='axes fraction', xytext=(0, -48),
                textcoords='offset points', ha='center', va='top',
                fontsize=6.6, color=MUTED)

    # The A-to-C gap, as a bracket over each group. A bracket cannot cross a bar,
    # which an arrow between bar tops does.
    for gi, g in enumerate(groups):
        pcts = []
        for c in COND:
            sel = [r for r in data if r['subtlety'] == g and r['condition'] == c]
            pcts.append(100 * sum(r['verified'] for r in sel) / len(sel))
        ybr = max(pcts) + 11
        xa, xc = gi - width, gi + width
        ax.plot([xa, xa, xc, xc], [ybr - 2.5, ybr, ybr, ybr - 2.5],
                color=MUTED, linewidth=0.7, zorder=4, clip_on=False)
        ax.text(gi, ybr + 1.1, f'A to C  {pcts[2] - pcts[0]:+.1f} pp',
                ha='center', va='bottom', fontsize=6.8,
                color=INK if gi else MUTED,
                weight='bold' if gi else 'normal', zorder=5,
                bbox=dict(facecolor='white', edgecolor='none', pad=0.6))
    fig.savefig(OUT / 'fig-interaction.pdf')
    plt.close(fig)


# ------------------------------------------------------------------ figure 5
def fig_wall(data):
    """The 900 s wall is not a neutral budget, and hitting it is near-fatal."""
    fig, axes = plt.subplots(1, 2, figsize=(WIDE * 0.72, 2.2))

    ax = axes[0]
    tidy(ax)
    for i, c in enumerate(COND):
        sel = [r for r in data if r['condition'] == c]
        pct = 100 * sum(r['timed_out'] for r in sel) / len(sel)
        ax.bar(i, pct, 0.56, color=COLOR[c], hatch=HATCH[c], edgecolor='white',
               linewidth=0.6, zorder=3)
        ax.text(i, pct + 0.5, f'{pct:.1f}%', ha='center', va='bottom',
                fontsize=7, color=INK)
    ax.set_xticks(range(3))
    ax.set_xticklabels(COND)
    ax.set_ylabel('runs cut off at the 900 s wall (%)')
    ax.set_ylim(0, 22)
    ax.set_title('Timeout rate', fontsize=8, color=INK, pad=4)

    ax = axes[1]
    tidy(ax)
    width = 0.34
    for i, c in enumerate(COND):
        sel = [r for r in data if r['condition'] == c]
        done = [r for r in sel if not r['timed_out']]
        cut = [r for r in sel if r['timed_out']]
        for j, grp in enumerate((done, cut)):
            pct = 100 * sum(r['verified'] for r in grp) / len(grp) if grp else 0
            x = i + (j - 0.5) * width
            ax.bar(x, pct, width * 0.9, color=COLOR[c], hatch=HATCH[c],
                   alpha=1.0 if j == 0 else 0.4, edgecolor='white',
                   linewidth=0.6, zorder=3)
            ax.text(x, pct + 1.4, f'{pct:.0f}', ha='center', va='bottom',
                    fontsize=6.6, color=INK)
    ax.set_xticks(range(3))
    ax.set_xticklabels(COND)
    ax.set_ylabel('verified repair rate (%)')
    ax.set_ylim(0, 108)
    ax.set_title('No timeout vs timeout (pale)', fontsize=8, color=INK, pad=4)
    fig.subplots_adjust(wspace=0.45)
    fig.savefig(OUT / 'fig-wall.pdf')
    plt.close(fig)


# ------------------------------------------------------------------ figure 6
def fig_effort(data):
    """Effort tracks difficulty, not success: the expensive runs are the lost ones."""
    fig, axes = plt.subplots(1, 2, figsize=(WIDE * 0.72, 2.2))

    # left: median tokens against how many of the six cells solved the task
    ax = axes[0]
    tidy(ax)
    per = defaultdict(list)
    for r in data:
        if r['tokens'] is not None:
            per[(r['circuit'], r['instance'])].append(r)
    xs, ys = [], []
    for k, rs in per.items():
        xs.append(rs[0]['solved_of_six'])
        ys.append(np.median([r['tokens'] for r in rs]) / 1000)
    ax.scatter(np.array(xs) + np.random.default_rng(7).normal(0, 0.07, len(xs)), ys,
               s=11, facecolor='none', edgecolor=COLOR['A'], linewidth=0.7, zorder=3)
    med = [np.median([y for x, y in zip(xs, ys) if x == v]) if v in xs else np.nan
           for v in range(7)]
    ax.plot(range(7), med, color=INK, linewidth=1.1, marker='o', markersize=3,
            zorder=4, label='median')
    ax.set_xlabel('cells (of 6) that repaired the task')
    ax.set_ylabel('median tokens per run (thousands)')
    ax.set_xticks(range(7))
    ax.legend(frameon=False, fontsize=6.6, loc='upper right', handlelength=1.3)
    # Deliberately not 'harder costs more': the curve turns over. Tasks nothing
    # solved are cheaper than tasks that were hard but winnable.
    ax.set_title('Median effort by task', fontsize=8,
                 color=INK, pad=4)

    # right: the same effort, split by what the run achieved
    ax = axes[1]
    tidy(ax, grid='x')
    parts = []
    for c in COND:
        for ok in (1, 0):
            v = [r['tokens'] / 1000 for r in data
                 if r['condition'] == c and r['verified'] == ok and r['tokens']]
            parts.append((c, ok, v))
    pos = []
    for i, (c, ok, v) in enumerate(parts):
        p = (i // 2) + (0.19 if ok == 0 else -0.19)
        pos.append(p)
        bp = ax.boxplot([v], positions=[p], widths=0.3,
                        **({'orientation': 'horizontal'} if matplotlib.__version_info__ >= (3, 10)
                           else {'vert': False}),
                        patch_artist=True, showfliers=False,
                        medianprops=dict(color=INK, linewidth=1.0),
                        whiskerprops=dict(color=MUTED, linewidth=0.6),
                        capprops=dict(color=MUTED, linewidth=0.6),
                        boxprops=dict(linewidth=0.6, edgecolor='white'))
        bp['boxes'][0].set_facecolor(COLOR[c])
        bp['boxes'][0].set_alpha(1.0 if ok else 0.4)
        bp['boxes'][0].set_hatch(HATCH[c])
    ax.set_yticks(range(3))
    ax.set_yticklabels(COND)
    ax.set_xlabel('tokens per run (thousands)')
    ax.set_title('Repaired vs failed (pale)', fontsize=8,
                 color=INK, pad=4)
    ax.invert_yaxis()
    fig.subplots_adjust(wspace=0.33)
    fig.savefig(OUT / 'fig-effort.pdf')
    plt.close(fig)


def main():
    data = list(rows())
    fig_pipeline()
    fig_harness()
    fig_rates(data)
    fig_interaction(data)
    fig_wall(data)
    fig_effort(data)
    made = sorted(p.name for p in OUT.glob('*.pdf'))
    print(f'{len(data)} rows -> {len(made)} figures in {OUT}')
    for n in made:
        print('   ', n)


if __name__ == '__main__':
    main()
