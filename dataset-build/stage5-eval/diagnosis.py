#!/usr/bin/env python3
"""Diagnosis scoring (proposal III.C).

A circuit can pass for the wrong reason - by retuning another component to mask the real fault.
Before each candidate edit the agent writes one JSON object to diagnosis.jsonl:
    {"suspected":[...], "category":"...", "explanation":"...", "intended_edit":"..."}

This module scores those records. It does NOT affect repair grading.

  1 localization accuracy   - suspected elements/nodes against the fault's affected set,
                              also accepting documented electrically equivalent locations
  2 category accuracy       - stated category against the injected category
  3 diagnosis-edit consistency - did the netlist actually change where the agent said it would
  4 explanation validity    - correct / partial / incorrect. This one is a HUMAN judgement.
                              `sample_for_rating` produces the stratified sample; two raters
                              fill it in; `cohens_kappa` reports their agreement. Nothing here
                              invents a rating.
"""
import json,re,sys,argparse,random,collections
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

def _norm(s): return re.sub(r'[^a-z0-9]','',str(s).lower())

def affected(inst):
    """Element and node names a correct diagnosis may name, from the patch itself."""
    out=set(); tgt=inst['target']
    head=re.split(r'[.:\s]',tgt)[0]
    out.add(head)
    # a params.cir fault names a parameter; map param_wFoo / wFoo back to element Foo
    m=re.match(r'(?:param_)?[wlm](.+)$',head)
    if m: out.add(m.group(1)); out.add('X'+m.group(1))
    # devices and nodes on the changed line(s); a combined fault contributes every part
    pat=inst['patch']
    parts=pat['parts'] if pat.get('kind')=='chain' else [pat]
    for q in parts: out.add(re.split(r'[.:\s]',q.get('target',''))[0])
    lines=[x for q in parts for x in (q.get('old_line',''),q.get('new_line',''))]
    for line in lines:
        toks=line.split()
        if not toks: continue
        out.add(toks[0])                       # the device
        for t in toks[1:5]:                    # its terminals, for connectivity faults
            if '=' in t or t.startswith('sky130'): break
            out.add(t)
    # ground, supply rails and SPICE directives are not a localization: naming them is not a
    # diagnosis, and leaving them in would score a guess of "0" as a hit
    trivial={'0','gnd','gnda','vss','vdd','vdda','vcc','.param'}
    return {o for o in out if o and not o.startswith('sky130')
            and o.lower() not in trivial and not o.startswith('.')}

def equivalents(inst):
    """Documented electrically equivalent locations: the complementary half of a matched pair
    is a defensible answer when the fault broke one half of that pair."""
    eq=set()
    for a in affected(inst):
        m=re.match(r'(.*?)(\d+)$',a)
        if m: eq.add(f'{m.group(1)}{int(m.group(2))-1}'); eq.add(f'{m.group(1)}{int(m.group(2))+1}')
    return eq

def score_record(rec,inst,final_diff=None):
    acc={_norm(x) for x in affected(inst)}
    eqv={_norm(x) for x in equivalents(inst)}
    sus={_norm(x) for x in (rec.get('suspected') or [])}
    hit=bool(sus & acc); near=bool(sus & eqv) and not hit
    s=dict(localization='exact' if hit else 'equivalent' if near else 'miss',
           localization_hit=hit or near,
           category_stated=rec.get('category'),category_true=inst['category'],
           category_correct=rec.get('category')==inst['category'],
           explanation=rec.get('explanation'),intended_edit=rec.get('intended_edit'))
    if final_diff is not None:
        named={_norm(x) for x in (rec.get('suspected') or [])}
        touched={_norm(x) for x in final_diff}
        s['edit_consistent']=bool(named & touched) if named else None
        s['edit_touched']=sorted(final_diff)
    return s

def changed_elements(before_dut,after_dut,before_par,after_par):
    """Which element names the agent's final netlist actually differs on."""
    out=set()
    for b,a in ((before_dut,after_dut),(before_par,after_par)):
        bl={l.split()[0]:l for l in b.splitlines() if l.strip() and not l.startswith('*')}
        al={l.split()[0]:l for l in a.splitlines() if l.strip() and not l.startswith('*')}
        for k in set(bl)|set(al):
            if bl.get(k)!=al.get(k):
                out.add(k)
                m=re.match(r'(?:\.param\s+)?(?:param_)?[wlm](.+)$',k)
                if m: out.add(m.group(1))
    return out

def score_run(row,inst,workspace=None,reference=None):
    recs=row.get('diagnosis_records') or []
    diff=None
    if workspace and reference:
        w,r=Path(workspace),Path(reference)
        try:
            diff=changed_elements((r/'dut.spice').read_text(),(w/'dut.spice').read_text(),
                                  (r/'params.cir').read_text(),(w/'params.cir').read_text())
        except OSError: diff=None
    scored=[score_record(x,inst,diff) for x in recs]
    return dict(instance=row['instance'],circuit=row['circuit'],condition=row['condition'],
                agent=row['agent'],n_diagnoses=len(recs),
                localization_hit=any(s['localization_hit'] for s in scored),
                localization_best=('exact' if any(s['localization']=='exact' for s in scored)
                                   else 'equivalent' if any(s['localization']=='equivalent' for s in scored)
                                   else 'miss' if scored else 'none'),
                category_correct=any(s['category_correct'] for s in scored),
                edit_consistent=(any(s.get('edit_consistent') for s in scored)
                                 if diff is not None else None),
                records=scored)

def sample_for_rating(scores,n=30,seed=7,out='explanation-rating-sheet.json'):
    """Stratified by condition, so raters see A/B/C evenly. Ratings are left blank on purpose."""
    rng=random.Random(seed)
    by=collections.defaultdict(list)
    for s in scores:
        for r in s['records']:
            if r.get('explanation'): by[s['condition']].append(dict(
                instance=s['instance'],circuit=s['circuit'],condition=s['condition'],
                agent=s['agent'],explanation=r['explanation'],intended_edit=r['intended_edit'],
                rater_A='',rater_B=''))
    per=max(1,n//max(1,len(by))); sheet=[]
    for c,v in sorted(by.items()): sheet+=rng.sample(v,min(per,len(v)))
    Path(out).write_text(json.dumps(dict(
        instructions='Each rater independently sets rater_A / rater_B to correct | partial | incorrect. '
                     'Do not confer. Then run: python3 diagnosis.py kappa '+out,
        scale=['correct','partial','incorrect'],items=sheet),indent=1))
    return sheet

def cohens_kappa(sheet_path):
    d=json.loads(Path(sheet_path).read_text())
    pairs=[(i['rater_A'],i['rater_B']) for i in d['items'] if i.get('rater_A') and i.get('rater_B')]
    if not pairs: return dict(error='no completed ratings yet',rated=0,total=len(d['items']))
    cats=sorted({x for p in pairs for x in p}); n=len(pairs)
    po=sum(a==b for a,b in pairs)/n
    pe=sum((sum(a==c for a,_ in pairs)/n)*(sum(b==c for _,b in pairs)/n) for c in cats)
    k=(po-pe)/(1-pe) if pe<1 else 1.0
    return dict(rated=n,total=len(d['items']),observed_agreement=round(po,3),
                expected_agreement=round(pe,3),cohens_kappa=round(k,3),
                interpretation=('poor' if k<0.2 else 'fair' if k<0.4 else 'moderate'
                                if k<0.6 else 'substantial' if k<0.8 else 'almost perfect'))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('cmd',choices=['score','sample','kappa'])
    ap.add_argument('path',nargs='?',default='results.json')
    ap.add_argument('--n',type=int,default=30)
    a=ap.parse_args()
    if a.cmd=='kappa': print(json.dumps(cohens_kappa(a.path),indent=1)); return
    import task_ctx
    res=json.loads(Path(a.path).read_text())
    index={(i['circuit_id'],i['name']):i for c in res['circuits']
           for i in task_ctx.Circuit(c).instances()}
    scores=[]
    for row in res['rows']:
        inst=index.get((row['circuit'],row['instance']))
        if not inst: continue
        tag=f"{row['circuit']}__{row['instance']}__{row['condition']}__{row['agent']}"
        scores.append(score_run(row,inst,HERE/'runs'/tag/'workspace',
                                task_ctx.Circuit(row['circuit']).ref))
    if a.cmd=='sample':
        s=sample_for_rating(scores,a.n); print(f'wrote rating sheet with {len(s)} items'); return
    out=Path(a.path).with_name(Path(a.path).stem+'-diagnosis.json')
    agg=collections.defaultdict(lambda:[0,0,0,0])
    for s in scores:
        c=agg[(s['agent'],s['condition'])]
        c[0]+=s['localization_hit']; c[1]+=s['category_correct']
        c[2]+=bool(s['edit_consistent']); c[3]+=1
    out.write_text(json.dumps(dict(scores=scores,summary={f'{k[0]}/{k[1]}':dict(
        localization=f'{v[0]}/{v[3]}',category=f'{v[1]}/{v[3]}',
        edit_consistency=f'{v[2]}/{v[3]}') for k,v in sorted(agg.items())}),indent=1))
    print(f"{'agent/cond':22s} {'localization':>13s} {'category':>10s} {'edit-consistent':>16s}")
    for k,v in sorted(agg.items()):
        print(f"{k[0]+'/'+k[1]:22s} {str(v[0])+'/'+str(v[3]):>13s} "
              f"{str(v[1])+'/'+str(v[3]):>10s} {str(v[2])+'/'+str(v[3]):>16s}")
    print(f'\nwrote {out}')
if __name__=='__main__': main()
