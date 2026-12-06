#!/usr/bin/env python3
"""Mechanical enforcement of audit/WORKING-RULES.md.

Run before telling anyone that something works, and after any merge. Every check
either prints a measured fact or fails. Nothing here trusts a stored value: the
workspace checks rebuild, and the dataset check re-applies patches.

  python3 audit/preflight.py            # everything below
  python3 audit/preflight.py --quick    # skip the 228-workspace rebuild
"""
import json, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT/'dataset-build/stage5-eval'
FAIL = []

def check(name):
    def wrap(fn):
        print(f'\n=== {name}')
        try:
            ok, detail = fn()
        except Exception as e:
            ok, detail = False, f'{type(e).__name__}: {e}'
        print(('  PASS  ' if ok else '  FAIL  ') + detail)
        if not ok: FAIL.append(name)
        return fn
    return wrap

def sh(*a):
    return subprocess.run(a, cwd=ROOT, capture_output=True, text=True).stdout.strip()

# Rule 6: what is running decides what is safe to touch
@check('processes - what owns the machine right now')
def _():
    ps = subprocess.run(['ps','-eo','args','--no-headers'],capture_output=True,text=True).stdout
    # match the real invocation only: a shell snapshot that merely mentions the path is not a build
    build = [l for l in ps.splitlines()
             if re.match(r'\S*python3?\S*\s+\S*stage4-faults/expand\w*\.py\s', l)]
    ng = sum(1 for l in ps.splitlines() if l.strip().endswith('ngspice -b testbench.cir'))
    ev = sum(1 for l in ps.splitlines() if 'evaluator.py' in l)
    for b in build: print(f'        build: {b.strip()[:100]}')
    print(f'        ngspice={ng}  evaluator.py={ev}')
    # an evaluator with no build process above it is an orphan still burning the machine
    orphan = ev > 0 and not build
    return (not orphan), 'orphaned evaluators with no build parent' if orphan else 'no orphaned workers'

# Rule 7: never write where a background job is writing
@check('write safety - is a freeze safe right now')
def _():
    ps = subprocess.run(['ps','-eo','args','--no-headers'],capture_output=True,text=True).stdout
    busy = sorted({m.group(1) for l in ps.splitlines()
                   if (m := re.match(r'\S*python3?\S*\s+\S*stage4-faults/expand\w*\.py\s+(\S+)', l))})
    if busy:
        return False, (f'{", ".join(busy)} is still writing its cohort files - '
                       'freeze.py and release-build/build.py must wait')
    return True, 'no build is writing cohort files; freeze is safe'

# Rule 3: commands handed to other people must still match the code
@check('handoff - every flag in TRIAL2-HANDOFF.md still exists')
def _():
    doc = STAGE/'TRIAL2-HANDOFF.md'
    if not doc.is_file(): return False, 'TRIAL2-HANDOFF.md missing'
    runner = (STAGE/'runner.py').read_text()
    have = set(re.findall(r"add_argument\('(--[a-z-]+)'", runner))
    used = set(re.findall(r'(--[a-z-]+)', doc.read_text()))
    used -= {'--version','--quick','--enable-klu','--enable-xspice','--enable-osdi',
             '--enable-predictor','--disable-debug','--with-readline','--prefix','--dry-run'}
    missing = sorted(used - have)
    # required-but-absent is just as fatal as unknown
    req = re.findall(r"if not a\.(\w+) or not a\.(\w+)", runner)
    needed = {f'--{x.replace("_","-")}' for pair in req for x in pair}
    absent = sorted(needed - used)
    if missing: return False, f'flags the runner no longer accepts: {missing}'
    if absent:  return False, f'runner now REQUIRES flags the handoff omits: {absent}'
    return True, f'{len(used)} flags checked, all present; no new required flags'

# Rule 1 + 4: rebuild rather than trust, and cover the paths least likely to work
@check('workspaces - rebuild every handed-out task and grep it for the answer')
def _():
    if '--quick' in sys.argv: return True, 'skipped (--quick)'
    sys.path.insert(0, str(STAGE))
    import task_ctx, task_builder
    RM = re.compile(rb'^[ \t]*\*[ \t]*(?:removed|deleted|fault|broken|injected)\b', re.I|re.M)
    s = json.loads((STAGE/'trial2-hard-sample.json').read_text())
    bad, n, opaque = [], 0, True
    for cid, names in sorted(s['sample'].items()):
        c = task_ctx.Circuit(cid)
        by = {i['name']: i for i in c.instances(source='all')}
        for nm in names:
            for cond in ('A','B','C'):
                n += 1
                with tempfile.TemporaryDirectory() as d:
                    w = Path(d)/'w'
                    task_builder.build(by[nm], cond, str(w), circuit=c)
                    if not re.fullmatch(r'# Circuit repair task [0-9a-f]{32}',
                                        (w/'TASK.md').read_text().splitlines()[0]):
                        opaque = False
                    for p in w.rglob('*'):
                        if not p.is_file(): continue
                        b = p.read_bytes()
                        if nm in b.decode('utf8','ignore'): bad.append(f'{cid}/{nm} name in {p.name}')
                        if RM.search(b): bad.append(f'{cid}/{nm} removal comment in {p.name}')
    if bad: return False, f'{len(bad)} leaks, first: {bad[0]}'
    if not opaque: return False, 'a task title is not an opaque id'
    return True, f'{n} workspaces rebuilt, titles opaque, no name or annotation leaks'

# Rule 1: re-derive the dataset instead of trusting what it records
@check('dataset - re-apply and re-grade every patch')
def _():
    p = subprocess.run([sys.executable, 'audit/dataset_check.py'],
                       cwd=ROOT, capture_output=True, text=True)
    tail = (p.stdout or p.stderr).strip().splitlines()
    return p.returncode == 0, (tail[-1] if tail else 'no output')

@check('git - is what I am describing actually pushed')
def _():
    dirty = sh('git','status','--porcelain')
    head  = sh('git','rev-parse','--short','HEAD')
    sh('git','fetch','-q','origin')
    remote = sh('git','rev-parse','--short','origin/main')
    noise = [l for l in dirty.splitlines() if not l.endswith('.log')]
    if head != remote: return False, f'HEAD {head} but origin/main {remote} - not pushed'
    if noise: return False, f'uncommitted: {noise[:3]}'
    return True, f'HEAD {head} == origin/main, tree clean (logs ignored)'

print('\n' + ('FAILED: ' + ', '.join(FAIL) if FAIL else 'All checks passed.'))
sys.exit(1 if FAIL else 0)
