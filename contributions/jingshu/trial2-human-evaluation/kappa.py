"""Coordinator only. Score locked independent returns against their issued packets."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
from prepare import EVIDENCE, FIELDS, sha

LABELS=('correct','partial','incorrect')

def read(path,role):
    rows={}
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=list(FIELDS):
            raise ValueError(f'{role}: unexpected CSV header')
        for row in reader:
            k=row['item_id']
            if None in row or None in row.values() or row['packet']!=role or not re.fullmatch(r'E-[A-F0-9]{16}',k or '') or k in rows:
                raise ValueError(f'{role}: wrong role, malformed row or repeated ID')
            rows[k]=row
    return rows

def agreement(m):
    n=sum(map(sum,m))
    if n==0: return None,None,None,'no doubly classifiable items'
    diag=sum(m[i][i] for i in range(len(m)))
    chance=sum(a*b for a,b in zip(map(sum,m),map(sum,zip(*m))))
    if chance==n*n: return diag/n,1.0,None,'expected agreement equals one'
    return diag/n,chance/(n*n),(diag*n-chance)/(n*n-chance),None

def score(issued,first,second):
    originals=[]
    returns=[]
    for role,path in (('R1',first),('R2',second)):
        original=read(issued/(role+'.csv'),role)
        received=read(path,role)
        if original.keys()!=received.keys(): raise ValueError(role+': omitted or extra IDs')
        for k,r in received.items():
            o=original[k]
            if o['rating'] or o['rationale'] or any(o[f]!=r[f] for f in EVIDENCE):
                raise ValueError(role+': baseline not blank or evidence changed')
            value=r['rating'].strip().lower()
            if value not in (*LABELS,'unratable','') or (value and not r['rationale'].strip()):
                raise ValueError(role+': invalid label or absent rationale')
            r['rating']=value or 'pending'
        originals.append(original)
        returns.append(received)
    if originals[0].keys()!=originals[1].keys() or any(
        any(originals[0][k][f]!=originals[1][k][f] for f in EVIDENCE) for k in originals[0]):
        raise ValueError('Raters did not receive the same items and evidence.')
    key=json.loads((issued/'private-key.json').read_text())
    issued_ids=[r['item_id'] for r in key if r['disposition']=='issue']
    if len(key)!=57 or len(issued_ids)!=len(originals[0]) or set(issued_ids)!=set(originals[0]):
        raise ValueError('Issued items differ from the locked selection key.')
    m=[[0]*3 for _ in LABELS]
    reasons=Counter()
    counts=[Counter(),Counter()]
    for k in originals[0]:
        a,b=(r[k]['rating'] for r in returns)
        counts[0][a]+=1; counts[1][b]+=1
        if a in LABELS and b in LABELS: m[LABELS.index(a)][LABELS.index(b)]+=1
        else: reasons['pending' if 'pending' in (a,b) else 'unratable']+=1
    po,pe,kappa,reason=agreement(m)
    n=sum(map(sum,m))
    return dict(status='interim' if reasons['pending'] else 'locked-input analysis',
                assigned=len(originals[0]),paired=n,excluded_pairs_with_pending=reasons['pending'],
                other_excluded_pairs_with_unratable=reasons['unratable'],rater_counts=counts,
                labels=LABELS,matrix_R1_by_R2=m,paired_row_marginals=list(map(sum,m)),
                paired_column_marginals=list(map(sum,zip(*m))),observed=po,expected=pe,
                unweighted_kappa=kappa,undefined_reason=reason,
                input_sha256={n:sha(p.read_bytes()) for n,p in [('issued_R1',issued/'R1.csv'),
                ('issued_R2',issued/'R2.csv'),('returned_R1',first),('returned_R2',second)]})

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('issued_directory',type=Path)
    p.add_argument('locked_R1',type=Path); p.add_argument('locked_R2',type=Path)
    p.add_argument('new_output',type=Path)
    args=p.parse_args()
    result=score(args.issued_directory,args.locked_R1,args.locked_R2)
    with args.new_output.open('x',encoding='utf-8') as f:
        json.dump(result,f,indent=2,allow_nan=False); f.write('\n')
