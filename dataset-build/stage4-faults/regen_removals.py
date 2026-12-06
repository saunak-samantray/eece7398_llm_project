#!/usr/bin/env python3
"""Rebuild every instance whose netlist carried `* removed X` so it deletes the line instead.

Why: the marker named the fault outright. An agent could repair those instances by proofreading
rather than by reasoning about the circuit. patches.make_deletion anchors a deletion on its
neighbouring line, so the faulty netlist simply does not contain the device.

The circuit is ELECTRICALLY IDENTICAL either way - ngspice ignores a comment exactly as it
ignores an absent line - so every metric must come back unchanged. This script checks that
rather than assuming it, and refuses to rewrite an instance whose numbers moved.

What changes in the record: old_line/new_line, faulty_sha256, and the case files the harness
copies. What must not change: the failing specs, the nominal metrics, the grid.

usage: regen_removals.py [--apply] [--workers N]
"""
import sys,json,glob,shutil,collections,time,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
ROOT=next(d for d in HERE.parents if (d/'dataset-build').is_dir())
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent))
import fault_ops as F
from patches import make_deletion, make_chain, apply_any, apply, sha, PatchError
from generate import Ctx, nominal, nominal_key
from expand import write_json

MARK='* removed'

def is_marked(p):
    return p['new_line'].lstrip().startswith(MARK)

def parts_of(p):
    return p['parts'] if p.get('kind')=='chain' else [p]

def rebuild(ctx,inst):
    """Return a new patch with every marker edit turned into a real deletion, or None."""
    fname=inst.get('target_file','dut.spice')
    base=(ctx.dut if fname=='dut.spice' else ctx.params)
    out=[]; text=base
    for q in parts_of(inst['patch']):
        if is_marked(q):
            line=q['old_line']
            if text.count(line)!=1: raise PatchError('line to delete not unique in the running text')
            np=make_deletion(text.encode(),line.encode(),seed=q.get('seed',0),target=q['target'])
        else:
            np=F.remake(text,q)
        out.append(np); text=apply(text.encode(),np).decode()
    if len(out)==1: return out[0]
    return make_chain(out,target=inst['patch'].get('target',' + '.join(p['target'] for p in out)))

def dead_marker(inst):
    """How THIS instance's cohort records a corner that does not simulate.

    characterize.py writes ['<no data>'] and expand.py's confirm() writes None. The two are not
    interchangeable: ['<no data>'] is truthy and None is not, so picking the wrong one changes
    conditions_failing and makes the summary check refuse to write all 55 instances."""
    for v in ((inst.get('grid') or {}).get('conditions') or {}).values():
        if not v.get('simulates'): return v.get('failing')
    return None

def verify(ctx,inst,newpatch,workdir):
    fname=inst.get('target_file','dut.spice')
    base=(ctx.dut if fname=='dut.spice' else ctx.params)
    faulty=apply_any(base.encode(),newpatch)
    txt=faulty.decode()
    if MARK in txt: return dict(ok=False,why='marker still present')
    rev=apply_any(faulty,newpatch,reverse=True)
    if sha(rev)!=sha(base.encode()): return dict(ok=False,why='reversal is not byte-identical')
    want_d=txt if fname=='dut.spice' else ctx.dut
    want_p=txt if fname=='params.cir' else ctx.params
    dp,pp=workdir/'dut.spice',workdir/'params.cir'
    res=workdir/'eval'/'result.json'
    # RESUME. A nine-point grid on the slow circuits takes most of an hour, so a run that is
    # interrupted must not start from nothing. An earlier result is reused only when the netlist
    # that produced it is byte-identical to the one we are about to write and the grid is
    # complete - otherwise it describes a different circuit, or half of one.
    cached=None
    if res.exists() and dp.exists() and pp.exists() \
       and dp.read_text()==want_d and pp.read_text()==want_p:
        try:
            j=json.loads(res.read_text())
            # A timed-out point says how loaded the machine was, not what the circuit does.
            # fan_smc's uncompensated-amplifier candidates need ~250 s alone and blow past the
            # 600 s per-point cap under 20-way contention, which once made a perfectly good
            # rebuild look like 'does not simulate'. Never bank a timeout - always retry it.
            cond=j.get('conditions',{})
            stale=any((v or {}).get('reason')=='timeout' for v in cond.values())
            if len(cond)==9 and not stale: cached=j
        except (ValueError,OSError): cached=None
    if cached is None:
        if workdir.exists(): shutil.rmtree(workdir)
        workdir.mkdir(parents=True)
        dp.write_text(want_d); pp.write_text(want_p)
        r=ctx.evaluate(dp,pp,workdir/'eval',quick=False)
    else:
        r=cached
    if not r['simulation_ok']: return dict(ok=False,why='does not simulate after rebuild')
    n=nominal(r); fails=ctx.check(n.get('metrics',{}) or {})
    old_fails=sorted(inst['failing_specs']); 
    if sorted(fails)!=old_fails:
        return dict(ok=False,why=f'failing specs changed {old_fails} -> {sorted(fails)}')
    # When a cohort stores no nominal metrics there is nothing to compare against; the
    # failing-spec check above is then the only guarantee, and main() reports how many.
    om=inst.get('metrics_nominal') or {}; nm=n.get('metrics') or {}
    same=lambda a,b: (a is None and b is None) or (
        a is not None and b is not None and abs(a-b)<=max(1e-9,1e-6*abs(a)))
    moved=[(k,v,nm.get(k)) for k,v in om.items() if not same(v,nm.get(k))]
    relabelled=None
    if moved:
        # The old nominal() hardcoded '1.8_27'. For the five decks whose MIDDLE supply is
        # 1.89 V that is not the nominal point, so some stored metrics_nominal were read off
        # the wrong corner of a nine-point grid. If the stored numbers reproduce some OTHER
        # condition of this very grid to six digits, that is the old bug showing - not the
        # rebuild changing the circuit - so adopt the true nominal value and record which
        # corner the stale one came from. A real change could not land on another corner
        # exactly, so this cannot wave through a regression.
        nk=nominal_key(r.get('conditions') or {})
        for ck,cv in (r.get('conditions') or {}).items():
            if ck==nk or not cv.get('ok'): continue
            cm=cv.get('metrics') or {}
            if om and all(same(v,cm.get(k)) for k,v in om.items()):
                relabelled=ck; break
        if relabelled is None:
            k,v,w=moved[0]
            if (v is None)!=(w is None): return dict(ok=False,why=f'metric {k} appeared/vanished')
            return dict(ok=False,why=f'metric {k} moved {v!r} -> {w!r}')
    # '<no data>' for a non-simulating corner, exactly as characterize.py records it: None
    # would be falsy and so would drop that corner out of the conditions_failing count.
    grid={c:{'simulates':v['ok'],
             'failing':ctx.check(v.get('metrics',{}) or {}) if v['ok'] else dead_marker(inst)}
          for c,v in r['conditions'].items()}
    return dict(ok=True,metrics=nm,failing=fails,grid=grid,relabelled=relabelled,
                dut=dp.read_text(),params=pp.read_text())

def main():
    APPLY='--apply' in sys.argv
    W=int(sys.argv[sys.argv.index('--workers')+1]) if '--workers' in sys.argv else 6
    jobs=[]
    for f in sorted(glob.glob(str(HERE/'instances/*/*instances.json'))):
        j=json.loads(Path(f).read_text())
        for idx,i in enumerate(j['instances']):
            if i.get('status')!='retained': continue
            if any(is_marked(q) for q in parts_of(i['patch'])): jobs.append((f,idx))
    print(f'{len(jobs)} instances to rebuild ({"APPLYING" if APPLY else "dry run"})',flush=True)
    ctxs={}; results={}
    def one(job):
        f,idx=job
        # the reads and Ctx() construction were outside the guard below, so a bad JSON or a
        # missing reference took the whole run down instead of rejecting one instance
        try:
            j=json.loads(Path(f).read_text()); inst=j['instances'][idx]; cid=j['circuit_id']
            ctx=ctxs.setdefault(cid,Ctx(cid))
            wd=ctx.out/'regen'/f'{Path(f).stem}-{idx:03d}'
            np=rebuild(ctx,inst)
        except Exception as e: return job,dict(ok=False,why=f'rebuild failed: {type(e).__name__}: {e}')
        # One instance that times out or throws must not take the other 54 down with it. ex.map
        # re-raises whatever a worker raised, which would abandon an hour of verified grids and
        # write nothing. Record it as a failure instead; --apply already refuses to write unless
        # every instance passed, so a swallowed error can never become a silent partial rewrite.
        try: return job,verify(ctx,inst,np,wd)|{'patch':np}
        except subprocess.TimeoutExpired:
            return job,dict(ok=False,why=f'grid exceeded {ctx.grid_timeout}s',patch=np)
        except Exception as e:
            return job,dict(ok=False,why=f'{type(e).__name__}: {e}',patch=np)
    t0=time.time()
    with ThreadPoolExecutor(W) as ex:
        for job,res in ex.map(one,jobs): results[job]=res
    good=[j for j,r in results.items() if r['ok']]
    print(f'rebuilt and verified {len(good)}/{len(jobs)} in {time.time()-t0:.0f}s')
    for j,r in results.items():
        if not r['ok']: print(f'  FAILED {Path(j[0]).parent.name}/{j[1]}: {r["why"]}')
    # Logged, not stored in a new per-instance field: only 8 of 58 would carry it, and a field
    # some records have and others do not is exactly the inconsistency this rewrite avoids.
    relab=[(j,r['relabelled']) for j,r in results.items() if r['ok'] and r.get('relabelled')]
    if relab:
        print(f'  {len(relab)} instances had metrics_nominal read off the WRONG corner by the old '
              f"nominal() (hardcoded '1.8_27'); correcting each to its true nominal point:")
        for (f,idx),ck in relab:
            print(f'    {Path(f).parent.name}[{idx}]: stale values were measured at {ck}')
    if not APPLY: return 0
    if len(good)!=len(jobs):
        print('refusing to write: not every instance verified'); return 1
    byfile=collections.defaultdict(list)
    for (f,idx) in good: byfile[f].append(idx)
    unverified_grid=[]
    # TWO PASSES. Everything is validated and the new JSON built in memory first; nothing
    # touches the disk until every instance has passed. Writing as we went would let a failed
    # check halfway through leave some case netlists rewritten and their records not, which is
    # a dataset that is neither the old one nor the new one.
    pending={}
    for f,idxs in byfile.items():
        j=json.loads(Path(f).read_text())
        for idx in idxs:
            r=results[(f,idx)]; inst=j['instances'][idx]
            inst['patch']=r['patch']
            # Stored numbers came off the wrong supply corner; the grid just run holds the
            # right ones. The failing specs were checked identical at both corners above, so
            # this corrects a reported value without touching the retention decision.
            if r.get('relabelled'): inst['metrics_nominal']=r['metrics']
            # Replace only the per-condition detail and recompute the three summary fields by
            # characterize.py's own rule. Assigning {'conditions':...} alone silently dropped
            # conditions_failing / conditions_total / fails_everywhere, which every other
            # instance in the dataset carries. The metrics are verified unchanged, so the
            # recomputed summary must equal the stored one - checked, not assumed.
            nfail=sum(1 for v in r['grid'].values() if v['failing'])
            summary=dict(conditions_failing=nfail,conditions_total=len(r['grid']),
                         fails_everywhere=(nfail==len(r['grid'])))
            # Not every cohort stores a grid: the combined3 records carry neither 'grid' nor
            # 'metrics_nominal'. Indexing them unconditionally raised KeyError here and threw
            # away the whole run. Verify what is stored; never invent a field a cohort does not
            # use, and never silently skip a check - the counts are reported below.
            stored=inst.get('grid')
            if stored is None:
                unverified_grid.append(inst['name'])
            else:
                for k,v in summary.items():
                    if k in stored and stored[k]!=v:
                        print(f"refusing to write: {inst['name']} grid {k} "
                              f"moved {stored[k]!r} -> {v!r}")
                        return 1
                inst['grid']={'conditions':r['grid'],**summary}
            inst['removal_style']='deleted (regenerated 2026-12-05; previously commented out)'
            case=ROOT/inst['case']
            if case.exists(): pending[case]=(r['dut'],r['params'])
        pending[Path(f)]=j
    # write_text truncates before it writes, so an interrupted write of instances.json destroys
    # it. write_json goes through a temp file and os.replace, and keeps the file's own indent so
    # a 55-instance change stays a reviewable diff instead of a whole-file reformat.
    for path,payload in pending.items():
        if isinstance(payload,tuple):
            (path/'dut.spice').write_text(payload[0]); (path/'params.cir').write_text(payload[1])
        else:
            write_json(path,payload)
    for f,idxs in byfile.items():
        print(f'  wrote {Path(f).parent.name}/{Path(f).name}: {len(idxs)} instances')
    if unverified_grid:
        print(f'  NOTE: {len(unverified_grid)} instances store no grid or nominal metrics, so '
              f'only their failing-spec set could be compared: {", ".join(unverified_grid[:4])}'
              f'{" ..." if len(unverified_grid)>4 else ""}')
    return 0
if __name__=='__main__': sys.exit(main())
