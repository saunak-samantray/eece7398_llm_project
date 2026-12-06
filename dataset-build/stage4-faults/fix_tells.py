#!/usr/bin/env python3
"""Rewrite the frozen instances whose FAULTY NETLIST advertises which line was edited.

Two tells, found by audit/tell_check.py on 5 December 2026.

NODENAME - fault_ops.nets() used to take tokens [1:5] of every X card. On a 3-terminal resistor
    cell (`XR0 sR r1 0 sky130_fd_pr__res_high_po_1p41 w=...`) the fourth token is the MODEL NAME,
    so model names entered the pool of legal rewire targets and one instance was generated from
    it: `Rkick vdd sky130_fd_pr__res_high_po_1p41 3Meg`. Electrically that is a sound open - the
    node has one connection - but a net named after a PDK model marks the edited line to any
    reader. Renaming a singly-connected node CANNOT change a measurement, so for that rewrite
    every metric must come back unchanged, and this asserts it.

NUMSTYLE - three instances scale an integer device width to a decimal (w=8 -> w=0.8, w=16 ->
    w=1.6) in a deck where every other transistor width is an integer. Weaker than a comment,
    but it still lets a reader find the edited line by proofreading. Here the fix CHANGES THE
    CIRCUIT: the factor becomes 0.125, landing on an integer of the same order (8 -> 1, 16 -> 2).
    So these become different test cases, and failing_specs / metrics_nominal / grid / difficulty
    are recomputed rather than preserved. What is still enforced is the retention rule itself: it
    must simulate, and it must break at least one visible spec at the nominal point.

usage: fix_tells.py [--apply] [--workers N]
"""
import sys,json,re,shutil,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
ROOT=next(d for d in HERE.parents if (d/'dataset-build').is_dir())
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent))
import fault_ops as F
from patches import make_patch, make_chain, apply_any, sha
from generate import Ctx, nominal
from expand import write_json

MODELISH=re.compile(r'sky130_fd_pr__|SimpleTwoStage|_01v8')

# circuit -> instance -> list of (substring in the faulty line, replacement, which tell)
REWRITES={
 'bias_B1_beta_multiplier':{
   'rb1-param-device-width':[('w=0.8','w=1','NUMSTYLE')],
   'fz1-parameter':        [('w=1.6','w=2','NUMSTYLE')],
   'cb3-combined':         [('sky130_fd_pr__res_high_po_1p41','r3','NODENAME'),
                            ('w=1.6','w=2','NUMSTYLE')],
 },
}
METRIC_PRESERVING={'NODENAME'}   # a rename that cannot move a number

def difficulty(i):
    """freeze.py's rule, copied rather than imported: freeze.py does its whole job at import
    time, so `from freeze import difficulty` would re-freeze the dataset as a side effect."""
    f=i.get('failing_specs') or []; g=(i.get('metrics_nominal') or {}).get('gain_dB')
    if g is not None and g<0: return 'easy'
    return 'hard' if len(f)<=1 else ('easy' if len(f)>=4 else 'medium')

def node_positions(line):
    t=line.strip().split()
    if not t: return []
    k=t[0][0].upper()
    if k=='X': return F.node_tokens(line)
    if k in 'RCLVI': return t[1:3]
    return []

def build_rewrite(ctx,inst,subs):
    """Rebuild this instance's patch with the substitutions applied. Pure: no simulation.

    Shared by the grid runner and the writer so the two can never disagree about what is being
    verified versus what is being stored."""
    fname=inst.get('target_file','dut.spice')
    base=ctx.dut if fname=='dut.spice' else ctx.params
    pat=inst['patch']; parts=pat['parts'] if pat.get('kind')=='chain' else [pat]
    newparts=[]; text=base; kinds=set()
    for q in parts:
        nl=q['new_line']; tgt=q['target']
        for old,new,kind in subs:
            if old in nl:
                nl=nl.replace(old,new); tgt=tgt.replace(old,new); kinds.add(kind)
        fresh=make_patch(text.encode(),q['old_line'].encode(),nl.encode(),
                         category=q['category'],seed=q['seed'],target=tgt)
        newparts.append(fresh); text=apply_any(text.encode(),fresh).decode()
    newpatch=newparts[0] if len(newparts)==1 else make_chain(newparts)
    faulty=apply_any(base.encode(),newpatch)
    return dict(fname=fname,base=base,patch=newpatch,parts=newparts,
                txt=faulty.decode(),faulty=faulty,kinds=kinds)

def check_text(inst,b):
    """Every structural check that needs no simulator."""
    for l in b['txt'].splitlines():
        assert not any(MODELISH.search(t) for t in node_positions(l)), \
            f'{inst["name"]}: model name still in a node position: {l.strip()!r}'
    for q in b['parts']:
        for m in re.finditer(r'\bw=([\d.]+)',q['new_line']):
            assert '.' not in m.group(1), \
                f'{inst["name"]}: decimal width remains on the edited line: w={m.group(1)}'
    assert sha(apply_any(b['faulty'],b['patch'],reverse=True))==sha(b['base'].encode()), \
        f'{inst["name"]}: reversal is not byte-identical'

def run_grids(ctx,targets,wanted,workers):
    """Simulate every rewritten instance, in parallel, reusing a finished identical grid.

    Three nine-point grids on a slow circuit run one after another is about two hours; run
    together it is one grid. The resume rule is the rebuild's: reuse only when the netlist that
    produced the result is byte-identical and the grid is complete."""
    def one(inst):
        b=build_rewrite(ctx,inst,wanted[inst['name']])
        check_text(inst,b)
        wd=ctx.out/'fixtells'/inst['name']
        want_d=b['txt'] if b['fname']=='dut.spice' else ctx.dut
        want_p=b['txt'] if b['fname']=='params.cir' else ctx.params
        dp,pp,res=wd/'dut.spice',wd/'params.cir',wd/'eval'/'result.json'
        if res.exists() and dp.exists() and pp.exists() \
           and dp.read_text()==want_d and pp.read_text()==want_p:
            try:
                j=json.loads(res.read_text())
                if len(j.get('conditions',{}))==9: return inst['name'],j
            except (ValueError,OSError): pass
        if wd.exists(): shutil.rmtree(wd)
        wd.mkdir(parents=True)
        dp.write_text(want_d); pp.write_text(want_p)
        try: return inst['name'],ctx.evaluate(dp,pp,wd/'eval',quick=False)
        except subprocess.TimeoutExpired:
            return inst['name'],dict(simulation_ok=False,conditions={},
                                     diagnostics=[f'grid exceeded {ctx.grid_timeout}s'])
    with ThreadPoolExecutor(min(workers,max(1,len(targets)))) as ex:
        return dict(ex.map(one,targets))

def main():
    APPLY='--apply' in sys.argv
    W=int(sys.argv[sys.argv.index('--workers')+1]) if '--workers' in sys.argv else 4
    for cid,wanted in REWRITES.items():
        f=HERE/'instances'/cid/'instances.json'
        j=json.loads(f.read_text()); ctx=Ctx(cid)
        for _,new_tok,kind in [x for v in wanted.values() for x in v]:
            if kind=='NODENAME' and new_tok in F.nets(ctx.dut):
                print(f'{cid}: {new_tok!r} is already a net in this deck - the intended open '
                      'would become a short; pick another name'); return 1
        targets=[i for i in j['instances'] if i.get('name') in wanted]
        missing=set(wanted)-{i['name'] for i in targets}
        if missing: print(f'{cid}: not found: {sorted(missing)}'); return 1
        grids=run_grids(ctx,targets,wanted,W)
        # RE-READ after the grids. The snapshot above is hours old by now, and
        # regen_removals.py rewrites this same file wholesale. Writing from the stale snapshot
        # would silently revert its instances to their old patches while its rewritten case
        # netlists stayed on disk - a stored hash describing a netlist that no longer exists,
        # which nothing downstream checks for. The orchestrator sequences the two scripts; this
        # makes the sequencing unnecessary rather than load-bearing.
        j=json.loads(f.read_text())
        targets=[i for i in j['instances'] if i.get('name') in wanted]
        staged=[]
        for inst in targets:
            b=build_rewrite(ctx,inst,wanted[inst['name']]); check_text(inst,b)
            r=grids[inst['name']]
            if not r.get('simulation_ok'):
                print(f'{inst["name"]}: FAILS - {r.get("diagnostics")}'); return 1
            n=nominal(r); nm=n.get('metrics') or {}; fails=sorted(ctx.check(nm))
            if not fails:
                print(f'{inst["name"]}: FAILS - breaks no visible spec at nominal, '
                      'so it is no longer a fault'); return 1
            if b['kinds']<=METRIC_PRESERVING:
                for k,v in (inst.get('metrics_nominal') or {}).items():
                    w=nm.get(k)
                    assert v is None or (w is not None and abs(v-w)<=max(1e-9,1e-6*abs(v))), \
                        f'{inst["name"]}: metric {k} moved {v} -> {w} on a rename that cannot move it'
            grid={c:{'simulates':v['ok'],
                     'failing':ctx.check(v.get('metrics',{}) or {}) if v['ok'] else ['<no data>']}
                  for c,v in r['conditions'].items()}
            nfail=sum(1 for v in grid.values() if v['failing'])
            print(f'{cid}/{inst["name"]}  [{"+".join(sorted(b["kinds"]))}]')
            for old,new,kind in wanted[inst['name']]: print(f'    {old} -> {new}   ({kind})')
            print(f'    failing specs {sorted(inst["failing_specs"])} -> {fails}')
            print(f'    fails at {nfail}/{len(grid)} conditions')
            staged.append((inst,b,nm,fails,grid,nfail))
        # nothing is written until every instance in the file has passed
        for inst,b,nm,fails,grid,nfail in staged:
            inst['patch']=b['patch']; inst['failing_specs']=fails; inst['metrics_nominal']=nm
            inst['grid']={'conditions':grid,'conditions_failing':nfail,
                          'conditions_total':len(grid),'fails_everywhere':nfail==len(grid)}
            inst['difficulty']=difficulty(inst)
            inst['target']=b['patch'].get('target',inst['target'])
            inst['tell_fix']='rewritten 2026-12-05: '+'+'.join(sorted(b['kinds']))
        if APPLY:
            for inst,b,*_ in staged:
                case=ROOT/inst['case']
                if case.exists():
                    (case/'dut.spice').write_text(b['txt'] if b['fname']=='dut.spice' else ctx.dut)
                    (case/'params.cir').write_text(b['txt'] if b['fname']=='params.cir' else ctx.params)
            write_json(f,j); print(f'wrote {f.parent.name}/{f.name}')
    print('done' if APPLY else 'dry run - nothing written')
    return 0
if __name__=='__main__': sys.exit(main())
