#!/usr/bin/env python3
"""Diagnosis breakdowns and the right-fix / wrong-reason cross-tab (proposal III.C, III.D).

Reads a results file and the scores `diagnosis.py score` wrote for it, and writes, into --out:

  breakdown_overall.csv, breakdown_<dimension>.csv
      per condition and per value of fault_category / generation_method / difficulty / circuit:
      verified repair, localization, complete localization, category (strict and any-part) and
      edit consistency - each as k/n, first diagnosis and any record side by side
  crosstab.csv       per condition: verified repair x valid diagnosis, four cells, tasks named
  runs.csv           one line per run with every flag used above
  leak_split.csv     localization on tasks whose faulty netlist carries a '* removed X' comment
                     against tasks without one
  SUMMARY.md         all of the above as markdown tables

A diagnosis is VALID when the first diagnosis localized the fault AND the final edits touched
what it named. A run with no diagnosis is not valid. Explanation validity is a human judgement
and stays blank until the two raters finish; nothing here invents it.

Standard library only. Changes nothing outside --out.

  python diagnosis_tables.py trial1-complete-2026-12-01.json
"""
import argparse,collections,csv,json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import diagnosis

DIMENSIONS=('fault_category','generation_method','difficulty','circuit')
CELLS=('right fix, right reason','right fix, wrong reason',
       'wrong fix, right reason','wrong fix, wrong reason')
# (column, field in the primary score, field in any_record)
MEASURES=(('localization','localization_hit','localization_hit'),
          ('localization_complete','localization_complete','localization_complete'),
          ('category','category_correct','category_correct'),
          ('category_any_part','category_any_part','category_any_part'),
          ('edit_consistency','edit_consistent','edit_consistent'))
REMOVED=re.compile(r'^\*\s*removed\b',re.I|re.M)

def frac(vals):
    vals=[v for v in vals if v is not None]
    return f'{sum(bool(v) for v in vals)}/{len(vals)}' if vals else 'n/a'

def key(d): return (d['circuit'],d['instance'],d['condition'],d['agent'],d.get('trial',1))

def removed_cue(inst):
    """True if the faulty netlist the agent started from names a deleted part in a comment.
    None if no verified starting netlist exists."""
    dut,par,_=diagnosis.start_files(inst)
    if dut is None: return None
    return bool(REMOVED.search(dut) or REMOVED.search(par or ''))

def join(results,scores,index):
    by={key(s):s for s in scores['scores']}
    runs=[]; unmatched=0
    for row in results['rows']:
        s=by.get(key(row))
        if s is None: unmatched+=1; continue
        inst=index.get((row['circuit'],row['instance']))
        valid=bool(s['localization_hit'] and s['edit_consistent'] is True)
        verified=bool(row.get('verified_repair'))
        cell=CELLS[(0 if valid else 1) if verified else (2 if valid else 3)]
        r=dict(circuit=row['circuit'],instance=row['instance'],condition=row['condition'],
               agent=row['agent'],trial=row.get('trial',1),
               fault_category=row.get('fault_category'),generation_method=row.get('generation_method'),
               difficulty=row.get('difficulty'),verified=verified,diagnosis_valid=valid,cell=cell,
               n_diagnoses=s['n_diagnoses'],removed_cue=removed_cue(inst) if inst else None,
               explanation_validity='')
        for col,p,a in MEASURES:
            r[col]=s[p]; r[col+'_any']=s['any_record'][a]
        r['category_complete_any']=s['any_record'].get('category_complete')
        runs.append(r)
    return runs,unmatched

def breakdown(runs,dim=None):
    groups=collections.defaultdict(list)
    for r in runs: groups[(r[dim] if dim else 'all',r['condition'])].append(r)
    out=[]
    for (val,cond),v in sorted(groups.items(),key=lambda x:(str(x[0][0]),x[0][1])):
        line={dim or 'group':val,'condition':cond,'runs':len(v),
              'verified':frac(r['verified'] for r in v)}
        for col,_,_ in MEASURES:
            line[col]=frac(r[col] for r in v); line[col+'_any']=frac(r[col+'_any'] for r in v)
        line['category_complete_any']=frac(r['category_complete_any'] for r in v)
        out.append(line)
    return out

def crosstab(runs):
    out=[]
    for cond in sorted({r['condition'] for r in runs}):
        v=[r for r in runs if r['condition']==cond]
        for c in CELLS:
            hit=[r for r in v if r['cell']==c]
            out.append(dict(condition=cond,cell=c,count=f'{len(hit)}/{len(v)}',
                            tasks='; '.join(f"{r['circuit']}/{r['instance']}" for r in hit)
                                  if c!=CELLS[0] else ''))
    return out

def leak_split(runs):
    out=[]
    for cond in sorted({r['condition'] for r in runs}):
        for cue,label in ((True,'removed comment'),(False,'no comment'),(None,'unknown')):
            v=[r for r in runs if r['condition']==cond and r['removed_cue'] is cue]
            if not v and cue is None: continue
            out.append(dict(condition=cond,netlist=label,runs=len(v),
                            verified=frac(r['verified'] for r in v),
                            localization=frac(r['localization'] for r in v),
                            localization_any=frac(r['localization_any'] for r in v)))
    return out

def write_csv(path,rows):
    if not rows: path.write_text(''); return
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def md(rows,cols=None):
    if not rows: return '_none_\n'
    cols=cols or list(rows[0])
    s='| '+' | '.join(cols)+' |\n|'+'---|'*len(cols)+'\n'
    for r in rows: s+='| '+' | '.join(str(r.get(c,'')) for c in cols)+' |\n'
    return s

def main():
    ap=argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('results',help='results file, e.g. trial1-complete-2026-12-01.json')
    ap.add_argument('--diagnosis',help='scores from diagnosis.py score (default: <results>-diagnosis.json)')
    ap.add_argument('--out',default='diagnosis-tables',help='output folder, relative to this script')
    a=ap.parse_args()
    rp=Path(a.results)
    dp=Path(a.diagnosis) if a.diagnosis else rp.with_name(rp.stem+'-diagnosis.json')
    out=Path(a.out)
    if not out.is_absolute(): out=HERE/out
    out.mkdir(parents=True,exist_ok=True)
    results=json.loads(rp.read_text()); scores=json.loads(dp.read_text())
    import task_ctx
    index={(i['circuit_id'],i['name']):i for c in results['circuits']
           for i in task_ctx.Circuit(c).instances(source='all')}
    runs,unmatched=join(results,scores,index)

    write_csv(out/'runs.csv',runs)
    tables={'overall':breakdown(runs)}
    for d in DIMENSIONS: tables[d]=breakdown(runs,d)
    for name,rows in tables.items(): write_csv(out/f'breakdown_{name}.csv',rows)
    ct=crosstab(runs); write_csv(out/'crosstab.csv',ct)
    ls=leak_split(runs); write_csv(out/'leak_split.csv',ls)

    short=['condition','runs','verified','localization','localization_any',
           'localization_complete','localization_complete_any','category','category_any_part',
           'edit_consistency','edit_consistency_any']
    cue_tasks=len({(r['circuit'],r['instance']) for r in runs if r['removed_cue']})
    tasks=len({(r['circuit'],r['instance']) for r in runs})
    doc=[f'# Diagnosis tables: {rp.name}\n',
         f'{len(runs)} runs joined ({unmatched} unmatched). First diagnosis is primary; '
         '`_any` columns score all records. Every cell is k/n.\n',
         'A diagnosis is **valid** when the first diagnosis localized the fault and the final '
         'edits touched what it named. Explanation validity is pending the two raters.\n',
         '## Overall\n',md(tables['overall'],short)]
    for d in DIMENSIONS:
        doc+=[f'\n## By {d.replace("_"," ")}\n',md(tables[d],[d]+short)]
    doc+=['\n## Verified repair x valid diagnosis\n',md(ct),
          f'\n## Localization with and without a `* removed` comment\n',
          f'{cue_tasks} of {tasks} tasks start from a netlist with such a comment.\n\n',md(ls)]
    (out/'SUMMARY.md').write_text(''.join(doc),encoding='utf-8')

    print(f'{len(runs)} runs joined, {unmatched} unmatched; '
          f'{cue_tasks}/{tasks} tasks carry a removed-part comment')
    print('\nverified repair x valid diagnosis')
    for r in ct: print(f"  {r['condition']}  {r['cell']:26s} {r['count']:>7s}  {r['tasks']}")
    print('\nlocalization (first diagnosis) by removed-part comment')
    for r in ls: print(f"  {r['condition']}  {r['netlist']:16s} {r['localization']:>7s}")
    print(f'\nwrote {out}')
if __name__=='__main__': main()
