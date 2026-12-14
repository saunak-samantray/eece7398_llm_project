#!/usr/bin/env python3
"""Measure what a task actually costs, before fixing a budget (proposal III.B).

The proposal says the time budget is "calibrated through development-set pilots and fixed
before held-out evaluation". This turns completed development runs into that calibration:
per-task time, tokens, cost and edits, and then what a candidate cap would have cut off.

Run the pilots with a deliberately GENEROUS cap so the measurement is not truncated by the
thing it is meant to inform, then pick the cap from this table.

usage: python3 budget.py results.json [--cap-s 600] [--cap-tok 20000]
"""
import json,sys,argparse,statistics as st
from pathlib import Path

def rows_of(res):
    return [r for r in res['rows'] if r.get('agent')=='claude' or r.get('agent')=='claude_code']

def pick(rows,key):
    """Pull a numeric field from agent_meta, tolerating older result files that predate it."""
    v=[(r.get('agent_meta') or {}).get(key) for r in rows]
    return [x for x in v if isinstance(x,(int,float)) and not isinstance(x,bool)]

def secs(rows):
    """Wall time per task: runner's own measurement, else the agent's, else nothing."""
    out=[]
    for r in rows:
        v=r.get('wall_seconds')
        if not isinstance(v,(int,float)): v=(r.get('agent_meta') or {}).get('wall_s')
        if isinstance(v,(int,float)): out.append(v)
    return out

def quant(v):
    if not v: return None
    v=sorted(v)
    q=lambda p: v[min(len(v)-1,int(round(p*(len(v)-1))))]
    return dict(n=len(v),min=round(v[0],2),median=round(st.median(v),2),
                p90=round(q(0.90),2),max=round(v[-1],2))

def table(res,cap_s=None,cap_tok=None):
    rows=rows_of(res)
    if not rows: return {'error':'no real agent runs in this file - stub agents cost nothing to measure'}
    out={'tasks':len(rows),'by_condition':{}}
    for c in sorted({r['condition'] for r in rows}):
        s=[r for r in rows if r['condition']==c]
        solved=[r for r in s if r['verified_repair']]
        out['by_condition'][c]=dict(
            tasks=len(s),verified=len(solved),
            seconds=quant(secs(s)),
            seconds_when_solved=quant(secs(solved)),
            tokens=quant(pick(s,'tokens_total')),
            tokens_when_solved=quant(pick(solved,'tokens_total')),
            cost_usd=quant(pick(s,'cost_usd')),
            turns=quant(pick(s,'turns')),
            sim_calls=quant([r.get('sim_calls') for r in s if isinstance(r.get('sim_calls'),int)]),
            timed_out=sum(1 for r in s if (r.get('agent_meta') or {}).get('timed_out')
                          or 'timed out' in str(r.get('agent_error') or '').lower()))
    if cap_s or cap_tok:
        cut=[]
        for r in rows:
            t=(r.get('wall_seconds') if isinstance(r.get('wall_seconds'),(int,float))
               else (r.get('agent_meta') or {}).get('wall_s'))
            tok=(r.get('agent_meta') or {}).get('tokens_total')
            why=[]
            if cap_s and isinstance(t,(int,float)) and t>cap_s: why.append(f'time {t:.0f}s>{cap_s}s')
            if cap_tok and isinstance(tok,(int,float)) and tok>cap_tok: why.append(f'tokens {tok}>{cap_tok}')
            if why: cut.append(dict(instance=r['instance'],condition=r['condition'],
                                    verified=r.get('verified_repair'),reason=', '.join(why)))
        out['proposed_cap']=dict(seconds=cap_s,tokens=cap_tok,would_cut=len(cut),
                                 would_cut_a_SOLVED_task=sum(1 for x in cut if x['verified']),
                                 detail=cut)
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('results',nargs='?',default='results.json')
    ap.add_argument('--cap-s',type=float,default=None)
    ap.add_argument('--cap-tok',type=int,default=None)
    a=ap.parse_args()
    f=Path(a.results)
    if not f.exists(): print(f'no such results file: {f}'); return 1
    res=json.loads(f.read_text())
    t=table(res,a.cap_s,a.cap_tok)
    if 'error' in t: print(t['error']); return 1
    print(f"measured over {t['tasks']} real agent tasks\n")
    hdr=f"{'cond':5s} {'tasks':>6s} {'solved':>7s} {'median s':>9s} {'p90 s':>8s} {'median tok':>11s} {'p90 tok':>9s} {'median $':>9s} {'timeouts':>9s}"
    print(hdr); print('-'*len(hdr))
    for c,v in t['by_condition'].items():
        f=lambda d,k: '-' if not d else f"{d[k]:g}"
        print(f"{c:5s} {v['tasks']:6d} {v['verified']:7d} {f(v['seconds'],'median'):>9s} "
              f"{f(v['seconds'],'p90'):>8s} {f(v['tokens'],'median'):>11s} {f(v['tokens'],'p90'):>9s} "
              f"{f(v['cost_usd'],'median'):>9s} {v['timed_out']:9d}")
    if 'proposed_cap' in t:
        pc=t['proposed_cap']
        print(f"\nproposed cap {pc['seconds']}s / {pc['tokens']} tokens:")
        print(f"  would cut {pc['would_cut']} of {t['tasks']} tasks")
        print(f"  of those, {pc['would_cut_a_SOLVED_task']} were tasks the agent actually SOLVED"
              f"{'  <-- cap is too tight' if pc['would_cut_a_SOLVED_task'] else ''}")
        for x in pc['detail'][:10]: print(f"    {x['condition']} {x['instance'][:34]:35s} {x['reason']}")
    out=Path(a.results).with_name(Path(a.results).stem+'-budget.json')
    out.write_text(json.dumps(t,indent=1)); print(f"\nwrote {out}")
if __name__=='__main__': sys.exit(main() or 0)
