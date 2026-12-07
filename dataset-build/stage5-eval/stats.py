#!/usr/bin/env python3
"""Paired tests and design-level uncertainty for a results file (proposal III.D).

  rates.csv    per measure and condition: k/n, Wilson 95% interval (tasks treated as independent)
               and a cluster-bootstrap 95% interval over circuits (the design-level interval)
  paired.csv   per measure and condition pair, paired by task: both / left only / right only /
               neither, left-minus-right difference in percentage points with a cluster-bootstrap
               interval, and the exact McNemar p-value on the discordant tasks
  cost.csv     per cost metric and pair: median of each side, median paired difference
               (left - right) and its cluster-bootstrap interval; runs with a missing value are
               dropped from that metric's pairs and the n is reported
  SUMMARY.md   all of the above as markdown

Measures: verified repair (primary), visible-only pass, and - if the diagnosis scores exist -
localization by the first diagnosis. Cost: agent wall time, tokens, recorded USD.

Pairs are matched on (circuit, instance, trial), so the same command works on several trials or on
the extension runs. Conditions are taken from the data. Deterministic: --seed (default 7).
Standard library only.

  python stats.py trial1-complete-2026-12-01.json
"""
import argparse,collections,itertools,json,math,random,statistics,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import diagnosis_tables

Z=1.959963984540054

def wilson(k,n):
    if n==0: return (None,None)
    p=k/n; d=1+Z*Z/n
    c=(p+Z*Z/(2*n))/d; h=Z*math.sqrt(p*(1-p)/n+Z*Z/(4*n*n))/d
    return (max(0.0,c-h),min(1.0,c+h))

def mcnemar_exact(b,c):
    """Two-sided exact McNemar: binomial test of b against n=b+c at p=1/2."""
    n=b+c
    if n==0: return 1.0
    tail=sum(math.comb(n,i) for i in range(min(b,c)+1))/2**n
    return min(1.0,2*tail)

def pct(vals,q):
    s=sorted(vals); return s[min(len(s)-1,max(0,int(round(q*(len(s)-1)))))]

def interval(vals):
    vals=[v for v in vals if v is not None]
    return (pct(vals,0.025),pct(vals,0.975)) if vals else (None,None)

def r3(x): return None if x is None else round(x,4)

def load(results,scores,drop_recovered=False):
    """task key -> condition -> dict of values

    A row carrying infra_error is dropped: the run did not produce a measurement. One case is
    not that simple. Three trial-2 runs were cut off by the account's usage limit AFTER the
    agent had already submitted a candidate; reconcile_truncated.py recovered the grade from
    the checkpoint, with the candidate checksum verified, and deliberately left infra_error,
    truncated and the original status intact so that nothing about the interruption is hidden.
    Those rows hold a real grade and a real interruption at once.

    Dropping them shrinks the denominator of the condition they fall in. Keeping them counts a
    run that still had budget left - 2 of 5 candidates and 6 of 30 turns on the one measured -
    as if it had finished, which understates that condition. The truncation was not spread
    evenly across conditions, so it is not noise, and the choice moves the number: on the
    111-run interim, condition B reads 31/37 = 0.838 keeping them and 30/34 = 0.882 dropping
    them, while A and C do not move at all.

    The team chose on 7 December 2026 to KEEP them as the primary analysis, because those
    agents still had budget left, so counting them understates condition B, and an error that
    understates your own effect is easier to defend than one that shrinks a denominator. That
    is the default here. --drop-recovered gives the sensitivity arm, which must still be
    reported beside it.
    """
    loc={}
    if scores:
        for s in scores['scores']:
            loc[(s['circuit'],s['instance'],s['condition'],s.get('trial',1))]=bool(s['localization_hit'])
    data=collections.defaultdict(dict)
    for r in results['rows']:
        if r.get('infra_error') and (drop_recovered
                                     or type(r.get('verified_repair')) is not bool): continue
        t=(r['circuit'],r['instance'],r.get('trial',1)); am=r.get('agent_meta') or {}
        data[t][r['condition']]=dict(
            verified=bool(r.get('verified_repair')),visible=bool(r.get('visible_pass')),
            localization=loc.get((*t[:2],r['condition'],t[2])),
            wall_s=r.get('wall_seconds'),tokens=am.get('tokens_total'),usd=am.get('cost_usd'))
    return data

def main():
    ap=argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('results')
    ap.add_argument('--diagnosis',help='default: <results>-diagnosis.json if it exists')
    ap.add_argument('--out',default='stats')
    ap.add_argument('--reps',type=int,default=10000)
    ap.add_argument('--seed',type=int,default=7)
    ap.add_argument('--drop-recovered',action='store_true',
                    help='drop interrupted runs even when their grade was recovered from a '
                         'verified checkpoint (the sensitivity arm; the default keeps them, '
                         'which is the primary analysis the team chose on 7 December 2026)')
    a=ap.parse_args()
    rp=Path(a.results); dp=Path(a.diagnosis) if a.diagnosis else rp.with_name(rp.stem+'-diagnosis.json')
    out=Path(a.out); out=out if out.is_absolute() else HERE/out
    out.mkdir(parents=True,exist_ok=True)
    results=json.loads(rp.read_text()); scores=json.loads(dp.read_text()) if dp.exists() else None
    data=load(results,scores,drop_recovered=a.drop_recovered)
    conds=sorted({c for v in data.values() for c in v})
    circuits=sorted({t[0] for t in data})
    by_circ=collections.defaultdict(list)
    for t in data: by_circ[t[0]].append(t)
    measures=[('verified repair','verified'),('visible-only pass','visible')]
    if scores: measures.append(('localization (first diagnosis)','localization'))
    costs=[('agent wall time (s)','wall_s'),('tokens','tokens'),('recorded USD','usd')]
    pairs=list(itertools.combinations(conds,2))
    rng=random.Random(a.seed)
    samples=[[rng.choice(circuits) for _ in circuits] for _ in range(a.reps)]

    # per circuit, per (measure, condition): (k, n); per (measure, pair): (sum diff, n)
    def cell(t,c,f):
        v=data[t].get(c); return None if v is None else v[f]
    rate_rows=[]; pair_rows=[]; cost_rows=[]
    for label,f in measures:
        for c in conds:
            pc={ci:[cell(t,c,f) for t in by_circ[ci]] for ci in circuits}
            pc={ci:[x for x in v if x is not None] for ci,v in pc.items()}
            k=sum(sum(v) for v in pc.values()); n=sum(len(v) for v in pc.values())
            boot=[]
            for s in samples:
                kk=sum(sum(pc[ci]) for ci in s); nn=sum(len(pc[ci]) for ci in s)
                boot.append(kk/nn if nn else None)
            lo,hi=wilson(k,n); blo,bhi=interval(boot)
            rate_rows.append(dict(measure=label,condition=c,k=k,n=n,rate=r3(k/n if n else None),
                                  wilson_lo=r3(lo),wilson_hi=r3(hi),boot_lo=r3(blo),boot_hi=r3(bhi)))
        for x,y in pairs:
            pc={}
            cnt=collections.Counter()
            for ci in circuits:
                d=[]
                for t in by_circ[ci]:
                    u,v=cell(t,x,f),cell(t,y,f)
                    if u is None or v is None: continue
                    cnt[(u,v)]+=1; d.append(int(u)-int(v))
                pc[ci]=d
            n=sum(cnt.values()); b,cc=cnt[(True,False)],cnt[(False,True)]
            boot=[]
            for s in samples:
                dd=[z for ci in s for z in pc[ci]]
                boot.append(100*sum(dd)/len(dd) if dd else None)
            blo,bhi=interval(boot)
            pair_rows.append(dict(measure=label,pair=f'{x}/{y}',n_pairs=n,both=cnt[(True,True)],
                                  left_only=b,right_only=cc,neither=cnt[(False,False)],
                                  diff_pp=r3(100*(b-cc)/n if n else None),boot_lo=r3(blo),
                                  boot_hi=r3(bhi),mcnemar_p=r3(mcnemar_exact(b,cc))))
    for label,f in costs:
        for x,y in pairs:
            pc={}; L=[]; R=[]
            for ci in circuits:
                d=[]
                for t in by_circ[ci]:
                    u,v=cell(t,x,f),cell(t,y,f)
                    if u is None or v is None: continue
                    L.append(u); R.append(v); d.append(u-v)
                pc[ci]=d
            alld=[z for v in pc.values() for z in v]
            boot=[]
            for s in samples:
                dd=[z for ci in s for z in pc[ci]]
                boot.append(statistics.median(dd) if dd else None)
            blo,bhi=interval(boot)
            cost_rows.append(dict(metric=label,pair=f'{x}/{y}',n_pairs=len(alld),
                                  median_left=r3(statistics.median(L)) if L else None,
                                  median_right=r3(statistics.median(R)) if R else None,
                                  median_diff=r3(statistics.median(alld)) if alld else None,
                                  boot_lo=r3(blo),boot_hi=r3(bhi)))

    for name,rows in (('rates',rate_rows),('paired',pair_rows),('cost',cost_rows)):
        diagnosis_tables.write_csv(out/f'{name}.csv',rows)
    note=(f'{len(data)} task-trials, conditions {", ".join(conds)}, {len(circuits)} circuits. '
          f'Cluster bootstrap: {a.reps} resamples of whole circuits, seed {a.seed}, percentile 95% '
          f'interval. With {len(circuits)} circuits these intervals are rough; Wilson intervals '
          'treat tasks as independent and are narrower than the design supports. McNemar is exact, '
          'two-sided, on discordant tasks only; with few discordant tasks it cannot detect a '
          'difference, and a large p is absence of evidence, not evidence of equivalence. '
          + ('ARM: SENSITIVITY (--drop-recovered). Interrupted runs are dropped even where a '
             'grade was recovered from a verified checkpoint. The primary analysis keeps them.'
             if a.drop_recovered else
             'ARM: PRIMARY. Interrupted runs whose grade was recovered from a verified '
             'checkpoint are kept, the choice made on 7 December 2026. Re-run with '
             '--drop-recovered for the sensitivity arm.') + '\n')
    doc=[f'# Statistics: {rp.name}\n',note,'\n## Rates\n',diagnosis_tables.md(rate_rows),
         '\n## Paired comparisons (left minus right)\n',diagnosis_tables.md(pair_rows),
         '\n## Cost, paired by task (left minus right)\n',diagnosis_tables.md(cost_rows)]
    (out/'SUMMARY.md').write_text(''.join(doc),encoding='utf-8')

    print(note)
    for r in rate_rows:
        print(f"  {r['measure']:32s} {r['condition']}  {r['k']}/{r['n']}  "
              f"wilson [{r['wilson_lo']}, {r['wilson_hi']}]  bootstrap [{r['boot_lo']}, {r['boot_hi']}]")
    print()
    for r in pair_rows:
        print(f"  {r['measure']:32s} {r['pair']}  discordant {r['left_only']}:{r['right_only']}  "
              f"diff {r['diff_pp']} pp [{r['boot_lo']}, {r['boot_hi']}]  McNemar p={r['mcnemar_p']}")
    print()
    for r in cost_rows:
        print(f"  {r['metric']:32s} {r['pair']}  n={r['n_pairs']}  medians {r['median_left']} vs "
              f"{r['median_right']}  paired median diff {r['median_diff']} [{r['boot_lo']}, {r['boot_hi']}]")
    print(f'\nwrote {out}')
if __name__=='__main__': main()
