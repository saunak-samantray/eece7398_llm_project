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

Which record counts. The PRIMARY score of a run is its FIRST diagnosis: it is written before any
feedback, so it compares conditions fairly. Scoring "any record" instead rewards guess-and-check -
a B/C agent can simulate, guess again and eventually name the right part. Every run also carries
an `any_record` block with the same measures over all records, reported as secondary.

Combined faults. The task schema offered the agent only connectivity|structural|parameter, so an
exact category match can never succeed on a combined fault. Three category measures are kept:
  category_correct   - exact match with the recorded category (strict)
  category_any_part  - exact match, or a combined fault and the stated category is one of its
                       parts' categories (or 'combined')
  category_complete  - (any_record only) the records together name every part's category
Localization likewise: `localization_hit` = any part named, `localization_complete` = every part.

Edit consistency compares the agent's final files with the FAULTY files it started from (the
instance's case folder, the same files task_builder copies into the workspace). Comparing with the
good reference made an exact repair look like no edit at all.
"""
import json,re,sys,argparse,random,collections,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
ROOT=next(d for d in HERE.parents if (d/'dataset-build').is_dir())

# ground, supply rails and SPICE directives are not a localization: naming them is not a
# diagnosis, and leaving them in would score a guess of "0" as a hit
TRIVIAL={'0','gnd','gnda','vss','vdd','vdda','vcc','.param'}
# a params.cir name: param_wFoo / wFoo / lFoo / mFoo -> device Foo (instantiated as XFoo)
PARAM_DEVICE=re.compile(r'(?:param_)?[wlm](.+)$')

def _norm(s): return re.sub(r'[^a-z0-9]','',str(s).lower())

def _parts(inst):
    pat=inst['patch']
    return pat['parts'] if pat.get('kind')=='chain' else [pat]

def _part_names(q):
    """Element and node names one patch part touches."""
    out=set()
    head=re.split(r'[.:\s]',q.get('target',''))[0]
    out.add(head)
    m=PARAM_DEVICE.match(head)
    if m: out.add(m.group(1)); out.add('X'+m.group(1))
    for line in (q.get('old_line',''),q.get('new_line','')):
        toks=line.split()
        if not toks: continue
        out.add(toks[0])                       # the device
        for t in toks[1:5]:                    # its terminals, for connectivity faults
            if '=' in t or t.startswith('sky130'): break
            out.add(t)
    # _norm(o) drops '+' (a SPICE continuation marker, the first token of a continued .param line)
    # and anything else that normalizes to '' - an empty name would match a punctuation-only guess
    return {o for o in out if _norm(o) and not o.startswith('sky130')
            and o.lower() not in TRIVIAL and not o.startswith('.')}

def affected(inst):
    """Element and node names a correct diagnosis may name, from the patch itself.
    A combined fault contributes every part."""
    out=set()
    head=re.split(r'[.:\s]',inst['target'])[0]
    if _norm(head) and head.lower() not in TRIVIAL and not head.startswith('.'): out.add(head)
    m=PARAM_DEVICE.match(head)
    if m: out.add(m.group(1)); out.add('X'+m.group(1))
    for q in _parts(inst): out|=_part_names(q)
    return out

def _equivalent(names):
    """Documented electrically equivalent locations: the complementary half of a matched pair
    is a defensible answer when the fault broke one half of that pair."""
    eq=set()
    for a in names:
        m=re.match(r'(.*?)(\d+)$',a)
        if m: eq.add(f'{m.group(1)}{int(m.group(2))-1}'); eq.add(f'{m.group(1)}{int(m.group(2))+1}')
    return eq

def equivalents(inst): return _equivalent(affected(inst))

def part_categories(inst):
    """The categories a fault is made of: one for a single fault, one per part for a chain."""
    if inst['patch'].get('kind')!='chain': return {inst['category']}
    return {q.get('category') for q in _parts(inst) if q.get('category')} or {inst['category']}

def _parts_hit(sus,inst):
    """Per patch part: did the suspected set name it (exactly or by a documented equivalent)?"""
    hits=[]
    for q in _parts(inst):
        names=_part_names(q)
        ok={_norm(x) for x in names}|{_norm(x) for x in _equivalent(names)}
        hits.append(bool(sus & ok))
    return hits

def score_record(rec,inst,final_diff=None):
    acc={_norm(x) for x in affected(inst)}
    eqv={_norm(x) for x in equivalents(inst)}
    sus={_norm(x) for x in (rec.get('suspected') or [])}
    hit=bool(sus & acc); near=bool(sus & eqv) and not hit
    parts_hit=_parts_hit(sus,inst)
    stated=rec.get('category'); true=inst['category']
    any_part=(stated==true or (true=='combined' and
                               (stated=='combined' or stated in part_categories(inst))))
    s=dict(localization='exact' if hit else 'equivalent' if near else 'miss',
           localization_hit=hit or near,
           localization_complete=bool(parts_hit) and all(parts_hit),
           parts_hit=parts_hit,
           category_stated=stated,category_true=true,
           category_parts=sorted(part_categories(inst)),
           category_correct=stated==true,
           category_any_part=any_part,
           explanation=rec.get('explanation'),intended_edit=rec.get('intended_edit'))
    if final_diff is not None:
        named={_norm(x) for x in (rec.get('suspected') or [])}
        touched={_norm(x) for x in final_diff}
        s['edit_consistent']=bool(named & touched) if named else None
        s['edit_touched']=sorted(final_diff)
    return s

def _cards(text):
    """Logical SPICE cards: '+' continuation lines joined to the card above; comments and blank
    lines dropped."""
    cards=[]
    for raw in text.splitlines():
        s=raw.strip()
        if not s or s.startswith('*'): continue
        if s.startswith('+') and cards: cards[-1]+=' '+s[1:].strip(); continue
        cards.append(s)
    return cards

_ASSIGN=re.compile(r"([A-Za-z_][\w.]*)\s*=\s*('[^']*'|\"[^\"]*\"|\{[^}]*\}|[^\s=]+)")

def _keyed(text):
    """Map each card to a key. A .param card contributes one key per parameter it assigns, so
    several .param lines no longer overwrite each other. Other cards are keyed by their first
    token (repeats numbered, so two '.include' lines do not collide)."""
    out={}; seen=collections.Counter()
    for c in _cards(text):
        tok=c.split()[0]
        if tok.lower()=='.param':
            for name,val in _ASSIGN.findall(c[len(tok):]): out[('param',name)]=val
            continue
        seen[tok]+=1
        out[('card',tok,seen[tok])]=c
    return out

def changed_elements(before_dut,after_dut,before_par,after_par):
    """Which element and parameter names the agent's final netlist actually differs on."""
    out=set()
    for b,a in ((before_dut,after_dut),(before_par,after_par)):
        bk,ak=_keyed(b),_keyed(a)
        for k in set(bk)|set(ak):
            if bk.get(k)==ak.get(k): continue
            name=k[1]; out.add(name)
            if k[0]=='param':
                m=PARAM_DEVICE.match(name)
                if m: out.add(m.group(1)); out.add('X'+m.group(1))
    return out

def _summary(scored,inst,union):
    """Run-level measures over a list of scored records. `union` also scores what the records
    say together (complete localization / category coverage across records)."""
    if not scored:
        # no diagnosis at all: nothing was localized or categorised, so every measure is a miss
        out=dict(localization_hit=False,localization_best='none',localization_complete=False,
                 category_correct=False,category_any_part=False,edit_consistent=None)
        if union: out['category_complete']=False
        return out
    best=('exact' if any(s['localization']=='exact' for s in scored)
          else 'equivalent' if any(s['localization']=='equivalent' for s in scored) else 'miss')
    ec=[s.get('edit_consistent') for s in scored if 'edit_consistent' in s]
    out=dict(localization_hit=any(s['localization_hit'] for s in scored),
             localization_best=best,
             localization_complete=any(s['localization_complete'] for s in scored),
             category_correct=any(s['category_correct'] for s in scored),
             category_any_part=any(s['category_any_part'] for s in scored),
             edit_consistent=(any(bool(x) for x in ec) if ec and any(x is not None for x in ec)
                              else None))
    if union:
        n=len(scored[0]['parts_hit'])
        out['localization_complete']=all(any(s['parts_hit'][i] for s in scored) for i in range(n))
        stated={s['category_stated'] for s in scored}
        out['category_complete']=part_categories(inst)<=stated or inst['category'] in stated
    return out

RELEASE=ROOT/'dataset-release'/'circuits'

def _sha(path):
    """SHA-256 of a file's bytes with CRLF folded to LF, as the dataset hashes were taken on Linux."""
    return hashlib.sha256(Path(path).read_bytes().replace(b'\r\n',b'\n')).hexdigest()

def start_files(inst):
    """The FAULTY dut.spice and params.cir text the agent began from, and where they came from.

    First choice is the instance's case folder - the files task_builder copied into the workspace.
    For the frozen dataset that folder (stage4-faults/instances/<id>/cand-NNN) is gitignored build
    scratch, so it exists only on the build machine. The fallback is dataset-release: each fault
    folder carries exactly one faulty_<file>, the other file is the unchanged reference copy. The
    faulty file is accepted only if its SHA-256 matches the instance record's faulty_sha256
    (hashed with LF line endings, since git on Windows may check files out as CRLF).

    Returns (dut_text, params_text, source); the texts are None when no verified copy exists.
    source is one of: case | release-verified | release-hash-mismatch | missing
    """
    case=Path(inst['case'])
    if not case.is_absolute(): case=ROOT/case
    try: return (case/'dut.spice').read_text(),(case/'params.cir').read_text(),'case'
    except OSError: pass
    rel=RELEASE/inst['circuit_id']; fault=rel/'faults'/inst['name']
    faulty=sorted(fault.glob('faulty_*')) if fault.is_dir() else []
    if len(faulty)!=1: return None,None,'missing'
    pat=inst['patch']
    expect=pat.get('faulty_sha256') or (pat.get('parts') or [{}])[-1].get('faulty_sha256')
    try:
        text=faulty[0].read_text()
        files={'dut.spice':None,'params.cir':None}
        changed=faulty[0].name[len('faulty_'):]
        if changed not in files: return None,None,'missing'
        files[changed]=text
        for k in files:
            if files[k] is None: files[k]=(rel/'reference'/k).read_text()
    except OSError: return None,None,'missing'
    if not expect or _sha(faulty[0])!=expect: return None,None,'release-hash-mismatch'
    return files['dut.spice'],files['params.cir'],'release-verified'

def score_run(row,inst,workspace=None,start=None):
    """`start` is either the folder holding the FAULTY dut.spice and params.cir the agent began
    from, or a (dut_text, params_text) pair of those files."""
    recs=row.get('diagnosis_records') or []
    diff=None
    if workspace and start:
        w=Path(workspace)
        try:
            if isinstance(start,tuple): bd,bp=start
            else: r=Path(start); bd,bp=(r/'dut.spice').read_text(),(r/'params.cir').read_text()
            if bd is not None and bp is not None:
                diff=changed_elements(bd,(w/'dut.spice').read_text(),bp,(w/'params.cir').read_text())
        except OSError: diff=None
    scored=[score_record(x,inst,diff) for x in recs]
    primary=_summary(scored[:1],inst,union=False)
    return dict(instance=row['instance'],circuit=row['circuit'],condition=row['condition'],
                agent=row['agent'],trial=row.get('trial',1),n_diagnoses=len(recs),
                verified_repair=row.get('verified_repair'),
                workspace_found=diff is not None,
                **primary,
                any_record=_summary(scored,inst,union=True),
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
    base=dict(rated=n,total=len(d['items']),observed_agreement=round(po,3),
              expected_agreement=round(pe,3),
              marginals={r:{c:sum(p[j]==c for p in pairs) for c in cats}
                         for j,r in enumerate(('rater_A','rater_B'))})
    if 1-pe<1e-12:
        # chance agreement is already 1, so kappa = 0/0. Reporting 1.0 here would claim perfect
        # chance-corrected agreement that the data cannot show.
        return dict(base,cohens_kappa=None,
                    kappa_undefined_reason='expected agreement is 1 (both raters used a single label)')
    k=(po-pe)/(1-pe)
    return dict(base,cohens_kappa=round(k,3),
                interpretation=('poor' if k<0.2 else 'fair' if k<0.4 else 'moderate'
                                if k<0.6 else 'substantial' if k<0.8 else 'almost perfect'))

def _frac(vals):
    vals=[v for v in vals if v is not None]
    return f'{sum(bool(v) for v in vals)}/{len(vals)}' if vals else 'n/a'

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('cmd',choices=['score','sample','kappa'])
    ap.add_argument('path',nargs='?',default='results.json')
    ap.add_argument('--n',type=int,default=30)
    ap.add_argument('--runs',default='runs',
                    help='folder holding one <circuit>__<instance>__<cond>__<agent>[__tN]/workspace '
                         'per run, relative to this script (default: runs; trial 1: trial1-runs)')
    a=ap.parse_args()
    runs=Path(a.runs)
    if not runs.is_absolute(): runs=HERE/runs
    if a.cmd=='kappa': print(json.dumps(cohens_kappa(a.path),indent=1)); return
    import task_ctx
    res=json.loads(Path(a.path).read_text())
    # every source, so the subtle and three-fault extension rows can be scored too
    index={(i['circuit_id'],i['name']):i for c in res['circuits']
           for i in task_ctx.Circuit(c).instances(source='all')}
    scores=[]; unknown=0; sources=collections.Counter(); ws_found=0
    for row in res['rows']:
        inst=index.get((row['circuit'],row['instance']))
        if not inst: unknown+=1; continue
        trial=row.get('trial',1)
        suffix='' if trial==1 else f'__t{trial}'       # the same tag runner.py uses
        tag=f"{row['circuit']}__{row['instance']}__{row['condition']}__{row['agent']}{suffix}"
        bd,bp,src=start_files(inst); sources[src]+=1
        ws=runs/tag/'workspace'
        ws_found+=(ws/'dut.spice').is_file() and (ws/'params.cir').is_file()
        s=score_run(row,inst,ws,(bd,bp)); s['start_source']=src
        scores.append(s)
    if a.cmd=='sample':
        s=sample_for_rating(scores,a.n); print(f'wrote rating sheet with {len(s)} items'); return
    out=Path(a.path).with_name(Path(a.path).stem+'-diagnosis.json')
    groups=collections.defaultdict(list)
    for s in scores: groups[f"{s['agent']}/{s['condition']}"].append(s)
    summary={}
    for k,v in sorted(groups.items()):
        summary[k]=dict(
            runs=len(v),
            localization=_frac(s['localization_hit'] for s in v),
            localization_complete=_frac(s['localization_complete'] for s in v),
            category=_frac(s['category_correct'] for s in v),
            category_any_part=_frac(s['category_any_part'] for s in v),
            edit_consistency=_frac(s['edit_consistent'] for s in v),
            any_record=dict(
                localization=_frac(s['any_record']['localization_hit'] for s in v),
                localization_complete=_frac(s['any_record']['localization_complete'] for s in v),
                category=_frac(s['any_record']['category_correct'] for s in v),
                category_any_part=_frac(s['any_record']['category_any_part'] for s in v),
                category_complete=_frac(s['any_record']['category_complete'] for s in v),
                edit_consistency=_frac(s['any_record']['edit_consistent'] for s in v)))
    missing=sum(not s['workspace_found'] for s in scores)
    start_ok=sources['case']+sources['release-verified']
    out.write_text(json.dumps(dict(
        note='Primary = first diagnosis per run; any_record = all records (secondary). '
             'edit_consistency counts only runs with both a verified starting netlist and a '
             'final workspace.',
        start_sources=dict(sources),workspaces_found=ws_found,
        diffed=len(scores)-missing,rows_without_instance=unknown,
        summary=summary,scores=scores),indent=1))
    cols=('localization','localization_complete','category','category_any_part','edit_consistency')
    print('PRIMARY (first diagnosis)')
    print(f"{'agent/cond':16s}"+''.join(f'{c:>24s}' for c in cols))
    for k,v in summary.items(): print(f'{k:16s}'+''.join(f'{v[c]:>24s}' for c in cols))
    print('\nSECONDARY (any record)')
    cols2=cols+('category_complete',)
    print(f"{'agent/cond':16s}"+''.join(f'{c:>24s}' for c in cols2))
    for k,v in summary.items():
        print(f'{k:16s}'+''.join(f"{v['any_record'][c]:>24s}" for c in cols2))
    n=len(scores)
    print(f'\nstart files found/verified: {start_ok}/{n}  '+
          ', '.join(f'{k} {v}' for k,v in sorted(sources.items())))
    print(f'workspaces found:           {ws_found}/{n} under {runs}')
    print(f'runs diffed:                {n-missing}/{n}')
    if missing: print(f'{missing} runs could not be diffed: edit consistency is n/a for them.')
    if unknown: print(f'{unknown} rows matched no dataset instance and were skipped.')
    print(f'\nwrote {out}')
if __name__=='__main__': main()
