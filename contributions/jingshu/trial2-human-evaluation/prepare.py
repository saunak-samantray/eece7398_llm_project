"""Coordinator only. Select from signed-off Trial 2 summaries, then issue blinded packets."""
import argparse
import csv
import hashlib
import json
import os
import secrets
from pathlib import Path

SAMPLE_HASH = '62c57c8004f8df897f3db153d15dcc3910aa30efbda1f77f7fd3e73478a1ef03'
SEED = 'eece7398-trial2-human-validity-v1'
EVIDENCE = ('reference_change','public_symptoms','suspected','stated_category','explanation','intended_edit')
FIELDS = ('packet','item_id',*EVIDENCE,'rating','rationale')
MISSING = {'missing_run','not_attempted','no_diagnosis','blank_first_explanation','unrecoverable_first_record'}
KEY = ('circuit','instance','condition','agent','trial')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding='utf-8'))

def save(path, value):
    with path.open('x', encoding='utf-8') as f:
        json.dump(value, f, indent=2, ensure_ascii=False)
        f.write('\n')

def select(sample_file, sources, dest):
    if sha(sample_file.read_bytes()) != SAMPLE_HASH:
        raise ValueError('Sampling frame hash differs from the preregistered version.')
    sample = load(sample_file)['sample']
    frame = {(c,n,k,'claude',1) for c,names in sample.items() for n in names for k in 'ABC'}
    if len(frame)!=228:
        raise ValueError('Expected 76 task triples.')
    lookup = {}
    hashes = {}
    for path in sources:
        batch = load(path)
        archive = json.loads(Path(str(path)+'.schedule.json').read_text())
        actual = [tuple(r[f] for f in KEY) for r in batch['rows']]
        planned = [tuple(r[f] for f in KEY) for r in archive]
        if set(planned)!=set(actual) or len(planned)!=len(set(planned)) or len(actual)!=len(set(actual)):
            raise ValueError('Summary must match its unique archived schedule: '+str(path))
        for key, row in zip(actual, batch['rows']):
            if key not in frame or key in lookup:
                raise ValueError('Unexpected or duplicate run key: '+repr(key))
            lookup[key] = row
        for source in (path,Path(str(path)+'.schedule.json')):
            hashes[str(source.resolve())]=sha(source.read_bytes())
    if lookup.keys()!=frame:
        raise ValueError(f'Incomplete signed-off frame ({len(lookup)}/228). Do not draw or replace cases.')
    review = []
    for circuit, names in sorted(sample.items()):
        ranked = sorted(names, key=lambda n:(sha(f'{SEED}|{circuit}|{n}'.encode()),n))
        for name in ranked[:2]:
            for cond in 'ABC':
                row = lookup[circuit,name,cond,'claude',1]
                review.append(dict(circuit=circuit,instance=name,condition=cond,
                                   status=row['status'],verified_repair=row.get('verified_repair'),
                                   diagnosis_errors=row.get('diagnosis_errors'),disposition='',source_ref='',
                                   **dict.fromkeys(EVIDENCE,'')))
    dest.mkdir(parents=True,exist_ok=False,mode=0o700)
    save(dest/'review.json',review)
    save(dest/'sources.json',dict(seed=SEED,sample_sha256=SAMPLE_HASH,sha256=hashes,
                                  slots=[[r['circuit'],r['instance'],r['condition']] for r in review]))
    print(f'{len(review)} slots. Complete review.json in private before issuing packets.')

def issue(review_file, dest):
    review=load(review_file)
    ids=set()
    pairs={}
    seen=set()
    key=[]
    public=[]
    for r in review:
        cid,name,cond=(r[k] for k in KEY[:3])
        slot=(cid,name,cond)
        if slot in seen or cond not in ('A','B','C'):
            raise ValueError('Invalid or duplicate slot')
        seen.add(slot)
        pairs.setdefault((cid,name),set()).add(cond)
        disposition=r['disposition']
        if disposition not in MISSING|{'issue'} or not r['source_ref'].strip():
            raise ValueError('Each slot needs a final disposition and private evidence pointer.')
        item=''
        if disposition=='issue':
            if not all(isinstance(r[k],str) for k in EVIDENCE) or not all(r[k].strip() for k in ('explanation','reference_change','public_symptoms')):
                raise ValueError('Supply evidence or an explicit evidence-unavailable note.')
            item='E-'+secrets.token_hex(8).upper()
            if item in ids:
                raise ValueError('ID collision')
            ids.add(item)
            public.append(dict(item_id=item, **{k:r[k] for k in EVIDENCE}))
        key.append(dict(item_id=item,**{k:r[k] for k in ('circuit','instance','condition','status','verified_repair','disposition','source_ref')}))
    frozen=load(review_file.with_name('sources.json'))
    if frozen['sample_sha256']!=SAMPLE_HASH or set(map(tuple,frozen['slots']))!=seen:
        raise ValueError('Worksheet slots differ from the frozen selection.')
    if len(seen)!=57 or any(c!=set('ABC') for c in pairs.values()):
        raise ValueError('Expected 19 complete task triples, including exclusions.')
    dest.mkdir(mode=0o700,parents=True,exist_ok=False)
    save(dest/'private-key.json',key)
    for role in ('R1','R2'):
        ordered=public.copy()
        secrets.SystemRandom().shuffle(ordered)
        with (dest/(role+'.csv')).open('x',encoding='utf-8',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=FIELDS)
            writer.writeheader()
            for row in ordered:
                writer.writerow(dict(packet=role,**row,rating='',rationale=''))
    print(f'{len(seen)} selected, {len(public)} issued per rater. Retain the private key.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    cmds=p.add_subparsers(dest='cmd',required=True)
    a=cmds.add_parser('select')
    a.add_argument('sample',type=Path); a.add_argument('new_directory',type=Path)
    a.add_argument('summaries',type=Path,nargs='+')
    b=cmds.add_parser('issue')
    b.add_argument('review_file',type=Path); b.add_argument('new_directory',type=Path)
    args=p.parse_args()
    os.umask(0o077)
    if args.cmd=='select': select(args.sample,args.summaries,args.new_directory)
    else: issue(args.review_file,args.new_directory)
