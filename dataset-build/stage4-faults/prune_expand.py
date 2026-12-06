#!/usr/bin/env python3
"""Delete the working directory of every candidate that was NOT retained.

A rejected candidate's netlist is regenerable from its patch, and the reason it was rejected is
already in the cohort JSON - which is what the rejection table is built from. Only retained
cases are kept, because task_builder copies dut.spice and params.cir out of them.

THE DANGER THIS GUARDS AGAINST. The three passes share one `expand/c-NNNN` namespace but write
three separate cohort files, and they number their candidates in disjoint bands:

    pass 1 (expand.py)         c-0001 ...     -> expanded-instances.json
    pass 2 (expand_values.py)  c-5001 ...     -> expanded-values.json
    pass 3 (expand_wires.py)   c-8001 ...     -> expanded-wires.json

An earlier version asked only "does ANY cohort file exist?". Pass 1 always writes its file
before passes 2 and 3 run, so that question is always yes - and every directory passes 2 and 3
had created was unreferenced and deleted, including confirmed, retained, simulated work that no
JSON had recorded yet. On bias_B1 today that would have destroyed 56 directories, 7 of them
with a completed nine-point grid, none of them recoverable.

So a band is pruned only when ITS OWN cohort file exists. A band whose pass has not written yet
is left completely alone.

usage: prune_expand.py [--apply]
"""
import json,sys,shutil,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

# cohort file -> the candidate-index band that file accounts for
BANDS=[('expanded-instances.json',1,4999),
       ('expanded-values.json',5001,7999),
       ('expanded-wires.json',8001,9999)]

def busy():
    """Match on script basenames, not on a path fragment: `cd stage4-faults && python3
    expand_values.py ...` produces a command line with no 'stage4-faults/' in it at all."""
    r=subprocess.run(['pgrep','-af',r'expand(_values|_wires)?\.py'],capture_output=True,text=True)
    return [l for l in r.stdout.splitlines() if 'pgrep' not in l and 'prune_expand' not in l]

def main():
    APPLY='--apply' in sys.argv
    live=busy()
    if live:
        print('refusing to prune: an expansion job is still running')
        for l in live: print('   ',l[:100])
        return 1
    tk=tg=0
    for cdir in sorted((HERE/'instances').iterdir()):
        exp=cdir/'expand'
        if not exp.is_dir(): continue
        keep=set(); covered=[]
        for fn,lo,hi in BANDS:
            f=cdir/fn
            if not f.exists(): continue
            covered.append((lo,hi))
            for i in json.loads(f.read_text())['instances']:
                if i.get('status')=='retained' and i.get('case'):
                    keep.add(Path(i['case']).name)
        gone=0; skipped=0
        for d in sorted(exp.glob('c-*')):
            if not d.is_dir(): continue
            try: n=int(d.name.split('-')[1])
            except (IndexError,ValueError): skipped+=1; continue
            if not any(lo<=n<=hi for lo,hi in covered): skipped+=1; continue
            if d.name in keep: continue
            if APPLY: shutil.rmtree(d)
            gone+=1
        bands=','.join(fn.split('-')[1].split('.')[0] for fn,lo,hi in BANDS if (cdir/fn).exists()) or 'none'
        print(f'{cdir.name:28s} cohorts[{bands:24s}] keep {len(keep):3d}  '
              f'prune {gone:3d}  left alone {skipped:3d}')
        tk+=len(keep); tg+=gone
    print(f'{"pruned" if APPLY else "would prune"} {tg}, keeping {tk} retained case dirs')
    return 0
if __name__=='__main__': sys.exit(main())
