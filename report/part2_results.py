#!/usr/bin/env python3
"""Generate Part 2 statistics, LaTeX tables and the per-run figure data.

    python3 report/part2_results.py

Reads the two completed 228-run passes over the pre-registered 76-task sample and
writes three files next to this script:

    part2-macros.tex   numerical macros for the report
    part2-tables.tex   the result tables, generated from the same rows
    part2-rows.csv     per-run observations used for plotting

Vocabulary, fixed here and used throughout the report. The repository's own file names
grew in a different order and are NOT a reliable guide, so the mapping is spelled out:

    pilot   trial1-complete-2026-12-01.json      156 runs, 52 tasks across all tiers
    run 1   trial2-complete-228-balanced.json    228 runs, the 76 hard pre-registered tasks
    run 2   trial2-rep-final2.json               228 runs, the same 76 tasks, repeated

"Run 1" and "run 2" are two passes of ONE pre-registered experiment under identical
settings, not two different experiments. They are paired within task and condition.

The statistical helpers below follow
dataset-build/stage5-eval/full_analysis.py for the paired comparisons. The power
scenario here uses task-level wins over both passes.
"""
import json, math, sys, collections
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
S5 = HERE.parent / 'dataset-build' / 'stage5-eval'

RUN1 = S5 / 'trial2-complete-228-balanced.json'
RUN2 = S5 / 'trial2-rep-final2.json'

COND = ('A', 'B', 'C')
CONDNAME = {'A': 'no simulator', 'B': 'raw values', 'C': 'pass/fail table'}
RNG = np.random.default_rng(20261213)


# ------------------------------------------------------------------ helpers
# Copied from full_analysis.py. See the module docstring.

def wilson(k, n, z=1.959963985):
    """Wilson score interval; better than normal at the ends, which is where we are."""
    if n == 0:
        return (float('nan'), float('nan'))
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


def mcnemar_exact(b, c):
    """Exact McNemar: of the discordant pairs, is the split 50/50? Returns (p, b, c)."""
    n = b + c
    if n == 0:
        return 1.0, b, c
    return float(stats.binomtest(b, n, 0.5).pvalue), b, c


def cochran_q(mat):
    """Cochran's Q for k paired binary conditions. mat: rows=tasks, cols=conditions."""
    mat = np.asarray(mat, dtype=float)
    n, k = mat.shape
    rs, cs = mat.sum(1), mat.sum(0)
    N = mat.sum()
    denom = (k * N - (rs ** 2).sum())
    if denom == 0:
        return float('nan'), float('nan'), 1.0
    Q = (k - 1) * (k * (cs ** 2).sum() - N ** 2) / denom
    return Q, k - 1, float(stats.chi2.sf(Q, k - 1))


def kappa(x, y):
    """Cohen's kappa for two binary raters (here: the same cell measured twice)."""
    x, y = np.asarray(x, int), np.asarray(y, int)
    n = len(x)
    po = (x == y).mean()
    pe = (x.mean() * y.mean()) + ((1 - x.mean()) * (1 - y.mean()))
    if pe == 1:
        return float('nan'), (float('nan'), float('nan'))
    k = (po - pe) / (1 - pe)
    se = math.sqrt(po * (1 - po) / (n * (1 - pe) ** 2))
    return k, (k - 1.96 * se, k + 1.96 * se)


def holm(pairs):
    """Holm-Bonferroni. pairs: [(label, p)]. Returns [(label, p, p_adj)] in input order."""
    order = sorted(range(len(pairs)), key=lambda i: pairs[i][1])
    m, adj, run = len(pairs), [None] * len(pairs), 0.0
    for rank, i in enumerate(order):
        v = (m - rank) * pairs[i][1]
        run = max(run, v)
        adj[i] = min(1.0, run)
    return [(pairs[i][0], pairs[i][1], adj[i]) for i in range(m)]


def boot_paired_diff(x, y, reps=20000):
    """Bootstrap CI for the paired mean difference x-y, resampling TASKS."""
    d = np.asarray(x, float) - np.asarray(y, float)
    n = len(d)
    if n == 0:
        return (float('nan'), float('nan'))
    idx = RNG.integers(0, n, size=(reps, n))
    means = d[idx].mean(1)
    return tuple(np.percentile(means, [2.5, 97.5]))


def power_mcnemar(pb, pc, n, alpha=0.05, reps=4000):
    """Simulated power of the exact McNemar at n pairs with discordance rates pb, pc."""
    hits = 0
    for _ in range(reps):
        draw = RNG.choice([1, 2, 0], size=n, p=[pb, pc, 1 - pb - pc])
        b, c = int((draw == 1).sum()), int((draw == 2).sum())
        if mcnemar_exact(b, c)[0] < alpha:
            hits += 1
    return hits / reps


# ------------------------------------------------------------------ load

def load(path):
    d = json.loads(Path(path).read_text())
    rows = {(r['circuit'], r['instance'], r['condition']): r for r in d['rows']}
    if len(rows) != len(d['rows']):
        raise ValueError(f'duplicate task and condition in {path}')
    return rows


def num(v):
    """A real number or None. Guards against None reaching scipy, which compares True."""
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


# ------------------------------------------------------------------ LaTeX

def tex(s):
    """Escape the characters IEEEtran will otherwise eat. Applied to data, not to prose."""
    for a, b in (('\\', r'\textbackslash{}'), ('_', r'\_'), ('&', r'\&'), ('%', r'\%'),
                 ('#', r'\#'), ('$', r'\$')):
        s = s.replace(a, b)
    return s


def pval(p, digits=4):
    """A p-value as LaTeX. Very small ones go to scientific notation, not 0.0000."""
    if p >= 10 ** -digits:
        return f'{p:.{digits}f}'
    mant, exp = f'{p:.1e}'.split('e')
    return f'{mant}\\times 10^{{{int(exp)}}}'


def thousands(n):
    """12345 -> 12{,}345, which is how IEEEtran wants a thousands separator in math."""
    return '{,}'.join(f'{int(round(n)):,}'.split(','))


class Macros:
    """Collects \\newcommand definitions and refuses to define one twice."""

    def __init__(self):
        self.out = []
        self.seen = set()

    def __call__(self, name, value):
        if name in self.seen:
            raise SystemExit(f'macro defined twice: {name}')
        self.seen.add(name)
        self.out.append(f'\\newcommand{{\\{name}}}{{{value}}}')

    def blank(self, comment=''):
        self.out.append('')
        if comment:
            self.out.append('% ' + comment)

    def text(self):
        return '\n'.join(self.out) + '\n'


def main():
    for p in (RUN1, RUN2):
        if not p.exists():
            raise SystemExit(f'missing input: {p}')

    r1, r2 = load(RUN1), load(RUN2)
    sample = json.loads((S5 / 'trial2-hard-sample.json').read_text())['sample']
    tasks = sorted((c, i) for c, names in sample.items() for i in names)
    expected = {(c, i, arm) for c, i in tasks for arm in COND}
    if set(r1) != expected or set(r2) != expected:
        raise ValueError('result rows do not match the frozen sample')

    def got(run, t, c, field='verified_repair'):
        r = run.get((t[0], t[1], c))
        return None if r is None else r.get(field)

    def meta(run, t, c, k):
        r = run.get((t[0], t[1], c))
        return None if r is None else num((r.get('agent_meta') or {}).get(k))

    # Tasks graded in all three conditions in BOTH passes. Everything paired uses these.
    full = [t for t in tasks
            if all(type(got(run, t, c)) is bool for run in (r1, r2) for c in COND)]

    if full != tasks:
        raise ValueError('incomplete grades in the frozen sample')
    m = Macros()
    m.out.append('% GENERATED by report/part2_results.py -- do not edit.')
    m.out.append(f'% Sources: {RUN1.name} (run 1) and {RUN2.name} (run 2).')
    m.out.append('% Results macros for the paired evaluation.')
    m.out.append('% Regenerate after any change to either file or its diagnosis records.')
    m.blank()

    m('ptTasks', len(tasks))
    m('ptTasksFull', len(full))
    m('ptRunsPerPass', 3 * len(tasks))
    m('ptRunsTotal', 2 * 3 * len(tasks))
    m('ptPassesCount', 'two')

    # ---------------------------------------------------------- headline rates
    m.blank('Verified-repair rate, per pass and pooled over both passes.')
    rate = {}
    for tag, run in (('One', r1), ('Two', r2)):
        for c in COND:
            k = sum(1 for t in tasks if got(run, t, c) is True)
            n = sum(1 for t in tasks if type(got(run, t, c)) is bool)
            rate[(tag, c)] = (k, n)
            m(f'ptRun{tag}{c}', f'{k}/{n}')
            m(f'ptRun{tag}Pct{c}', f'{100 * k / n:.1f}')

    pooled = {}
    for c in COND:
        k = sum(rate[(tag, c)][0] for tag in ('One', 'Two'))
        n = sum(rate[(tag, c)][1] for tag in ('One', 'Two'))
        lo, hi = wilson(k, n)
        pooled[c] = (k, n)
        m(f'ptPool{c}', f'{k}/{n}')
        m(f'ptPoolPct{c}', f'{100 * k / n:.1f}')
        m(f'ptPoolLo{c}', f'{100 * lo:.1f}')
        m(f'ptPoolHi{c}', f'{100 * hi:.1f}')

    m('ptGapAC', f'{100 * (pooled["C"][0] / pooled["C"][1] - pooled["A"][0] / pooled["A"][1]):.1f}')
    m('ptGapAB', f'{100 * (pooled["B"][0] / pooled["B"][1] - pooled["A"][0] / pooled["A"][1]):.1f}')
    m('ptGapBC', f'{100 * (pooled["C"][0] / pooled["C"][1] - pooled["B"][0] / pooled["B"][1]):.1f}')

    # ---------------------------------------------------------- paired tests
    m.blank('Paired comparisons. Within a pass: exact McNemar on the 76 tasks. Across the')
    m.out.append('% two passes: each task is scored 0, 1 or 2 by how many of its two passes a')
    m.out.append('% condition solved, and the two score vectors are compared by sign test and')
    m.out.append('% Wilcoxon signed-rank over 76 tasks. Treating the two passes as 152')
    m.out.append('% independent McNemar pairs would count every task twice and overstate')
    m.out.append('% significance; that is not done anywhere in this report.')

    score = {c: np.array([sum(1 for run in (r1, r2) if got(run, t, c) is True)
                          for t in full]) for c in COND}

    def discord_run(run, x, y):
        """b = y wins, c = x wins, over the tasks where both are graded in this pass."""
        b = c = 0
        for t in full:
            a_, b_ = got(run, t, x), got(run, t, y)
            if type(a_) is bool and type(b_) is bool:
                if b_ and not a_:
                    b += 1
                elif a_ and not b_:
                    c += 1
        return b, c

    def wilcox(y_scores, x_scores):
        nz = (y_scores - x_scores)
        nz = nz[nz != 0]
        if not len(nz):
            return None
        kw = dict(zero_method='wilcox', alternative='two-sided')
        # The score vectors contain zeros and ties. Explicitly request the
        # normal approximation used in the archived SciPy analysis.
        return stats.wilcoxon(y_scores, x_scores, method='approx', **kw)

    pairs = (('A', 'B'), ('A', 'C'), ('B', 'C'))
    # Use the same draw order as full_analysis.py (A2 followed by A3).
    for tag, run in (('One', r1), ('Two', r2)):
        for x, y in pairs:
            lo, hi = boot_paired_diff([got(run, t, y) for t in full],
                                      [got(run, t, x) for t in full])
            m(f'ptGap{tag}{x}{y}', f'{100*(rate[tag,y][0]-rate[tag,x][0])/len(full):.2f}')
            m(f'ptLo{tag}{x}{y}', f'{100*lo:+.1f}')
            m(f'ptHi{tag}{x}{y}', f'{100*hi:+.1f}')
        # At 561399e1 power followed three bootstrap batches. Preserve that
        # random stream independently of the extra interval estimates.
        if tag == 'One':
            power_state = RNG.bit_generator.state
    intervals = {}
    pooled_p = []
    for x, y in pairs:
        for tag, run in (('One', r1), ('Two', r2)):
            b, c = discord_run(run, x, y)
            p, _, _ = mcnemar_exact(b, c)
            m(f'ptMc{tag}{x}{y}', f'{p:.4f}')
            m(f'ptDis{tag}{x}{y}', f'{b}:{c}')
        d = score[y] - score[x]
        nb, nc = int((d > 0).sum()), int((d < 0).sum())
        psign, _, _ = mcnemar_exact(nb, nc)
        w = wilcox(score[y], score[x])
        lo, hi = boot_paired_diff(score[y] / 2, score[x] / 2)
        intervals[x, y] = lo, hi
        m(f'ptSign{x}{y}', f'{psign:.4f}')
        m(f'ptWilcox{x}{y}', f'{w.pvalue:.4f}' if w is not None else 'n/a')
        m(f'ptBetter{x}{y}', f'{nb}:{nc}')
        m(f'ptTied{x}{y}', int(len(d) - nb - nc))
        m(f'ptDiff{x}{y}', f'{100 * (score[y].mean() - score[x].mean()) / 2:+.2f}')
        m(f'ptDiffLo{x}{y}', f'{100 * lo:+.1f}')
        m(f'ptDiffHi{x}{y}', f'{100 * hi:+.1f}')
        pooled_p.append((f'{x}{y}', psign))

    holm_adj = {}
    for label, p, adj in holm(pooled_p):
        m(f'ptHolm{label}', f'{adj:.4f}')
        holm_adj[label] = adj

    # Three-way, within each pass (Cochran's Q) and across both (Friedman on scores).
    for tag, run in (('One', r1), ('Two', r2)):
        Q, df, qp = cochran_q([[1 if got(run, t, c) is True else 0 for c in COND]
                               for t in full])
        m(f'ptCochranQ{tag}', f'{Q:.3f}')
        m(f'ptCochranP{tag}', f'{qp:.4f}')
    m('ptCochranDf', 2)
    fr = stats.friedmanchisquare(*[score[c] for c in COND])
    m('ptFriedmanChi', f'{fr.statistic:.3f}')
    m('ptFriedmanP', f'{fr.pvalue:.4f}')

    # ---------------------------------------------------------- the two arms
    m.blank('Interrupted runs. Primary arm keeps a recovered run; the sensitivity arm')
    m.out.append('% drops every run the account\'s usage limit cut short, which shrinks that')
    m.out.append('% condition\'s denominator instead of counting the run as a failure.')
    for tag, run in (('One', r1), ('Two', r2)):
        for c in COND:
            cut = [t for t in tasks if (run.get((t[0], t[1], c)) or {}).get('usage_limited')]
            kept = [t for t in tasks if type(got(run, t, c)) is bool and t not in cut]
            k = sum(1 for t in kept if got(run, t, c) is True)
            m(f'ptCut{tag}{c}', len(cut))
            m(f'ptDrop{tag}{c}', f'{k}/{len(kept)}')
            m(f'ptDropPct{tag}{c}', f'{100 * k / len(kept):.1f}' if kept else '--')

    # ---------------------------------------------------------- test-retest
    m.blank('Test-retest agreement between the two passes, per condition.')
    for c in COND:
        xs = [1 if got(r1, t, c) is True else 0 for t in full]
        ys = [1 if got(r2, t, c) is True else 0 for t in full]
        kv, (klo, khi) = kappa(xs, ys)
        flips = sum(1 for a_, b_ in zip(xs, ys) if a_ != b_)
        m(f'ptKappa{c}', f'{kv:.3f}')
        m(f'ptKappaLo{c}', f'{klo:.3f}')
        m(f'ptKappaHi{c}', f'{khi:.3f}')
        m(f'ptFlips{c}', flips)
        m(f'ptAgree{c}', f'{100 * (1 - flips / len(full)):.1f}')
        # Did the condition drift between passes? Exact McNemar on the same cell twice.
        b = sum(1 for a_, b_ in zip(xs, ys) if b_ and not a_)
        cc = sum(1 for a_, b_ in zip(xs, ys) if a_ and not b_)
        m(f'ptDrift{c}', f'{mcnemar_exact(b, cc)[0]:.4f}')

    # ---------------------------------------------------------- subtlety
    m.blank('The interaction: whether the injected edit is legible in the netlist.')
    subt = {}
    for t in full:
        r = r1.get((t[0], t[1], 'A'))
        subt[t] = (r or {}).get('subtlety') or 'unknown'
    groups = sorted({v for v in subt.values()})
    for g in groups:
        gt = [t for t in full if subt[t] == g]
        m(f'ptSub{g.capitalize()}Tasks', len(gt))
        for c in COND:
            k = sum(1 for run in (r1, r2) for t in gt if got(run, t, c) is True)
            n = sum(1 for run in (r1, r2) for t in gt if type(got(run, t, c)) is bool)
            m(f'ptSub{g.capitalize()}{c}', f'{k}/{n}')
            m(f'ptSub{g.capitalize()}Pct{c}', f'{100 * k / n:.1f}' if n else '--')
        # Tested at task level, like every other comparison here: a task scores 0-2 per
        # condition and the sign test asks how many tasks moved which way.
        idx = [full.index(t) for t in gt]
        d = score['C'][idx] - score['A'][idx]
        gb, gc = int((d > 0).sum()), int((d < 0).sum())
        m(f'ptSub{g.capitalize()}McAC', f'{mcnemar_exact(gb, gc)[0]:.4f}')
        m(f'ptSub{g.capitalize()}DisAC', f'{gb}:{gc}')
        m(f'ptSub{g.capitalize()}GapAC',
          f'{100 * (score["C"][idx].mean() - score["A"][idx].mean()) / 2:+.1f}')

    # Interaction: is the A-vs-C advantage itself different between the two groups?
    # Fisher on the 2x2 of (tasks C won, tasks A won) by group, at task level.
    if len(groups) == 2:
        g0, g1 = groups
        dis = {}
        for g in (g0, g1):
            idx = [full.index(t) for t in full if subt[t] == g]
            d = score['C'][idx] - score['A'][idx]
            dis[g] = (int((d > 0).sum()), int((d < 0).sum()))
        _, fp = stats.fisher_exact([list(dis[g0]), list(dis[g1])])
        m('ptInteractP', f'{fp:.4f}')
        m('ptInteractGroupOne', tex(g0))
        m('ptInteractGroupTwo', tex(g1))

    # ---------------------------------------------------------- informativeness
    m.blank('How many tasks can separate the conditions at all.')
    always = never = 0
    for t in full:
        got_all = [got(run, t, c) for run in (r1, r2) for c in COND]
        if all(v is True for v in got_all):
            always += 1
        elif all(v is False for v in got_all):
            never += 1
    m('ptAlways', always)
    m('ptNever', never)
    m('ptInformative', len(full) - always - never)
    m('ptAlwaysPct', f'{100 * always / len(full):.0f}')

    # Power: at the A-vs-C discordance we actually observed, how often would a sample
    # this size detect it? Rates are taken from the pooled task-level sign test.
    d = score['C'] - score['A']
    nb, nc = int((d > 0).sum()), int((d < 0).sum())
    RNG.bit_generator.state = power_state
    pb, pc = nb / len(full), nc / len(full)
    m('ptPowerNow', f'{power_mcnemar(pb, pc, len(full)):.2f}')
    need = len(full)
    while need < 1000 and power_mcnemar(pb, pc, need) < 0.80:
        need += 10
    m('ptPowerNeed', need)

    # ---------------------------------------------------------- overfitting
    m.blank('Repairs that satisfy every visible specification and still fail a hidden test.')
    for c in COND:
        vp = hf = 0
        for run in (r1, r2):
            for t in full:
                r = run.get((t[0], t[1], c))
                if r and r.get('visible_pass') is True:
                    vp += 1
                    if r.get('hidden_pass') is False:
                        hf += 1
        m(f'ptVisPass{c}', vp)
        m(f'ptHidFail{c}', hf)
        m(f'ptOverfit{c}', f'{100 * hf / vp:.1f}' if vp else '--')

    # ---------------------------------------------------------- cost and effort
    m.blank('Effort and money. Medians, because a handful of runs are far out in the tail.')
    for c in COND:
        toks, walls, turns, costs = [], [], [], []
        for run in (r1, r2):
            for t in full:
                for acc, k in ((toks, 'tokens_total'), (walls, 'wall_s'),
                               (turns, 'turns'), (costs, 'cost_usd')):
                    v = meta(run, t, c, k)
                    if v is not None:
                        acc.append(v)
        m(f'ptMedTok{c}', thousands(np.median(toks)))
        m(f'ptMedWall{c}', f'{np.median(walls):.0f}')
        m(f'ptMedTurns{c}', f'{np.median(turns):.1f}')
        m(f'ptSumUsd{c}', f'{sum(costs):.2f}')
        fixed = pooled[c][0]
        m(f'ptUsdPerFix{c}', f'{sum(costs) / fixed:.2f}' if fixed else '--')
    allcost = sum(meta(run, t, c, 'cost_usd') or 0
                  for run in (r1, r2) for t in full for c in COND)
    m('ptTotalUsd', f'{allcost:.2f}')

    # ---------------------------------------------------------- the wall clock
    m.blank('The 900 s wall: who hits it, and what happens when they do.')
    for c in COND:
        to = n = 0
        fix_to = n_to = fix_ok = n_ok = 0
        for run in (r1, r2):
            for t in full:
                r = run.get((t[0], t[1], c))
                if not r:
                    continue
                n += 1
                t_out = bool((r.get('agent_meta') or {}).get('timed_out'))
                if t_out:
                    to += 1
                    n_to += 1
                    fix_to += 1 if r.get('verified_repair') is True else 0
                else:
                    n_ok += 1
                    fix_ok += 1 if r.get('verified_repair') is True else 0
        m(f'ptTimeout{c}', to)
        m(f'ptTimeoutPct{c}', f'{100 * to / n:.1f}')
        m(f'ptFixIfTimeout{c}', f'{100 * fix_to / n_to:.1f}' if n_to else '--')
        m(f'ptFixIfDone{c}', f'{100 * fix_ok / n_ok:.1f}' if n_ok else '--')

    # Every cut-off run across both passes. Quoted in the effort tables' note,
    # because these are exactly the runs with no token or cost figure recorded.
    m('ptTimeoutRuns', sum(1 for run in (r1, r2) for t in full for c in COND
                           if ((run.get((t[0], t[1], c)) or {}).get('agent_meta') or {})
                           .get('timed_out') is True))

    # Does spending wall time mean spending tokens? Only in A.
    for c in COND:
        xs, ys = [], []
        for run in (r1, r2):
            for t in full:
                a_, b_ = meta(run, t, c, 'tokens_total'), meta(run, t, c, 'wall_s')
                if a_ is not None and b_ is not None:
                    xs.append(a_)
                    ys.append(b_)
        rho, _ = stats.spearmanr(xs, ys)
        m(f'ptRhoTokWall{c}', f'{rho:.3f}')

    # ---------------------------------------------------------- effort vs outcome
    m.blank('Effort predicts failure, not success: failed runs are the expensive ones.')
    fix_t, fail_t, fix_w, fail_w, fix_n, fail_n = [], [], [], [], [], []
    for run in (r1, r2):
        for t in full:
            for c in COND:
                r = run.get((t[0], t[1], c))
                if not r:
                    continue
                tok = num((r.get('agent_meta') or {}).get('tokens_total'))
                wal = num((r.get('agent_meta') or {}).get('wall_s'))
                tur = num((r.get('agent_meta') or {}).get('turns'))
                dst = (fix_t, fix_w, fix_n) if r.get('verified_repair') is True \
                    else (fail_t, fail_w, fail_n)
                for acc, v in zip(dst, (tok, wal, tur)):
                    if v is not None:
                        acc.append(v)
    m('ptTokFixed', thousands(np.median(fix_t)))
    m('ptTokFailed', thousands(np.median(fail_t)))
    m('ptWallFixed', f'{np.median(fix_w):.0f}')
    m('ptWallFailed', f'{np.median(fail_w):.0f}')
    m('ptTurnsFixed', f'{np.median(fix_n):.1f}')
    m('ptTurnsFailed', f'{np.median(fail_n):.1f}')
    m('ptTokOutcomeP', pval(stats.mannwhitneyu(fix_t, fail_t).pvalue))
    m('ptWallOutcomeP', pval(stats.mannwhitneyu(fix_w, fail_w).pvalue))
    m('ptTurnsOutcomeP', pval(stats.mannwhitneyu(fix_n, fail_n).pvalue))
    m('ptNFixed', len(fix_t))
    m('ptNFailed', len(fail_t))
    m('ptWallNFixed', len(fix_w))
    m('ptWallNFailed', len(fail_w))

    # Effort against how hard the task turned out to be (0-6 conditions solved it).
    diff, dtok, dwall = [], [], []
    for t in full:
        solved = sum(1 for run in (r1, r2) for c in COND if got(run, t, c) is True)
        ts = [meta(run, t, c, 'tokens_total') for run in (r1, r2) for c in COND]
        ws = [meta(run, t, c, 'wall_s') for run in (r1, r2) for c in COND]
        ts = [v for v in ts if v is not None]
        ws = [v for v in ws if v is not None]
        if ts and ws:
            diff.append(solved)
            dtok.append(float(np.median(ts)))
            dwall.append(float(np.median(ws)))
    m('ptRhoDiffTok', f'{stats.spearmanr(diff, dtok).statistic:.3f}')
    m('ptRhoDiffWall', f'{stats.spearmanr(diff, dwall).statistic:.3f}')

    # ---------------------------------------------------------- diagnosis
    # Scored automatically by dataset-build/stage5-eval/diagnosis.py against the
    # recorded fault. Edit consistency needs each run's workspace, which lives under
    # the run roots rather than beside the results, so it is reported as unavailable
    # rather than guessed at.
    diag = {}
    for tag, src, run in (('One', RUN1, r1), ('Two', RUN2, r2)):
        p = src.with_name(src.stem + '-diagnosis.json')
        scores = json.loads(p.read_text())['scores']
        seen = set()
        for record in scores:
            key = record['circuit'], record['instance'], record['condition']
            if key in seen or key not in expected:
                raise ValueError(f'unexpected or duplicate diagnosis in {p}: {key}')
            if record['verified_repair'] != run[key]['verified_repair']:
                raise ValueError(f'diagnosis verdict mismatch in {p}: {key}')
            seen.add(key)
            diag[(tag,) + key] = record
        if seen != expected:
            raise ValueError(f'incomplete diagnosis scores in {p}')
    diag_rows = []
    if diag:
        m.blank('Diagnosis quality, scored against the recorded fault.')
        for c in COND:
            sel = [s for (tg, ci, ii, cc), s in diag.items() if cc == c]
            n = len(sel)
            loc = sum(1 for s in sel if s.get('localization_hit'))
            lcomp = sum(1 for s in sel if s.get('localization_complete'))
            cat = sum(1 for s in sel if s.get('category_correct'))
            m(f'ptLoc{c}', f'{loc}/{n}')
            m(f'ptLocPct{c}', f'{100 * loc / n:.1f}')
            m(f'ptLocComplete{c}', f'{lcomp}/{n}')
            m(f'ptCat{c}', f'{cat}/{n}')
            m(f'ptCatPct{c}', f'{100 * cat / n:.1f}')
            # right fix / right reason, the cross-tab the proposal asked for
            cells = {(1, 1): 0, (1, 0): 0, (0, 1): 0, (0, 0): 0}
            for s in sel:
                cells[(int(bool(s.get('verified_repair'))),
                       int(bool(s.get('localization_hit'))))] += 1
            for (fix, why), v in cells.items():
                m(f'ptXt{"Fix" if fix else "NoFix"}{"Why" if why else "NoWhy"}{c}', v)
            diag_rows.append(
                f'{c} & {loc}/{n} & {lcomp}/{n} & {cat}/{n} & {cells[(1,1)]} & '
                f'{cells[(1,0)]} & {cells[(0,1)]} & {cells[(0,0)]}\\\\')

    # ---------------------------------------------------------- tables
    tables = []

    def table(body, caption, label, cols, note=None, star=False):
        env = 'table*' if star else 'table'
        style = r'\setlength{\tabcolsep}{3.5pt}' if label in {
            'tab:effort', 'tab:effort-method', 'tab:cost', 'tab:timeout', 'tab:retest'
        } else ''
        tables.append(
            f'\\begin{{{env}}}[t]\\caption{{{caption}}}\\label{{{label}}}\n'
            f'\\centering{style}\\begin{{tabular}}{{{cols}}}\\toprule\n{body}\\bottomrule\n'
            f'\\end{{tabular}}\n'
            + (f'\\\\[2pt]\\footnotesize {note}\n' if note else '')
            + f'\\end{{{env}}}\n')

    # 1. headline
    rows = []
    for c in COND:
        k1, n1 = rate[('One', c)]
        k2, n2 = rate[('Two', c)]
        kp, np_ = pooled[c]
        lo, hi = wilson(kp, np_)
        rows.append(f'{c} --- {CONDNAME[c]} & {k1}/{n1} & {100*k1/n1:.1f} & {k2}/{n2} & '
                    f'{100*k2/n2:.1f} & {kp}/{np_} & {100*kp/np_:.1f} & '
                    f'[{100*lo:.1f}, {100*hi:.1f}]\\\\')
    table('condition & \\multicolumn{2}{c}{run 1} & \\multicolumn{2}{c}{run 2} & '
          '\\multicolumn{3}{c}{pooled}\\\\\n'
          '\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}\\cmidrule(lr){6-8}\n'
          ' & $k/n$ & \\% & $k/n$ & \\% & $k/n$ & \\% & 95\\% CI\\\\\\midrule\n'
          + '\n'.join(rows) + '\n',
          'Verified repair rate by feedback condition. Both passes run the same 76 '
          'pre-registered tasks under identical settings. Pooled Wilson intervals are descriptive and ignore repeated tasks.',
          'tab:headline', 'lrrrrrrr',
          note='A run is a verified repair only if it passes every visible specification '
               'at all nine supply and temperature points and every applicable hidden test.',
          star=True)

    # 2. paired comparisons
    rows = []
    for x, y in pairs:
        cells = []
        for run in (r1, r2):
            b, c = discord_run(run, x, y)
            cells.append(f'{b}:{c} & {mcnemar_exact(b, c)[0]:.4f}')
        d = score[y] - score[x]
        nb, nc = int((d > 0).sum()), int((d < 0).sum())
        psign = mcnemar_exact(nb, nc)[0]
        w = wilcox(score[y], score[x])
        gap = 100 * (score[y].mean() - score[x].mean()) / 2
        lo, hi = intervals[x, y]
        rows.append(
            f'{x} vs {y} & ' + ' & '.join(cells) +
            f' & {gap:+.1f} & [{100*lo:+.1f}, {100*hi:+.1f}] & {nb}:{nc} & {psign:.4f} & '
            + (f'{w.pvalue:.4f}' if w is not None else 'n/a')
            + f' & {holm_adj[f"{x}{y}"]:.4f}\\\\')
    table('comparison & \\multicolumn{2}{c}{run 1} & \\multicolumn{2}{c}{run 2} & '
          '\\multicolumn{6}{c}{both passes, by task}\\\\\n'
          '\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}\\cmidrule(lr){6-11}\n'
          ' & disc. & $p$ & disc. & $p$ & gap pp & 95\\% CI & tasks & sign $p$ & '
          'Wilcoxon $p$ & Holm\\\\\\midrule\n'
          + '\n'.join(rows) + '\n',
          'Paired comparisons. Within a pass, exact McNemar over the 76 tasks; the '
          'discordant column reads (later wins):(earlier wins). Across both passes, each '
          'task is scored 0--2 by how many of its two passes the condition solved, and '
          'the two score vectors are compared directly.',
          'tab:paired', 'lrrrrrrrrrr',
          note='Pooling the two passes as 152 independent McNemar pairs would count every '
               'task twice; the task-level test is used instead. Holm is over the three '
               'sign tests. No comparison survives it.',
          star=True)

    # 3. subtlety interaction
    rows = []
    for g in groups:
        gt = [t for t in full if subt[t] == g]
        cells = []
        for c in COND:
            k = sum(1 for run in (r1, r2) for t in gt if got(run, t, c) is True)
            n = sum(1 for run in (r1, r2) for t in gt if type(got(run, t, c)) is bool)
            cells.append(f'{k}/{n} & {100*k/n:.1f}' if n else '-- & --')
        idx = [full.index(t) for t in gt]
        d = score['C'][idx] - score['A'][idx]
        gb, gc = int((d > 0).sum()), int((d < 0).sum())
        p = mcnemar_exact(gb, gc)[0]
        gap = 100 * (score['C'][idx].mean() - score['A'][idx].mean()) / 2
        rows.append(f'{g} ({len(gt)} tasks) & ' + ' & '.join(cells)
                    + f' & {gap:+.1f} & {gb}:{gc} & {p:.4f}\\\\')
    table('fault visibility & \\multicolumn{2}{c}{A} & \\multicolumn{2}{c}{B} & '
          '\\multicolumn{2}{c}{C} & \\multicolumn{3}{c}{A vs C}\\\\\n'
          '\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}\\cmidrule(lr){6-7}\\cmidrule(lr){8-10}\n'
          ' & $k/n$ & \\% & $k/n$ & \\% & $k/n$ & \\% & gap pp & tasks & $p$'
          '\\\\\\midrule\n'
          + '\n'.join(rows) + '\n',
          'Exploratory split by fault visibility. The last two columns give task wins '
          'for C versus A and two-sided sign tests. Every task fails one visible specification.',
          'tab:subtlety', 'lrrrrrrrrr', star=True)

    # Match each frozen task to the final release by circuit and name.
    release = json.loads((HERE.parent / 'dataset-release' / 'dataset.json').read_text())
    instances = {(r['circuit'], r['name']): r for r in release['instances']}
    if any(instances[t]['difficulty'] != 'hard' or len(instances[t]['failing_specs']) != 1
           for t in full):
        raise ValueError('sample does not match the released hard tier')
    rows = []
    for circuit in sorted(sample):
        records = [v for (cid, _), v in instances.items() if cid == circuit]
        hard_count = sum(v['difficulty'] == 'hard' for v in records)
        group = [t for t in full if t[0] == circuit]
        subtle = sum(subt[t] == 'subtle' for t in group)
        rates = [
            f'{sum(got(run, t, c) for run in (r1, r2) for t in group)}/{2*len(group)}'
            for c in COND]
        rows.append(' & '.join([tex(circuit), str(len(records)), str(hard_count),
                                str(len(group)), str(subtle), *rates]) + r'\\')
    table(r'circuit & released & hard & sampled & subtle & A & B & C\\\midrule' + '\n'
          + '\n'.join(rows) + '\n',
          'Coverage and verified repairs by circuit. Released and hard count instances '
          'in the final release. Sampled and subtle count distinct tasks in the frozen '
          'sample. Each condition contributes two runs per sampled task.',
          'tab:coverage', 'lrrrrrrr', star=True)

    # 4. by family / category / method / composition
    for field, cap, lab in (('family', 'circuit family', 'tab:family'),
                            ('fault_category', 'fault category', 'tab:category'),
                            ('generation_method', 'generation method', 'tab:method'),
                            ('composition', 'fault composition', 'tab:composition')):
        vals = sorted({(r1.get((t[0], t[1], 'A')) or {}).get(field) or '?' for t in full})
        rows = []
        for v in vals:
            gt = [t for t in full
                  if ((r1.get((t[0], t[1], 'A')) or {}).get(field) or '?') == v]
            cells = []
            for c in COND:
                k = sum(1 for run in (r1, r2) for t in gt if got(run, t, c) is True)
                n = sum(1 for run in (r1, r2) for t in gt if type(got(run, t, c)) is bool)
                cells.append(f'{k}/{n}' if n else '--')
            rows.append(f'{tex(str(v))} & {len(gt)} & ' + ' & '.join(cells) + '\\\\')
        table('group & tasks & A & B & C\\\\\\midrule\n' + '\n'.join(rows) + '\n',
              f'Verified repairs by {cap}, pooled over both passes '
              '(denominator is tasks $\\times$ 2 passes).',
              lab, 'lrrrr')

    # 4c. Effort against fault type. The tables above ask whether a fault was
    # repaired; these ask what the attempt consumed. Medians are over runs that
    # recorded a figure: a run cut off at the 900 s wall records no token and no
    # cost value at all, and every one of the 60 such runs is missing from the
    # token column. Hard groups are therefore measured on their survivors, which
    # understates their cost. That bias is stated in the table note.
    def effort_block(field):
        vals = sorted({(r1.get((t[0], t[1], 'A')) or {}).get(field) or '?'
                       for t in full}, key=str)
        out = []
        for v in vals:
            gt = [t for t in full
                  if ((r1.get((t[0], t[1], 'A')) or {}).get(field) or '?') == v]
            runs = []
            for run in (r1, r2):
                for t in gt:
                    for c in COND:
                        r = run.get((t[0], t[1], c))
                        if r is not None and type(r.get('verified_repair')) is bool:
                            runs.append(r)
            if not runs:
                continue
            n = len(runs)
            rep = sum(1 for r in runs if r.get('verified_repair') is True)
            cut = sum(1 for r in runs
                      if (r.get('agent_meta') or {}).get('timed_out') is True)
            tok = [x for x in (num((r.get('agent_meta') or {}).get('tokens_total'))
                               for r in runs) if x is not None]
            wal = [x for x in (num((r.get('agent_meta') or {}).get('wall_s'))
                               for r in runs) if x is not None]
            out.append(f'{tex(str(v))} & {n} & {100 * rep / n:.1f} & {100 * cut / n:.1f} '
                       f'& {thousands(np.median(tok))} & {np.median(wal):.0f}\\\\')
        return out

    EFFHEAD = ('grouping & runs & repaired \\% & cut off \\% & median tokens & '
               'median s\\\\\\midrule\n')
    EFFNOTE = ('Medians use available records. Token counts exclude the '
               '\\ptTimeoutRuns{} timeouts. Wall times include timeouts and exclude '
               'usage-limit interruptions.')

    body = ['\\multicolumn{6}{l}{\\itshape by fault category}\\\\']
    body += effort_block('fault_category')
    body.append('\\addlinespace')
    body.append('\\multicolumn{6}{l}{\\itshape by visibility}\\\\')
    body += effort_block('subtlety')
    body.append('\\addlinespace')
    body.append('\\multicolumn{6}{l}{\\itshape by number of injected faults}\\\\')
    body += effort_block('n_faults')
    table(EFFHEAD + '\n'.join(body) + '\n',
          'Repair rates, timeouts and recorded effort by fault type across both passes.',
          'tab:effort', 'lrrrrr', note=EFFNOTE)

    table(EFFHEAD + '\n'.join(effort_block('generation_method')) + '\n',
          'Recorded effort by generation method. Each task contributes six runs.',
          'tab:effort-method', 'lrrrrr', note=EFFNOTE)

    # 4b. the tasks nothing could repair
    hard = sorted(((sum(1 for run in (r1, r2) for c in COND if got(run, t, c) is True), t)
                   for t in full), key=lambda z: (z[0], z[1]))
    rows = []
    for solved, t in hard:
        if solved > 1:
            continue
        r = r1.get((t[0], t[1], 'A')) or {}
        rows.append(f'{tex(t[0])} & {tex(t[1])} & {tex(str(r.get("fault_category") or "?"))} '
                    f'& {tex(str(r.get("subtlety") or "?"))} & {r.get("n_faults") or 1} '
                    f'& {solved}/6\\\\')
    if rows:
        table('circuit & instance & category & visibility & faults & solved'
              '\\\\\\midrule\n' + '\n'.join(rows) + '\n',
              'Every task that no more than one of the six condition-by-pass cells '
              'repaired. These are where the benchmark still has headroom.',
              'tab:hardest', 'llllrr', star=True)

    # 5. cost and effort
    rows = []
    for c in COND:
        toks, walls, turns, costs = [], [], [], []
        for run in (r1, r2):
            for t in full:
                for acc, k in ((toks, 'tokens_total'), (walls, 'wall_s'),
                               (turns, 'turns'), (costs, 'cost_usd')):
                    v = meta(run, t, c, k)
                    if v is not None:
                        acc.append(v)
        rows.append(f'{c} & {thousands(np.median(toks))} & {np.median(walls):.0f} & '
                    f'{np.median(turns):.1f} & \\${sum(costs):.2f} & '
                    f'\\${sum(costs)/pooled[c][0]:.2f}\\\\')
    table('arm & tokens & seconds & turns & total & per repair'
          '\\\\\\midrule\n' + '\n'.join(rows) + '\n',
          'Median usage and recorded cost. Cost per repair divides recorded dollars '
          'by all verified repairs, including those without cost records.',
          'tab:cost', 'lrrrrr')

    # 6. the wall clock
    rows = []
    for c in COND:
        to = n = fix_to = n_to = fix_ok = n_ok = 0
        for run in (r1, r2):
            for t in full:
                r = run.get((t[0], t[1], c))
                if not r:
                    continue
                n += 1
                if bool((r.get('agent_meta') or {}).get('timed_out')):
                    to += 1
                    n_to += 1
                    fix_to += 1 if r.get('verified_repair') is True else 0
                else:
                    n_ok += 1
                    fix_ok += 1 if r.get('verified_repair') is True else 0
        rows.append(f'{c} & {to}/{n} & {100*to/n:.1f} & '
                    f'{100*fix_ok/n_ok:.1f} & '
                    + (f'{100*fix_to/n_to:.1f}' if n_to else '--') + '\\\\')
    table('arm & timeouts & \\% & fixed, no timeout \\% & fixed, timeout \\%'
          '\\\\\\midrule\n' + '\n'.join(rows) + '\n',
          'Timeouts and verified repair rates by timeout status. Recovered '
          'usage-limit interruptions count in the group without a timeout.',
          'tab:timeout', 'lrrrr')

    # 7. test-retest
    rows = []
    for c in COND:
        xs = [1 if got(r1, t, c) is True else 0 for t in full]
        ys = [1 if got(r2, t, c) is True else 0 for t in full]
        kv, (klo, khi) = kappa(xs, ys)
        flips = sum(1 for a_, b_ in zip(xs, ys) if a_ != b_)
        b = sum(1 for a_, b_ in zip(xs, ys) if b_ and not a_)
        cc2 = sum(1 for a_, b_ in zip(xs, ys) if a_ and not b_)
        rows.append(f'{c} & {100*(1-flips/len(full)):.1f} & {kv:.3f} & '
                    f'[{klo:.3f}, {khi:.3f}] & {flips} & '
                    f'{mcnemar_exact(b, cc2)[0]:.4f}\\\\')
    table('arm & agree \\% & $\\kappa$ & 95\\% CI & flips & drift $p$'
          '\\\\\\midrule\n' + '\n'.join(rows) + '\n',
          'Agreement across passes and exact McNemar tests for directional change.',
          'tab:retest', 'lrrrrr')

    # A flat per-run dump, so the figures are drawn from the same rows as the tables
    # and cannot quietly disagree with them.
    import csv
    with open(HERE / 'part2-rows.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['pass', 'circuit', 'instance', 'condition', 'family', 'category',
                    'method', 'subtlety', 'n_faults', 'verified', 'visible', 'hidden',
                    'timed_out', 'tokens', 'wall_s', 'turns', 'cost_usd', 'solved_of_six'])
        for tag, run in (('1', r1), ('2', r2)):
            for t in full:
                solved = sum(1 for rr in (r1, r2) for c in COND if got(rr, t, c) is True)
                for c in COND:
                    r = run.get((t[0], t[1], c))
                    if not r:
                        continue
                    am = r.get('agent_meta') or {}
                    w.writerow([tag, t[0], t[1], c, r.get('family'),
                                r.get('fault_category'), r.get('generation_method'),
                                r.get('subtlety'), r.get('n_faults'),
                                int(r.get('verified_repair') is True),
                                int(r.get('visible_pass') is True),
                                int(r.get('hidden_pass') is True),
                                int(bool(am.get('timed_out'))),
                                num(am.get('tokens_total')), num(am.get('wall_s')),
                                num(am.get('turns')), num(am.get('cost_usd')), solved])

    if diag_rows:
        table('condition & localized & fully localized & category & '
              '\\multicolumn{4}{c}{fix $\\times$ localization}\\\\\n'
              '\\cmidrule(lr){5-8}\n'
              ' & & & & \\checkmark\\,\\checkmark & \\checkmark\\,$\\times$ & '
              '$\\times$\\,\\checkmark & $\\times$\\,$\\times$\\\\\\midrule\n'
              + '\n'.join(diag_rows) + '\n',
              'Diagnosis quality, scored automatically against the recorded fault over '
              'both passes. The last four columns cross verified repair against whether '
              'the first diagnosis scored a localization hit. Each pair of symbols gives '
              'repair first and localization second.',
              'tab:diagnosis', 'lrrrrrrr', star=True)

    (HERE / 'part2-macros.tex').write_text(m.text(), encoding='utf-8')
    (HERE / 'part2-tables.tex').write_text(
        '% GENERATED by report/part2_results.py -- do not edit.\n\n'
        + '\n'.join(tables), encoding='utf-8')

    # ------------------------------------------------------------ console check
    # Printed so the headline can be compared against full_analysis.py's own output
    # before the report is trusted. CLAUDE.md: verify, never assert.
    print(f'tasks {len(tasks)}, fully graded in both passes {len(full)}')
    for c in COND:
        k1, n1 = rate[('One', c)]
        k2, n2 = rate[('Two', c)]
        kp, np_ = pooled[c]
        print(f'  {c}: run1 {k1}/{n1} = {100*k1/n1:.1f}%   '
              f'run2 {k2}/{n2} = {100*k2/n2:.1f}%   '
              f'pooled {kp}/{np_} = {100*kp/np_:.1f}%')
    for x, y in pairs:
        for tag, run in (('run 1', r1), ('run 2', r2)):
            b, c = discord_run(run, x, y)
            print(f'  {x} vs {y} {tag}: discordant {b}:{c}  '
                  f'McNemar p = {mcnemar_exact(b, c)[0]:.4f}')
        d = score[y] - score[x]
        nb, nc = int((d > 0).sum()), int((d < 0).sum())
        w = wilcox(score[y], score[x])
        print(f'  {x} vs {y} both : tasks {nb}:{nc}  '
              f'gap {100*(score[y].mean()-score[x].mean())/2:+.2f} pp  '
              f'sign p = {mcnemar_exact(nb, nc)[0]:.4f}  '
              f'Wilcoxon p = {w.pvalue:.4f}  Holm = {holm_adj[f"{x}{y}"]:.4f}')
    print(f'wrote {len(m.seen)} macros and {len(tables)} tables')


if __name__ == '__main__':
    main()
