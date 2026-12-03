#!/usr/bin/env python3
"""Failure analysis (proposal III.D): what happened in runs that did not end in a clean repair.

For EVERY run it measures facts from the files (no judgement):
  part status    per fault part, is the final netlist back on the reference (restored), the same
                 circuit written differently (equivalent: a two-terminal R/C/L with its terminals
                 swapped, or values within 0.01%), still on the faulty version (still faulty), or
                 on something else (changed otherwise)
  other edits    elements the agent changed that are not part of the fault (final vs faulty)
  spec change    specs the faulty circuit failed at nominal (instance record) against the specs the
                 final circuit fails at nominal, and how many of the nine points still fail
  resources      timed out, candidate edits used, simulator calls used

Then it labels the CASES - every unverified run, every 'right fix, wrong reason' run - with the
proposal's failure categories, by the written rules in LABEL_RULES. A run may carry several labels.
Verified runs whose fault is not fully restored are listed as ALTERNATIVE REPAIRS: the proposal
allows any repair that meets the contract, but each one is a candidate for masking.

The labels are evidence, not interpretation. `cases.csv` has an empty `note` column for the
human-checked explanation of each case.

Writes runs.csv, cases.csv and SUMMARY.md into --out. Standard library only.

  python failure_analysis.py trial1-complete-2026-12-01.json --runs trial1-runs
"""
import argparse,collections,json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import diagnosis,diagnosis_tables

LABEL_RULES={
 'budget exhaustion':'timed out, or used 5/5 candidate edits, or used every simulator call',
 'incorrect localization':'no diagnosis record localized the fault',
 'ineffective parameter change':'a parameter part was edited but not restored, and specs the '
                                'faulty circuit failed still fail at nominal',
 'invalid connectivity':'a connectivity part was rewired to neither the faulty nor the reference wiring',
 'partial recovery':'some fault parts restored but not all, or fewer specs fail at nominal than '
                    'in the faulty circuit (including none at nominal but some at other points)',
 'no recovery / made worse':'as many or more specs fail at nominal as in the faulty circuit',
 'visible pass, hidden fail':'passes every visible check, fails a hidden check',
}

def _ws(s): return re.sub(r'\s+',' ',s.strip()).lower()

def _cards(text):
    """device name (lowercase) -> whitespace-normalized card; params -> {name: value}"""
    cards,params={},{}
    for c in diagnosis._cards(text):
        tok=c.split()[0]
        if tok.lower()=='.param':
            for n,v in diagnosis._ASSIGN.findall(c[len(tok):]): params[n.lower()]=v
        else: cards.setdefault(tok.lower(),_ws(c))
    return cards,params

def _params_of(line):
    body=line.strip()
    body=re.sub(r'^(\.param|\+)\s*','',body,flags=re.I)
    return {n.lower():v for n,v in diagnosis._ASSIGN.findall(body)}

def _num_eq(a,b):
    if a is None or b is None: return a==b
    if a.strip()==b.strip(): return True
    try: return abs(float(a)-float(b))<=1e-9*max(abs(float(a)),abs(float(b)),1e-30)
    except ValueError: return False

# A repair is EQUIVALENT (not restored byte-for-byte, but the same circuit) when it differs from
# the reference only by (a) the terminal order of a two-terminal R/C/L, which is electrically
# symmetric, or (b) numeric values within EQUIV_RTOL of the reference value.
EQUIV_RTOL=1e-4
_SUFFIX={'t':1e12,'g':1e9,'meg':1e6,'k':1e3,'m':1e-3,'u':1e-6,'n':1e-9,'p':1e-12,'f':1e-15}

def spice_num(tok):
    """A SPICE number ('3Meg', '5p', '1591550.0', "'5p'") as a float, or None."""
    t=tok.strip().strip("'\"{}").lower()
    m=re.match(r'^([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)(meg|[tgkmunpf])?[a-z]*$',t)
    if not m: return None
    return float(m.group(1))*_SUFFIX.get(m.group(2) or '',1.0)

def _tok_eq(a,b):
    if a==b: return True
    if '=' in a and '=' in b:
        ka,va=a.split('=',1); kb,vb=b.split('=',1)
        return ka==kb and _tok_eq(va,vb)
    x,y=spice_num(a),spice_num(b)
    return x is not None and y is not None and abs(x-y)<=EQUIV_RTOL*max(abs(x),abs(y),1e-30)

def card_equivalent(final,ref):
    """final and ref are whitespace-normalized lowercase cards."""
    if final is None or ref is None: return False
    f,r=final.split(),ref.split()
    if len(f)!=len(r) or f[0]!=r[0]: return False
    if all(_tok_eq(a,b) for a,b in zip(f,r)): return True
    if r[0][0] in 'rcl' and len(r)>=3:                    # two-terminal passive: n1 n2 swappable
        g=[f[0],f[2],f[1]]+f[3:]
        return all(_tok_eq(a,b) for a,b in zip(g,r))
    return False

def part_status(q,ref,fau,fin):
    """restored | equivalent | still faulty | changed otherwise, for one patch part. ref/fau/fin
    are the (cards, params) of the reference, faulty and final netlists (both files merged)."""
    old,new=q.get('old_line',''),q.get('new_line','')
    head=re.split(r'[.:\s]',q.get('target',''))[0].lower()
    po,pn=_params_of(old),_params_of(new)
    if head and (head in po or head in pn):                     # a parameter assignment
        rv,fv,xv=ref[1].get(head),fau[1].get(head),fin[1].get(head)
        if _num_eq(xv,rv): return 'restored'
        if _num_eq(xv,fv): return 'still faulty'
        if xv is not None and rv is not None and _tok_eq(xv,rv): return 'equivalent'
        return 'changed otherwise'
    toks=(old.split() or new.split())
    dev=toks[0].lower() if toks else head
    rc,fc,xc=ref[0].get(dev),fau[0].get(dev),fin[0].get(dev)
    if xc==rc: return 'restored'
    if xc==fc: return 'still faulty'
    if card_equivalent(xc,rc): return 'equivalent'
    return 'changed otherwise'

FIXED=('restored','equivalent')

def merged(dut,par):
    a,b=_cards(dut),_cards(par)
    return ({**b[0],**a[0]},{**a[1],**b[1]})

def failing(detail,point=None):
    if point is not None: return sorted(detail.get(point) or [])
    return sorted({m for v in detail.values() for m in (v or [])})

def analyse(row,inst,circ,joined,runs_dir):
    trial=row.get('trial',1); suffix='' if trial==1 else f'__t{trial}'
    ws=runs_dir/f"{row['circuit']}__{row['instance']}__{row['condition']}__{row['agent']}{suffix}"/'workspace'
    fd,fp,src=diagnosis.start_files(inst)
    try:
        xd,xp=(ws/'dut.spice').read_text(),(ws/'params.cir').read_text()
        rd,rp=(circ.ref/'dut.spice').read_text(),(circ.ref/'params.cir').read_text()
    except OSError: xd=None
    out=dict(circuit=row['circuit'],instance=row['instance'],condition=row['condition'],
             trial=trial,fault_category=row.get('fault_category'),difficulty=row.get('difficulty'),
             verified=bool(row.get('verified_repair')),visible_pass=bool(row.get('visible_pass')),
             hidden_pass=bool(row.get('hidden_pass')),cell=joined['cell'],
             localized_any=bool(joined['localization_any']))
    am=row.get('agent_meta') or {}
    out.update(timed_out=bool(am.get('timed_out')),edits=row.get('edits'),
               sim_calls=row.get('sim_calls'),sim_budget=row.get('budget_max'))
    vd=row.get('visible_detail') or {}
    fail0=sorted(inst.get('failing_specs') or [])
    failn=failing(vd,circ.nominal)
    out.update(faulty_failing_nominal=' '.join(fail0),final_failing_nominal=' '.join(failn),
               final_failing_any_point=' '.join(failing(vd)),
               failing_points=f"{sum(bool(v) for v in vd.values())}/{len(vd)}")
    if fd is None or xd is None:
        out.update(part_status='unknown (files missing)',other_edits='',all_restored=None)
        return out,None
    ref,fau,fin=merged(rd,rp),merged(fd,fp),merged(xd,xp)
    parts=diagnosis._parts(inst)
    st=[part_status(q,ref,fau,fin) for q in parts]
    fault_names={diagnosis._norm(x) for x in diagnosis.affected(inst)}
    other=sorted(e for e in diagnosis.changed_elements(fd,xd,fp,xp)
                 if diagnosis._norm(e) not in fault_names)
    out.update(part_status='; '.join(f"{(q.get('category') or inst['category'])}:{s}"
                                    for q,s in zip(parts,st)),
               other_edits=' '.join(other),all_restored=all(s in FIXED for s in st))
    return out,(parts,st,fail0,failn)

def labels(r,ev,inst):
    L=[]
    if r['timed_out'] or (r['edits'] or 0)>=5 or (r['sim_budget'] and (r['sim_calls'] or 0)>=r['sim_budget']):
        L.append('budget exhaustion')
    if not r['localized_any']: L.append('incorrect localization')
    if r['visible_pass'] and not r['hidden_pass']: L.append('visible pass, hidden fail')
    if ev is None: return L
    parts,st,fail0,failn=ev
    cats=[(q.get('category') or inst['category']) for q in parts]
    if any(c=='parameter' and s=='changed otherwise' for c,s in zip(cats,st)) and set(failn)&set(fail0):
        L.append('ineffective parameter change')
    if any(c=='connectivity' and s=='changed otherwise' for c,s in zip(cats,st)):
        L.append('invalid connectivity')
    if not r['verified']:
        some=any(s in FIXED for s in st) and not all(s in FIXED for s in st)
        if some or len(failn)<len(fail0): L.append('partial recovery')
        else: L.append('no recovery / made worse')
    return L

def main():
    ap=argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('results')
    ap.add_argument('--diagnosis',help='default: <results>-diagnosis.json')
    ap.add_argument('--runs',default='runs',help='run folders, relative to this script (trial 1: trial1-runs)')
    ap.add_argument('--out',default='failure-analysis')
    a=ap.parse_args()
    rp=Path(a.results); dp=Path(a.diagnosis) if a.diagnosis else rp.with_name(rp.stem+'-diagnosis.json')
    runs_dir=Path(a.runs); runs_dir=runs_dir if runs_dir.is_absolute() else HERE/runs_dir
    out=Path(a.out); out=out if out.is_absolute() else HERE/out
    out.mkdir(parents=True,exist_ok=True)
    results=json.loads(rp.read_text()); scores=json.loads(dp.read_text())
    import task_ctx
    circs={c:task_ctx.Circuit(c) for c in results['circuits']}
    index={(i['circuit_id'],i['name']):i for c in circs.values() for i in c.instances(source='all')}
    joined,_=diagnosis_tables.join(results,scores,index)
    jby={(j['circuit'],j['instance'],j['condition'],j['trial']):j for j in joined}

    rows=[]; cases=[]; alt=[]
    for row in results['rows']:
        k=(row['circuit'],row['instance'],row['condition'],row.get('trial',1))
        inst=index.get((row['circuit'],row['instance'])); j=jby.get(k)
        if inst is None or j is None: continue
        r,ev=analyse(row,inst,circs[row['circuit']],j,runs_dir)
        is_case=(not r['verified']) or r['cell']=='right fix, wrong reason'
        r['labels']='; '.join(labels(r,ev,inst)) if is_case else ''
        r['alternative_repair']=bool(r['verified'] and r['all_restored'] is False)
        rows.append(r)
        if is_case: cases.append({**r,'note':''})
        if r['alternative_repair']: alt.append(r)

    diagnosis_tables.write_csv(out/'runs.csv',rows)
    diagnosis_tables.write_csv(out/'cases.csv',cases)
    count=collections.Counter((r['condition'],l) for r in cases for l in r['labels'].split('; ') if l)
    conds=sorted({r['condition'] for r in rows})
    lab_rows=[dict(label=l,rule=LABEL_RULES[l],**{c:count[(c,l)] for c in conds}) for l in LABEL_RULES]
    cols=['circuit','instance','condition','verified','cell','labels','part_status','other_edits',
          'faulty_failing_nominal','final_failing_nominal','failing_points','timed_out','edits','sim_calls']
    acols=['circuit','instance','condition','part_status','other_edits']
    unk=sum(r['all_restored'] is None for r in rows)
    doc=[f'# Failure analysis: {rp.name}\n',
         f'{len(rows)} runs analysed; {len(cases)} cases (unverified, or right fix with wrong reason); '
         f'{len(alt)} alternative repairs; {unk} runs could not be diffed.\n',
         '\n## Labels per condition (cases only; a case may carry several)\n',
         diagnosis_tables.md(lab_rows,['label']+conds+['rule']),
         '\n## Cases\n',diagnosis_tables.md(cases,cols),
         '\n## Alternative repairs (verified, fault not restored or equivalent)\n',
         diagnosis_tables.md(alt,acols)]
    (out/'SUMMARY.md').write_text(''.join(doc),encoding='utf-8')

    print(f'{len(rows)} runs analysed, {unk} not diffable; {len(cases)} cases, {len(alt)} alternative repairs\n')
    for r in cases:
        print(f"  {r['condition']} {r['circuit']}/{r['instance']}  [{r['labels']}]")
        print(f"      parts: {r['part_status']}   other edits: {r['other_edits'] or '-'}")
        print(f"      failing at nominal: faulty [{r['faulty_failing_nominal']}] -> final "
              f"[{r['final_failing_nominal']}]  points failing {r['failing_points']}  "
              f"timed_out={r['timed_out']} edits={r['edits']} sims={r['sim_calls']}")
    if alt:
        print('\nalternative repairs:')
        for r in alt: print(f"  {r['condition']} {r['circuit']}/{r['instance']}  parts: {r['part_status']}  other: {r['other_edits'] or '-'}")
    print(f'\nwrote {out}')
if __name__=='__main__': main()
