#!/usr/bin/env python3
"""Fail if a document states a dataset number that the manifest contradicts.

This project has already shipped two documents whose numbers had drifted from reality: the
top-level README described the state before any work was done, and the analysis quoted an
overall yield while the per-method yield it promised was not recorded anywhere. A prose
deliverable cannot be generated wholesale, but it can be checked.

usage: python3 check_docs.py          # exits 1 if any document disagrees with the manifest
"""
import json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
MAN=json.loads((ROOT/'dataset-build/stage4-faults/DATASET-MANIFEST.json').read_text())
T=MAN['totals']

def facts():
    f={'circuits':T['circuits'],'instances':T['instances']}
    f.update({f'split_{k}':v for k,v in T['by_split'].items()})
    f.update({f'cat_{k}':v for k,v in T['by_category'].items()})
    f.update({f'meth_{k}':v for k,v in T['by_method'].items()})
    f.update({f'diff_{k}':v for k,v in T['by_difficulty'].items()})
    for m,v in (T.get('acceptance_by_method') or {}).items():
        f[f'accept_{m}_retained']=v['retained']; f[f'accept_{m}_candidates']=v['candidates']
    f['candidates']=sum(v['candidates'] for v in (T.get('acceptance_by_method') or {}).values())
    return f

# Each rule: a regex with one numeric group, and the fact it must equal.
RULES=[
 (r'(\d+)\s+circuits?,\s*\*?\*?(\d+)\s*(?:verified\s+)?fault instances','circuits','instances'),
 (r'\*\*(\d+)\s+(?:verified\s+)?fault instances\*\*',None,'instances'),
 (r'(\d+)\s+candidates generated','candidates',None),
 (r'(\d+)\s+structural','cat_structural',None),
 (r'(\d+)\s+parameter','cat_parameter',None),
 (r'(\d+)\s+connectivity','cat_connectivity',None),
]

def check(path):
    txt=Path(path).read_text(); f=facts(); bad=[]
    for pat,k1,k2 in RULES:
        for m in re.finditer(pat,txt):
            for i,key in enumerate((k1,k2)):
                if not key: continue
                try: got=int(m.group(i+1))
                except (IndexError,ValueError): continue
                if got!=f.get(key):
                    line=txt[:m.start()].count('\n')+1
                    bad.append(f'{Path(path).name}:{line}: says {key}={got}, manifest says {f.get(key)}'
                               f'   [{m.group(0)[:60]}]')
    return bad

def main():
    docs=[ROOT/'README.md',
          ROOT/'dataset-build/stage4-faults/DATASET-ANALYSIS.md',
          HERE/'AUDIT-REPORT.md']
    allbad=[]
    print('manifest facts:',json.dumps(facts()))
    print()
    for d in docs:
        if not d.exists(): print(f'  {d.name:24s} MISSING'); continue
        bad=check(d); allbad+=bad
        print(f'  {d.name:24s} {"OK" if not bad else str(len(bad))+" disagreement(s)"}')
    if allbad:
        print()
        for b in allbad: print('  '+b)
    return 1 if allbad else 0
if __name__=='__main__': sys.exit(main())
