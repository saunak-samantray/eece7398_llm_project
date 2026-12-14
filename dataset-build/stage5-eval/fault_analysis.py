#!/usr/bin/env python3
"""Fault-level analysis: which faults were fixed, and what effort each one cost.

    python3 fault_analysis.py trial2-complete-228-balanced.json trial2-rep-final2.json

Unit of analysis here is the FAULT (task), not the condition. 76 faults x 3 conditions
x 2 trials = 456 runs. Effort fields come from agent_meta and are per run.
"""
import json, sys, math, collections, itertools
import numpy as np
from scipy import stats

COND = ('A', 'B', 'C')


def hdr(t, ch='='):
    print('\n' + ch * 100)
    print(t)
    print(ch * 100)


def sub(t):
    print('\n--- ' + t + ' ' + '-' * max(0, 94 - len(t)))


def spearman(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    m = ~(np.isnan(x) | np.isnan(y))
    if m.sum() < 4:
        return float('nan'), float('nan'), 0
    r = stats.spearmanr(x[m], y[m])
    return r.statistic, r.pvalue, int(m.sum())


def mw(a, b):
    """Mann-Whitney U, two-sided, with a rank-biserial effect size."""
    num = lambda xs: [float(v) for v in xs
                      if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v]
    a, b = num(a), num(b)
    if len(a) < 3 or len(b) < 3:
        return float('nan'), float('nan'), len(a), len(b)
    u = stats.mannwhitneyu(a, b, alternative='two-sided')
    rb = 1 - (2 * u.statistic) / (len(a) * len(b))
    return u.pvalue, -rb, len(a), len(b)


def load(path):
    d = json.loads(open(path).read())
    return {(r['circuit'], r['instance'], r['condition']): r for r in d['rows']}


t1, t2 = load(sys.argv[1]), load(sys.argv[2])
tasks = sorted({(c, i) for (c, i, _) in t1} & {(c, i) for (c, i, _) in t2})
full = [t for t in tasks
        if all(type(t1.get((t[0], t[1], c), {}).get('verified_repair')) is bool
               and type(t2.get((t[0], t[1], c), {}).get('verified_repair')) is bool
               for c in COND)]

RUNS = []          # one entry per run
for tri, tr in ((1, t1), (2, t2)):
    for t in full:
        for c in COND:
            r = tr[(t[0], t[1], c)]
            m = r.get('agent_meta') or {}
            RUNS.append(dict(
                trial=tri, circuit=t[0], instance=t[1], cond=c,
                ok=bool(r.get('verified_repair')),
                cat=r.get('fault_category'), sub=r.get('subtlety'),
                fam=r.get('family'), nf=r.get('n_faults'), comp=r.get('composition'),
                tok=m.get('tokens_total'), cost=m.get('cost_usd'),
                turns=m.get('turns'), wall=r.get('wall_seconds'),
                cands=r.get('candidate_id'), sims=r.get('sim_calls'),
                timeout=bool(m.get('timed_out'))))

SC = {}            # per task: per-condition 0/1/2 and overall 0..6
for t in full:
    s = {c: sum(int(tr[(t[0], t[1], c)]['verified_repair']) for tr in (t1, t2)) for c in COND}
    s['tot'] = sum(s[c] for c in COND)
    s['cat'] = t1[(t[0], t[1], 'A')].get('fault_category')
    s['sub'] = t1[(t[0], t[1], 'A')].get('subtlety')
    s['nf'] = t1[(t[0], t[1], 'A')].get('n_faults')
    SC[t] = s

print('faults (tasks): %d     runs: %d' % (len(full), len(RUNS)))


# ============================================================ 1. WHICH FAULTS WERE FIXED
hdr('1. EVERY FAULT, AND WHICH CONDITIONS FIXED IT  (score = repairs out of 2 trials)')
print('%-26s %-46s %-12s %-8s %2s %3s %3s %3s  %s'
      % ('circuit', 'fault', 'category', 'subtle', 'n', 'A', 'B', 'C', 'total'))
print('-' * 130)
for t in sorted(full, key=lambda t: (SC[t]['tot'], t[0], t[1])):
    s = SC[t]
    bar = '#' * s['tot'] + '.' * (6 - s['tot'])
    print('%-26s %-46s %-12s %-8s %2s %3d %3d %3d  %d/6 %s'
          % (t[0][:26], t[1][:46], str(s['cat'])[:12], str(s['sub'])[:8],
             s['nf'], s['A'], s['B'], s['C'], s['tot'], bar))

sub('1b. faults NEVER fixed in any condition (0/6)')
none = [t for t in full if SC[t]['tot'] == 0]
for t in none:
    print('   %-26s %-46s %-12s %s fault(s)' % (t[0][:26], t[1][:46], SC[t]['cat'], SC[t]['nf']))
print('   %d of %d faults' % (len(none), len(full)))

sub('1c. faults fixed by every condition in both trials (6/6)')
print('   %d of %d faults -- these cannot discriminate between conditions'
      % (sum(1 for t in full if SC[t]['tot'] == 6), len(full)))

sub('1d. faults where the simulator was decisive (C fixed twice, A never)')
for t in sorted(full):
    if SC[t]['C'] == 2 and SC[t]['A'] == 0:
        print('   %-26s %-46s %-12s %-8s' % (t[0][:26], t[1][:46], SC[t]['cat'], SC[t]['sub']))

sub('1e. faults where A beat C (A fixed twice, C never)')
hits = [t for t in sorted(full) if SC[t]['A'] == 2 and SC[t]['C'] == 0]
for t in hits:
    print('   %-26s %-46s %-12s %-8s' % (t[0][:26], t[1][:46], SC[t]['cat'], SC[t]['sub']))
print('   %d fault(s)' % len(hits))


# ============================================================ 2. EFFORT VS OUTCOME
hdr('2. EFFORT VS OUTCOME  (does a failed run cost more than a successful one?)')
print('%-8s %-10s %12s %12s   %-28s' % ('cond', 'metric', 'fixed', 'not fixed', 'Mann-Whitney'))
for c in COND:
    for field, lbl, fmt in (('tok', 'tokens', '%12.0f'), ('wall', 'wall s', '%12.1f'),
                            ('turns', 'turns', '%12.2f'), ('cost', 'cost $', '%12.3f'),
                            ('cands', 'submissions', '%12.2f')):
        a = [r[field] for r in RUNS if r['cond'] == c and r['ok'] and isinstance(r[field], (int, float))]
        b = [r[field] for r in RUNS if r['cond'] == c and not r['ok'] and isinstance(r[field], (int, float))]
        p, eff, na, nb = mw(a, b)
        print(('%-8s %-10s ' + fmt + ' ' + fmt + '   p=%.4f  rank-biserial %+.2f  (n=%d/%d)')
              % (c, lbl, np.mean(a) if a else float('nan'), np.mean(b) if b else float('nan'),
                 p, eff, na, nb))
    print()
print('rank-biserial > 0 means FAILED runs consumed more of that resource.')

sub('2b. pooled over conditions')
for field, lbl in (('tok', 'tokens'), ('wall', 'wall s'), ('turns', 'turns'), ('cands', 'submissions')):
    a = [r[field] for r in RUNS if r['ok'] and isinstance(r[field], (int, float))]
    b = [r[field] for r in RUNS if not r['ok'] and isinstance(r[field], (int, float))]
    p, eff, na, nb = mw(a, b)
    print('%-12s fixed %10.1f   not fixed %10.1f   p=%.6f  rank-biserial %+.2f  (n=%d/%d)'
          % (lbl, np.mean(a), np.mean(b), p, eff, na, nb))


# ============================================================ 3. EFFORT VS FAULT DIFFICULTY
hdr('3. EFFORT VS FAULT DIFFICULTY  (difficulty = how many of the 6 runs fixed it)')
print('%-10s %6s %12s %12s %10s %10s %8s'
      % ('fixed n/6', 'faults', 'tokens', 'wall s', 'turns', 'cost $', 'timeout%'))
for k in range(7):
    ts = [t for t in full if SC[t]['tot'] == k]
    if not ts:
        continue
    rs = [r for r in RUNS if (r['circuit'], r['instance']) in set(ts)]
    f = lambda key: np.nanmean([r[key] for r in rs if isinstance(r[key], (int, float))]) if rs else float('nan')
    to = 100 * np.mean([r['timeout'] for r in rs]) if rs else float('nan')
    print('%-10s %6d %12.0f %12.1f %10.2f %10.3f %7.1f%%'
          % ('%d/6' % k, len(ts), f('tok'), f('wall'), f('turns'), f('cost'), to))

sub('3b. correlation between fault difficulty and effort (per fault, averaged over its 6 runs)')
diff, eff = [], collections.defaultdict(list)
for t in full:
    rs = [r for r in RUNS if (r['circuit'], r['instance']) == t]
    diff.append(SC[t]['tot'])
    for field in ('tok', 'wall', 'turns', 'cost', 'cands'):
        v = [r[field] for r in rs if isinstance(r[field], (int, float))]
        eff[field].append(np.mean(v) if v else np.nan)
for field, lbl in (('tok', 'tokens'), ('wall', 'wall s'), ('turns', 'turns'),
                   ('cost', 'cost $'), ('cands', 'submissions')):
    r, p, n = spearman(diff, eff[field])
    print('  difficulty vs %-12s Spearman rho = %+.3f   p = %.5f   (n=%d faults)' % (lbl, r, p, n))
print('\n  Negative rho = the faults that got fixed LESS consumed MORE of that resource.')


# ============================================================ 4. EFFORT BY FAULT TYPE
hdr('4. EFFORT BY FAULT TYPE')
for key, lbl in (('cat', 'fault_category'), ('sub', 'subtlety'), ('nf', 'n_faults'),
                 ('comp', 'composition'), ('fam', 'family')):
    sub('4. by %s' % lbl)
    print('%-20s %6s %7s %12s %12s %9s %9s %9s'
          % ('level', 'runs', 'fixed%', 'tokens', 'wall s', 'turns', 'cost $', 'timeout%'))
    g = collections.defaultdict(list)
    for r in RUNS:
        g[r[key]].append(r)
    for lvl, rs in sorted(g.items(), key=lambda kv: -len(kv[1])):
        f = lambda k2: np.nanmean([r[k2] for r in rs if isinstance(r[k2], (int, float))])
        print('%-20s %6d %6.1f%% %12.0f %12.1f %9.2f %9.3f %8.1f%%'
              % (str(lvl)[:20], len(rs), 100 * np.mean([r['ok'] for r in rs]),
                 f('tok'), f('wall'), f('turns'), f('cost'),
                 100 * np.mean([r['timeout'] for r in rs])))
    if len(g) == 2:
        (l1, r1), (l2, r2) = sorted(g.items(), key=lambda kv: -len(kv[1]))
        for field, flb in (('tok', 'tokens'), ('wall', 'wall s'), ('turns', 'turns')):
            p, e, n1, n2 = mw([r[field] for r in r1], [r[field] for r in r2])
            print('   %s vs %s on %-8s Mann-Whitney p=%.5f  rank-biserial %+.2f' % (l1, l2, flb, p, e))


# ============================================================ 5. EFFORT BY CONDITION x FAULT TYPE
hdr('5. CONDITION x FAULT TYPE  (fixed %, and the effort it took)')
for key, lbl in (('sub', 'subtlety'), ('cat', 'fault_category')):
    sub('5. %s' % lbl)
    lvls = sorted({r[key] for r in RUNS}, key=str)
    print('%-16s %-28s %-28s %-28s' % ('', 'A', 'B', 'C'))
    for lvl in lvls:
        cells = []
        for c in COND:
            rs = [r for r in RUNS if r[key] == lvl and r['cond'] == c]
            if not rs:
                cells.append('-')
                continue
            tok = np.nanmean([r['tok'] for r in rs if isinstance(r['tok'], (int, float))])
            wl = np.nanmean([r['wall'] for r in rs if isinstance(r['wall'], (int, float))])
            cells.append('%5.1f%%  %6.0ftok %5.0fs'
                         % (100 * np.mean([r['ok'] for r in rs]), tok, wl))
        print('%-16s %-28s %-28s %-28s' % (str(lvl)[:16], cells[0], cells[1], cells[2]))


# ============================================================ 6. TIME AND TOKENS
hdr('6. TIME, TOKENS AND THE WALL CLOCK')
sub('6a. timeouts by fault type and condition')
print('%-20s %8s %8s %8s %8s' % ('level', 'A', 'B', 'C', 'all'))
for key in ('sub', 'cat'):
    for lvl in sorted({r[key] for r in RUNS}, key=str):
        row = []
        for c in COND:
            rs = [r for r in RUNS if r[key] == lvl and r['cond'] == c]
            row.append('%5.1f%%' % (100 * np.mean([r['timeout'] for r in rs])) if rs else '  -  ')
        allr = [r for r in RUNS if r[key] == lvl]
        print('%-20s %8s %8s %8s %7.1f%%'
              % (str(lvl)[:20], row[0], row[1], row[2], 100 * np.mean([r['timeout'] for r in allr])))
    print()

sub('6b. did a timeout cost the run? outcome of timed-out vs completed runs')
for c in COND:
    to = [r['ok'] for r in RUNS if r['cond'] == c and r['timeout']]
    no = [r['ok'] for r in RUNS if r['cond'] == c and not r['timeout']]
    if len(to) >= 3:
        tab = [[sum(to), len(to) - sum(to)], [sum(no), len(no) - sum(no)]]
        orr, p = stats.fisher_exact(tab)
        print('  %s  timed out %2d runs, %4.1f%% fixed   |  completed %3d runs, %4.1f%% fixed   Fisher p=%.5f'
              % (c, len(to), 100 * np.mean(to), len(no), 100 * np.mean(no), p))

sub('6c. tokens vs wall time (are they measuring the same thing?)')
for c in COND:
    rs = [r for r in RUNS if r['cond'] == c]
    r_, p, n = spearman([x['tok'] for x in rs], [x['wall'] for x in rs])
    print('  %s  Spearman rho = %+.3f  p = %.3g  (n=%d runs)' % (c, r_, p, n))

sub('6d. token budget pressure: runs above 100k tokens')
for c in COND:
    rs = [r for r in RUNS if r['cond'] == c and isinstance(r['tok'], (int, float))]
    hi = [r for r in rs if r['tok'] > 100000]
    print('  %s  %2d of %3d runs over 100k tokens   %4.1f%% of those were fixed'
          % (c, len(hi), len(rs), 100 * np.mean([r['ok'] for r in hi]) if hi else float('nan')))


# ============================================================ 7. PER CIRCUIT
hdr('7. PER CIRCUIT')
print('%-28s %6s %7s %7s %7s %7s %12s %10s'
      % ('circuit', 'faults', 'A%', 'B%', 'C%', 'all%', 'tokens', 'wall s'))
g = collections.defaultdict(list)
for r in RUNS:
    g[r['circuit']].append(r)
for circ, rs in sorted(g.items(), key=lambda kv: np.mean([r['ok'] for r in kv[1]])):
    cells = [100 * np.mean([r['ok'] for r in rs if r['cond'] == c]) for c in COND]
    print('%-28s %6d %6.1f%% %6.1f%% %6.1f%% %6.1f%% %12.0f %10.1f'
          % (circ[:28], len(rs) // 6, cells[0], cells[1], cells[2],
             100 * np.mean([r['ok'] for r in rs]),
             np.nanmean([r['tok'] for r in rs if isinstance(r['tok'], (int, float))]),
             np.nanmean([r['wall'] for r in rs if isinstance(r['wall'], (int, float))])))

hdr('END', '=')
