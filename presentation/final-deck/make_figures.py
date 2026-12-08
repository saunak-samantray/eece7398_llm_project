#!/usr/bin/env python3
"""Generate the deck's two figures from the committed analysis, so a slide cannot
drift from the numbers. Writes _fig-rates.svg and _fig-circuits.svg into project/slides/.

    python3 make_figures.py

Reads ../../dataset-build/stage5-eval/analysis-228/rates.csv (and paired.csv) and
trial2-complete-228.json. Standard library only.
"""
import csv, json, collections
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL = HERE.parent.parent / 'dataset-build' / 'stage5-eval'
OUT = HERE / 'project' / 'slides'

INK, SOFT, ACCENT, LIGHT, WARN = '#14202E', '#4A5568', '#216C88', '#7FB4C8', '#B35A2E'
PAPER2, RULE = '#ECEEE8', '#D3D8D2'
MONO = "'JetBrains Mono','Courier New',monospace"
SANS = "'Public Sans',Verdana,sans-serif"

NAME = {'A': 'A — no simulator', 'B': 'B — raw values', 'C': 'C — pass/fail table'}

SHORT = {'lb_opamp_33_7': 'opamp 33_7', 'lb_opamp_47_9': 'opamp 47_9',
         'lb_opamp_8_7': 'opamp 8_7', 'lb_opamp_43_9': 'opamp 43_9',
         'lb_opamp_1_1': 'opamp 1_1', 'filter_F2_tow_thomas': 'F2 Tow-Thomas',
         'filter_F1_sallen_key_lp4': 'F1 Sallen-Key', 'bias_B1_beta_multiplier': 'B1 bias',
         'ref_R1_bandgap': 'R1 bandgap', 'fan_smc': 'SMC fan'}


def rates():
    rows = [r for r in csv.DictReader(open(EVAL / 'analysis-228' / 'rates.csv'))
            if r['measure'] == 'verified repair']
    assert len(rows) == 3, rows
    W, H = 1664, 560
    L, R = 430, W - 150                       # plot area
    x = lambda v: L + (v - 0.40) / 0.60 * (R - L)   # axis runs 0.40 to 1.00
    s = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" '
         f'font-family="{SANS}" role="img" aria-label="Verified repair rate by condition, '
         f'with 95 percent cluster bootstrap intervals">']
    for g in (0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):          # gridlines + axis labels
        s.append(f'<line x1="{x(g):.1f}" y1="70" x2="{x(g):.1f}" y2="430" '
                 f'stroke="{RULE}" stroke-width="2"/>')
        s.append(f'<text x="{x(g):.1f}" y="472" fill="{SOFT}" font-size="25" '
                 f'font-family="{MONO}" text-anchor="middle">{g:.1f}</text>')
    for i, r in enumerate(rows):
        y = 128 + i * 120
        lo, hi, rate = float(r['boot_lo']), float(r['boot_hi']), float(r['rate'])
        k, n = r['k'], r['n']
        s.append(f'<text x="{L-28}" y="{y+10}" fill="{INK}" font-size="30" '
                 f'font-weight="600" text-anchor="end">{NAME[r["condition"]]}</text>')
        s.append(f'<line x1="{x(lo):.1f}" y1="{y}" x2="{x(hi):.1f}" y2="{y}" '
                 f'stroke="{LIGHT}" stroke-width="12" stroke-linecap="round"/>')
        for e in (lo, hi):                                   # interval caps
            s.append(f'<line x1="{x(e):.1f}" y1="{y-17}" x2="{x(e):.1f}" y2="{y+17}" '
                     f'stroke="{LIGHT}" stroke-width="5"/>')
        s.append(f'<circle cx="{x(rate):.1f}" cy="{y}" r="15" fill="{ACCENT}"/>')
        s.append(f'<text x="{R+22}" y="{y+10}" fill="{INK}" font-size="29" '
                 f'font-family="{MONO}" font-weight="700">{rate:.3f}</text>')
        s.append(f'<text x="{R+22}" y="{y+40}" fill="{SOFT}" font-size="23" '
                 f'font-family="{MONO}">{k}/{n}</text>')
    s.append(f'<text x="{(L+R)/2:.0f}" y="528" fill="{SOFT}" font-size="26" '
             f'text-anchor="middle">verified repair rate — dot is the rate, bar is the '
             f'95% cluster bootstrap interval over circuits</text>')
    s.append('</svg>')
    (OUT / '_fig-rates.svg').write_text('\n'.join(s))
    return rows


def circuits():
    d = json.loads((EVAL / 'trial2-complete-228.json').read_text())
    t = collections.defaultdict(dict)
    for r in d['rows']:
        t[(r['circuit'], r['instance'])][r['condition']] = r
    per = collections.defaultdict(collections.Counter)
    for (c, _), v in t.items():
        for cond in 'ABC':
            r = v.get(cond)
            if not r or r.get('verified_repair') is None:
                continue
            per[c][cond + 'n'] += 1
            per[c][cond] += bool(r['verified_repair'])
    order = sorted(per, key=lambda c: (all(per[c][k] == per[c][k + 'n'] for k in 'ABC'),
                                       sum(per[c][k] for k in "ABC") / max(1, sum(per[c][k + "n"] for k in "ABC"))))
    W, H = 1664, 600
    top, bot = 50, 470
    slot = W / len(order)
    bw = 26
    col = {'A': '#9AA7B4', 'B': LIGHT, 'C': ACCENT}
    s = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" '
         f'font-family="{SANS}" role="img" aria-label="Verified repair rate per circuit, '
         f'conditions A, B and C side by side">']
    for g in (0.0, 0.5, 1.0):
        y = bot - g * (bot - top)
        s.append(f'<line x1="0" y1="{y:.1f}" x2="{W}" y2="{y:.1f}" stroke="{RULE}" stroke-width="2"/>')
        s.append(f'<text x="6" y="{y-10:.1f}" fill="{SOFT}" font-size="22" font-family="{MONO}">{g:.1f}</text>')
    for i, c in enumerate(order):
        p = per[c]
        cx = slot * (i + 0.5)
        ceiling = all(p[k] == p[k + 'n'] for k in 'ABC')
        for j, cond in enumerate('ABC'):
            v = p[cond] / p[cond + 'n'] if p[cond + 'n'] else 0
            h = v * (bot - top)
            bx = cx + (j - 1) * (bw + 7) - bw / 2
            s.append(f'<rect x="{bx:.1f}" y="{bot-h:.1f}" width="{bw}" height="{h:.1f}" '
                     f'rx="4" fill="{col[cond]}" opacity="{0.45 if ceiling else 1}"/>')
        label = SHORT.get(c, c)
        s.append(f'<text x="{cx:.0f}" y="{bot+34:.0f}" fill="{INK if not ceiling else SOFT}" '
                 f'font-size="21" text-anchor="middle">{label}</text>')
        if ceiling:
            s.append(f'<text x="{cx:.0f}" y="{bot+62:.0f}" fill="{WARN}" font-size="19" '
                     f'font-family="{MONO}" text-anchor="middle">ceiling</text>')
    lx = 10
    for cond in 'ABC':
        s.append(f'<rect x="{lx}" y="{H-36}" width="26" height="18" rx="4" fill="{col[cond]}"/>')
        s.append(f'<text x="{lx+36}" y="{H-21}" fill="{SOFT}" font-size="24">{NAME[cond]}</text>')
        lx += 330
    s.append(f'<text x="{W-10}" y="{H-21}" fill="{SOFT}" font-size="22" text-anchor="end">'
             f'faded = every condition solves every task</text>')
    s.append('</svg>')
    (OUT / '_fig-circuits.svg').write_text('\n'.join(s))
    return order, per


if __name__ == '__main__':
    r = rates()
    order, per = circuits()
    print(f'wrote {OUT/"_fig-rates.svg"}')
    print(f'wrote {OUT/"_fig-circuits.svg"}')
    print('rates:', {x['condition']: f"{x['k']}/{x['n']}" for x in r})
    print('circuits, worst first:', order)
