#!/usr/bin/env python3
"""Every comparison the trial-1 / trial-2 data supports, with exact tests where n is small.

    python3 full_analysis.py trial2-complete-228-balanced.json trial2-rep-final2.json

Design: 76 tasks x 3 conditions (A no simulator, B raw values, C pass/fail) x 2 trials.
Conditions are PAIRED within task; trials are PAIRED within task+condition. Nothing here
treats 2 trials as 2 independent samples.

Exact tests throughout (binomial / McNemar exact / Fisher), because the discordant counts
are routinely under 20 and normal approximations are not trustworthy there.
"""
import json, sys, math, itertools, collections
import numpy as np
from scipy import stats

COND = ('A', 'B', 'C')
RNG = np.random.default_rng(20261213)


# ---------------------------------------------------------------- helpers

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


def or_cond(b, c):
    """Paired odds ratio = b/c, with an exact interval via the binomial on b of (b+c)."""
    if b + c == 0:
        return float('nan'), (float('nan'), float('nan'))
    lo, hi = stats.binomtest(b, b + c, 0.5).proportion_ci(0.95, method='exact')
    f = lambda q: float('inf') if q >= 1 else q / (1 - q)
    orr = float('inf') if c == 0 else b / c
    return orr, (f(lo), f(hi))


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


def hdr(t, ch='='):
    print('\n' + ch * 78)
    print(t)
    print(ch * 78)


def sub(t):
    print('\n--- ' + t + ' ' + '-' * max(0, 72 - len(t)))


# ---------------------------------------------------------------- load

def load(path):
    d = json.loads(open(path).read())
    out = {}
    for r in d['rows']:
        out[(r['circuit'], r['instance'], r['condition'])] = r
    return out


t1, t2 = load(sys.argv[1]), load(sys.argv[2])
tasks = sorted({(c, i) for (c, i, _) in t1} & {(c, i) for (c, i, _) in t2})

def got(tr, t, c, field='verified_repair'):
    r = tr.get((t[0], t[1], c))
    return None if r is None else r.get(field)

# tasks where every condition is graded in both trials
full = [t for t in tasks
        if all(type(got(tr, t, c)) is bool for tr in (t1, t2) for c in COND)]

print('trial 1 : %s' % sys.argv[1])
print('trial 2 : %s' % sys.argv[2])
print('tasks   : %d  fully graded in all 3 conditions in BOTH trials: %d' % (len(tasks), len(full)))

META = {t: t1[(t[0], t[1], 'A')] for t in full}


# ================================================================ A. PRIMARY
hdr('A. PRIMARY OUTCOME  verified_repair')

sub('A1. rate per condition, Wilson 95% CI')
print('%-6s %-26s %-26s %s' % ('cond', 'trial 1', 'trial 2', 'pooled (152 runs)'))
rate = {}
for c in COND:
    row = []
    for tr in (t1, t2):
        v = [got(tr, t, c) for t in full]
        k, n = sum(v), len(v)
        rate[(id(tr), c)] = np.array(v, int)
        lo, hi = wilson(k, n)
        row.append('%2d/%2d %5.1f%% [%4.1f,%4.1f]' % (k, n, 100 * k / n, 100 * lo, 100 * hi))
    allv = np.concatenate([rate[(id(t1), c)], rate[(id(t2), c)]])
    k, n = allv.sum(), len(allv)
    lo, hi = wilson(k, n)
    print('%-6s %-26s %-26s %3d/%3d %5.1f%% [%4.1f,%4.1f]'
          % (c, row[0], row[1], k, n, 100 * k / n, 100 * lo, 100 * hi))

sub('A2. exact McNemar on each condition pair, per trial')
prim = []
for lbl, tr in (('trial 1', t1), ('trial 2', t2)):
    for a, b_ in itertools.combinations(COND, 2):
        xa, xb = rate[(id(tr), a)], rate[(id(tr), b_)]
        nb = int(((xa == 0) & (xb == 1)).sum())   # b better
        nc = int(((xa == 1) & (xb == 0)).sum())   # a better
        p, _, _ = mcnemar_exact(nb, nc)
        orr, (olo, ohi) = or_cond(nb, nc)
        d = 100 * (xb.mean() - xa.mean())
        ci = boot_paired_diff(xb, xa)
        print('%-8s %s vs %s  %+6.2f pp [%+5.1f,%+5.1f]  %s better %2d, %s better %2d, tied %2d'
              '   p=%.4f  OR=%s [%.2f,%s]'
              % (lbl, a, b_, d, 100 * ci[0], 100 * ci[1], b_, nb, a, nc,
                 len(xa) - nb - nc, p,
                 ('inf' if orr == float('inf') else '%.2f' % orr), olo,
                 ('inf' if ohi == float('inf') else '%.2f' % ohi)))
        prim.append(('%s %s-%s' % (lbl, a, b_), p))

sub('A3. pooled across trials: per-task score 0/1/2, Wilcoxon signed-rank + sign test')
score = {c: np.array([rate[(id(t1), c)][i] + rate[(id(t2), c)][i] for i in range(len(full))])
         for c in COND}
pooled = []
for a, b_ in itertools.combinations(COND, 2):
    d = score[b_] - score[a]
    nz = d[d != 0]
    w = stats.wilcoxon(score[b_], score[a], zero_method='wilcox',
                       alternative='two-sided', mode='exact' if len(nz) < 26 else 'approx') \
        if len(nz) else None
    nb, nc = int((d > 0).sum()), int((d < 0).sum())
    psign, _, _ = mcnemar_exact(nb, nc)
    ci = boot_paired_diff(score[b_] / 2, score[a] / 2)
    print('%s vs %s  %+6.2f pp [%+5.1f,%+5.1f]   %s better %2d, %s better %2d, tied %2d'
          '   sign p=%.4f   Wilcoxon p=%s'
          % (a, b_, 100 * (score[b_].mean() - score[a].mean()) / 2, 100 * ci[0], 100 * ci[1],
             b_, nb, a, nc, len(d) - nb - nc, psign,
             ('%.4f' % w.pvalue) if w is not None else 'n/a'))
    pooled.append(('pooled %s-%s' % (a, b_), psign))

sub('A4. all three conditions jointly (paired)')
for lbl, tr in (('trial 1', t1), ('trial 2', t2)):
    mat = np.column_stack([rate[(id(tr), c)] for c in COND])
    Q, df, p = cochran_q(mat)
    fr = stats.friedmanchisquare(*[mat[:, i] for i in range(3)])
    print("%-8s Cochran's Q=%.3f df=%d p=%.4f    Friedman chi2=%.3f p=%.4f"
          % (lbl, Q, df, p, fr.statistic, fr.pvalue))
mat = np.column_stack([score[c] for c in COND])
fr = stats.friedmanchisquare(*[mat[:, i] for i in range(3)])
print('pooled   Friedman on per-task 0/1/2 scores: chi2=%.3f p=%.4f' % (fr.statistic, fr.pvalue))

sub('A5. Holm correction across the three pairwise tests')
for name, ps in (('per trial', prim), ('pooled', pooled)):
    print(' %s:' % name)
    for lbl, p, padj in holm(ps):
        print('   %-18s p=%.4f  Holm-adjusted=%.4f %s'
              % (lbl, p, padj, '*' if padj < 0.05 else ''))


# ================================================================ B. RELIABILITY
hdr('B. TEST-RETEST RELIABILITY  (same task, same condition, two independent runs)')
print('%-6s %-24s %-24s %s' % ('cond', 'agreement', "Cohen's kappa", 'trial effect (exact McNemar)'))
for c in COND:
    x, y = rate[(id(t1), c)], rate[(id(t2), c)]
    agree = int((x == y).sum())
    lo, hi = wilson(agree, len(x))
    k, (klo, khi) = kappa(x, y)
    nb = int(((x == 0) & (y == 1)).sum())
    nc = int(((x == 1) & (y == 0)).sum())
    p, _, _ = mcnemar_exact(nb, nc)
    print('%-6s %2d/%2d %5.1f%% [%4.1f,%4.1f]  %6.3f [%6.3f,%6.3f]   fail->pass %d, pass->fail %d, p=%.4f'
          % (c, agree, len(x), 100 * agree / len(x), 100 * lo, 100 * hi,
             k, klo, khi, nb, nc, p))
print('\nkappa reads: <0.40 poor, 0.40-0.60 moderate, 0.60-0.80 substantial, >0.80 almost perfect.')
print('The trial-effect column tests DRIFT: a significant p would mean trial 2 differs')
print('systematically from trial 1 for that condition, beyond symmetric noise.')


# ================================================================ C. POWER
hdr('C. POWER  (what this design could and could not have detected)')
n = len(full)
for a, b_ in itertools.combinations(COND, 2):
    xa = np.concatenate([rate[(id(t1), a)], rate[(id(t2), a)]])
    xb = np.concatenate([rate[(id(t1), b_)], rate[(id(t2), b_)]])
    pb = float(((xa == 0) & (xb == 1)).mean())
    pc = float(((xa == 1) & (xb == 0)).mean())
    pw = power_mcnemar(pb, pc, n)
    need = None
    for cand in range(40, 2001, 10):
        if power_mcnemar(pb, pc, cand, reps=1200) >= 0.80:
            need = cand
            break
    print('%s vs %s  discordance %.3f / %.3f   power at n=%d: %.2f   n for 80%% power: %s'
          % (a, b_, pb, pc, n, pw, need if need else '>2000'))
print('\nMinimum detectable effect at n=76, 80% power, holding total discordance fixed:')
for tot in (0.15, 0.20, 0.25, 0.30):
    best = None
    for split in np.arange(0.50, 0.96, 0.01):
        pb, pc = tot * split, tot * (1 - split)
        if power_mcnemar(pb, pc, n, reps=1200) >= 0.80:
            best = 100 * (pb - pc)
            break
    print('  total discordance %.0f%%  ->  MDE %s pp' % (100 * tot, ('%.1f' % best) if best else 'n/a'))


# ================================================================ D. SECONDARY
hdr('D. SECONDARY OUTCOMES')

sub('D1. legality and the visible/hidden split (overfitting to the visible spec)')
print('%-6s %-14s %-14s %-16s %s' % ('cond', 'legal', 'visible_pass', 'hidden_pass',
                                     'P(hidden FAIL | visible pass)'))
ovf = {}
for c in COND:
    L = V = H = VP = VPHF = 0
    for tr in (t1, t2):
        for t in full:
            r = tr[(t[0], t[1], c)]
            L += bool(r.get('legal'))
            v, h = r.get('visible_pass'), r.get('hidden_pass')
            V += bool(v); H += bool(h)
            if v is True:
                VP += 1
                if h is False:
                    VPHF += 1
    N = 2 * len(full)
    ovf[c] = (VPHF, VP)
    lo, hi = wilson(VPHF, VP) if VP else (float('nan'),) * 2
    print('%-6s %3d/%3d %4.1f%%  %3d/%3d %4.1f%%  %3d/%3d %5.1f%%   %2d/%3d = %5.1f%% [%4.1f,%4.1f]'
          % (c, L, N, 100 * L / N, V, N, 100 * V / N, H, N, 100 * H / N,
             VPHF, VP, 100 * VPHF / VP if VP else float('nan'),
             100 * lo, 100 * hi))
print('\nIf richer feedback caused overfitting, P(hidden fail | visible pass) would RISE from A to C.')
for a, b_ in itertools.combinations(COND, 2):
    tab = [[ovf[a][0], ovf[a][1] - ovf[a][0]], [ovf[b_][0], ovf[b_][1] - ovf[b_][0]]]
    orr, p = stats.fisher_exact(tab)
    print('  %s vs %s  Fisher exact p=%.4f  OR=%.3f' % (a, b_, p, orr))

sub('D2. effort and cost per run (paired Wilcoxon on task means across both trials)')
def meta(tr, t, c, k):
    r = tr[(t[0], t[1], c)]
    m = r.get('agent_meta') or {}
    return m.get(k)

for field, label, scale in (('turns', 'turns', 1), ('tokens_total', 'tokens', 1),
                            ('cost_usd', 'cost $', 1), ('wall_s', 'wall s', 1)):
    vals = {}
    for c in COND:
        v = []
        for t in full:
            xs = [meta(tr, t, c, field) for tr in (t1, t2)]
            xs = [x for x in xs if isinstance(x, (int, float))]
            v.append(np.mean(xs) if xs else np.nan)
        vals[c] = np.array(v, float)
    line = '  '.join('%s mean %8.1f med %8.1f' % (c, np.nanmean(vals[c]), np.nanmedian(vals[c]))
                     for c in COND)
    print('%-8s %s' % (label, line))
    for a, b_ in itertools.combinations(COND, 2):
        m = ~(np.isnan(vals[a]) | np.isnan(vals[b_]))
        if m.sum() > 5 and np.any(vals[a][m] != vals[b_][m]):
            w = stats.wilcoxon(vals[a][m], vals[b_][m])
            print('         %s vs %s  Wilcoxon p=%.4f  (n=%d)' % (a, b_, w.pvalue, m.sum()))

sub('D3. submissions used, simulator calls, timeouts')
for field, label in (('candidate_id', 'submissions used'), ('sim_calls', 'simulator calls'),
                     ('edits', 'edits'), ('diagnoses', 'diagnoses')):
    line = []
    for c in COND:
        v = [tr[(t[0], t[1], c)].get(field) for tr in (t1, t2) for t in full]
        v = [x for x in v if isinstance(x, (int, float))]
        line.append('%s mean %6.2f med %4.1f' % (c, np.mean(v), np.median(v)))
    print('%-18s %s' % (label, '  '.join(line)))
to = []
for c in COND:
    k = sum(bool((tr[(t[0], t[1], c)].get('agent_meta') or {}).get('timed_out'))
            for tr in (t1, t2) for t in full)
    to.append('%s %2d/%3d %4.1f%%' % (c, k, 2 * len(full), 100 * k / (2 * len(full))))
print('%-18s %s' % ('timed out at wall', '  '.join(to)))

sub('D4. efficiency: cost and tokens per VERIFIED repair')
for c in COND:
    cost = sum((tr[(t[0], t[1], c)].get('agent_meta') or {}).get('cost_usd') or 0
               for tr in (t1, t2) for t in full)
    tok = sum((tr[(t[0], t[1], c)].get('agent_meta') or {}).get('tokens_total') or 0
              for tr in (t1, t2) for t in full)
    nv = int(np.concatenate([rate[(id(t1), c)], rate[(id(t2), c)]]).sum())
    print('%-6s total $%7.2f over %3d runs   %2d verified   $%5.2f per repair   %7.0f tokens per repair'
          % (c, cost, 2 * len(full), nv, cost / nv if nv else float('nan'),
             tok / nv if nv else float('nan')))


# ================================================================ E. SUBGROUPS
hdr('E. SUBGROUPS AND INTERACTIONS  (does the condition effect depend on the fault?)')

def subgroup(field, getter=None):
    g = collections.defaultdict(list)
    for i, t in enumerate(full):
        v = (getter(META[t]) if getter else META[t].get(field))
        g[v].append(i)
    return g

for field, getter in (('subtlety', None), ('fault_category', None), ('family', None),
                      ('circuit', lambda r: r['circuit']), ('composition', None),
                      ('n_faults', None), ('difficulty', None), ('split', None),
                      ('subtlety_grade', None)):
    g = subgroup(field, getter)
    if len(g) < 2:
        continue
    sub('E. by %s' % field)
    print('%-34s %4s   %-18s %-18s %-18s  %s' % ('level', 'n', 'A', 'B', 'C', 'A vs C (pooled)'))
    for lvl, idx in sorted(g.items(), key=lambda kv: -len(kv[1])):
        if len(idx) < 2:
            continue
        cells = []
        for c in COND:
            v = np.concatenate([rate[(id(t1), c)][idx], rate[(id(t2), c)][idx]])
            cells.append('%2d/%2d %5.1f%%' % (v.sum(), len(v), 100 * v.mean()))
        dA, dC = score['A'][idx], score['C'][idx]
        d = dC - dA
        nb, nc = int((d > 0).sum()), int((d < 0).sum())
        p, _, _ = mcnemar_exact(nb, nc)
        print('%-34s %4d   %-18s %-18s %-18s  %+6.2f pp  C+%d A+%d  p=%.4f'
              % (str(lvl)[:34], len(idx), cells[0], cells[1], cells[2],
                 100 * (dC.mean() - dA.mean()) / 2, nb, nc, p))

sub('E. interaction test: is the A-vs-C gap the same across levels?')
print('Breslow-Day-style check via Fisher on (helped by C) x (level), pooled over trials.')
for field in ('subtlety', 'fault_category', 'composition', 'difficulty'):
    g = subgroup(field)
    levels = [(k, v) for k, v in g.items() if len(v) >= 5]
    if len(levels) < 2:
        continue
    tab, labs = [], []
    for lvl, idx in levels:
        d = score['C'][idx] - score['A'][idx]
        tab.append([int((d > 0).sum()), int((d <= 0).sum())])
        labs.append(str(lvl))
    tab = np.array(tab)
    if tab.shape[0] == 2:
        orr, p = stats.fisher_exact(tab)
        print('  %-16s %s   Fisher p=%.4f  OR=%.3f' % (field, dict(zip(labs, tab.tolist())), p, orr))
    else:
        chi2, p, dof, _ = stats.chi2_contingency(tab)
        print('  %-16s %s   chi2=%.3f df=%d p=%.4f'
              % (field, dict(zip(labs, tab.tolist())), chi2, dof, p))


# ================================================================ F. TASK STRUCTURE
hdr('F. TASK STRUCTURE  (where the signal actually lives)')
tot = {t: sum(int(got(tr, t, c)) for tr in (t1, t2) for c in COND) for t in full}
dist = collections.Counter(tot.values())
sub('F1. tasks by how many of their 6 runs were repaired')
for k in range(7):
    nn = dist.get(k, 0)
    print('  %d/6 repaired : %2d task(s)  %s' % (k, nn, '#' * nn))
always = sum(1 for t in full if tot[t] == 6)
never = sum(1 for t in full if tot[t] == 0)
print('\n  always solved (6/6): %2d   never solved (0/6): %2d   informative: %2d of %d'
      % (always, never, len(full) - always - never, len(full)))
print('  Those %d uninformative tasks contribute nothing to ANY paired comparison;' % (always + never))
print('  the effective sample carrying the result is %d tasks.' % (len(full) - always - never))

sub('F2. condition-sensitive tasks (pooled score, both trials)')
for a, b_ in itertools.combinations(COND, 2):
    d = score[b_] - score[a]
    print('  %s>%s on %2d tasks, %s>%s on %2d, equal on %2d'
          % (b_, a, int((d > 0).sum()), a, b_, int((d < 0).sum()), int((d == 0).sum())))

sub('F3. the tasks C solved and A did not (both trials)')
for i, t in enumerate(full):
    if score['C'][i] - score['A'][i] >= 2:
        print('  %-26s %-44s A %d/2  C %d/2' % (t[0][:26], t[1][:44], score['A'][i], score['C'][i]))
sub('F4. the tasks A solved and C did not (both trials)')
for i, t in enumerate(full):
    if score['A'][i] - score['C'][i] >= 2:
        print('  %-26s %-44s A %d/2  C %d/2' % (t[0][:26], t[1][:44], score['A'][i], score['C'][i]))

hdr('END', '=')
