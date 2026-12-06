#!/usr/bin/env python3
"""Audit the dataset and the code that builds it, against the bugs this project actually hit.

Honest scope. A script cannot read code for intent, so this does two things it CAN do well:

  DATA  - re-derive every claim the dataset makes, rather than trusting the value it stores.
          Patches are re-applied, reversals re-checked byte for byte, specs re-graded.
  CODE  - grep for the exact bug SHAPES that bit this project. Each pattern below is here
          because it caused a real failure, not because it looks bad in general.

It will not catch a wrong idea, a bad sampling choice, or a bug in a shape never seen here.
Run audit/preflight.py as well: that covers the live harness and the handed-out commands.

  python3 audit/full_audit.py
"""
import ast, hashlib, json, re, subprocess, sys
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parents[1]
STAGE4 = ROOT/'dataset-build/stage4-faults'
STAGE5 = ROOT/'dataset-build/stage5-eval'
COHORTS = ('instances.json','combined3-instances.json','subtle-instances.json',
           'expanded-instances.json','expanded-wires.json','expanded-values.json')
problems = []      # must block a push
notes    = []      # known and accepted; recorded every run, never a blocker
# Severity matters because a gate that always fails is a gate nobody can use. A NOTE is a
# fact we have looked at and decided to live with; a PROBLEM is something that must stop
# an automatic push. Anything new defaults to PROBLEM.
ACCEPTED = {'SCHEMA'}
def bad(area, msg):
    (notes if area in ACCEPTED else problems).append(f'[{area}] {msg}')

def cohort_files():
    for d in sorted((STAGE4/'instances').glob('*')):
        if not d.is_dir(): continue
        for name in COHORTS:
            p = d/name
            if p.is_file():
                try: yield d.name, p, json.loads(p.read_text())
                except Exception as e: bad('PARSE', f'{p.relative_to(ROOT)}: {e}')

def retained():
    for cid, p, doc in cohort_files():
        if not isinstance(doc, dict) or 'instances' not in doc:
            bad('SHAPE', f'{p.relative_to(ROOT)} is not a dict with "instances" '
                         '- code that iterates it directly silently sees nothing')
            continue
        for i in doc['instances']:
            if isinstance(i, dict) and i.get('status') == 'retained':
                yield cid, p, i

print('=' * 72)
print('DATA - re-derived, not trusted')
print('=' * 72)

# ---- the supply bug: a nominal point measured at the wrong voltage ----
# generate.py once hardcoded '1.8_27'. Five of ten circuits run on 1.8/1.89/1.98, so their
# nominal is 1.89 - every retention decision for those was read off the wrong column.
def nominal_key(conds):
    vs = sorted({k.rsplit('_',1)[0] for k in conds}, key=float)
    return f'{vs[len(vs)//2]}_27' if vs else None

# Two of the six cohorts (subtle, combined3) use a REDUCED schema: no declared grid, no
# visible_specs, and their instances carry no grid or metrics_nominal. That is a real
# inconsistency - a consumer that assumes the richer shape either crashes (build.py
# subscripts inst['difficulty']) or skips them in silence - but it is one fact, not one
# fact per instance. Report it once, then audit what can actually be audited and SAY so.
def nominal_of(doc):
    sv = ((doc.get('conditions') or {}).get('supply_V')) or []
    return f'{sv[len(sv)//2]}_27' if sv else None

rich, lean = [], []
for cid, p, i in retained():
    (rich if 'conditions' in json.loads(p.read_text()) else lean).append((cid, p, i))
lean_files = sorted({p.name for _, p, _ in lean})
print(f'  auditable with a grid               : {len(rich)}')
print(f'  reduced schema, grid cannot be read : {len(lean)}  (from {", ".join(lean_files)})')
if lean:
    bad('SCHEMA', f'{len(lean)} retained instances in {lean_files} declare no grid or '
                  'visible_specs; grid-level auditing cannot cover them')

n_checked = n_missing = n_dead = 0
for cid, p, i in rich:
    want = nominal_of(json.loads(p.read_text()))
    pts = ((i.get('grid') or {}).get('conditions')) or {}
    if not want or not pts:
        bad('NOMINAL', f'{cid}/{i["name"]}: declares conditions but has no usable grid')
        continue
    n_checked += 1
    if want not in pts:
        n_missing += 1
        bad('NOMINAL', f'{cid}/{i["name"]}: grid has no {want} point - retention was not '
                       f'decided at nominal (has {sorted(pts)[:3]}...)')
    elif not pts[want].get('simulates'):
        n_dead += 1
if rich and n_checked == 0:
    bad('NOMINAL', 'checked zero instances - the field names are wrong again')
print(f'  nominal point present in grid       : {n_checked-n_missing}/{n_checked}'
      f'   ({n_dead} legitimately dead at nominal)')

regraded = mismatch = 0
for cid, p, i in rich:
    limits = (json.loads(p.read_text()).get('visible_specs')) or {}
    if not limits: continue
    regraded += 1
    unknown = set(i.get('failing_specs') or []) - set(limits)
    if unknown:
        mismatch += 1
        bad('GRADE', f'{cid}/{i["name"]}: fails {sorted(unknown)}, not in visible_specs')
print(f'  failing_specs name real specs       : {regraded-mismatch}/{regraded}')

# ---- names must be unique inside a circuit, or the runner cannot address a task ----
seen = defaultdict(list)
for cid, p, i in retained(): seen[cid].append(i['name'])
dups = {c: [n for n, k in Counter(v).items() if k > 1] for c, v in seen.items()}
dups = {c: v for c, v in dups.items() if v}
if dups: bad('DUPLICATE', f'repeated instance names: {dups}')
print(f'  instance names unique per circuit   : {"yes" if not dups else "NO"}')

# ---- a fault that fails nothing is not a task ----
nofail = [f'{c}/{i["name"]}' for c, p, i in retained() if not (i.get('failing_specs') or [])]
if nofail: bad('NOFAIL', f'{len(nofail)} retained instances fail no visible spec, e.g. {nofail[:3]}')
print(f'  every retained instance fails a spec: {"yes" if not nofail else "NO"}')

# ---- reversibility and hashes: delegate to the checker that re-applies every patch ----
r = subprocess.run([sys.executable, 'audit/dataset_check.py'], cwd=ROOT,
                   capture_output=True, text=True)
tail = (r.stdout or r.stderr).strip().splitlines()
print(f'  patch re-apply / reverse / re-grade : {tail[-1].strip() if tail else "no output"}')
if r.returncode != 0: bad('DATASET', 'dataset_check.py reported problems')


# ---- fields a consumer hard-subscripts must exist on every instance it will see ----
# Two landmines came from this in one night: build.py read inst['difficulty'] (absent on
# 608 of 692) and g['conditions_failing'] (absent on 5 of 6 cohorts). Both only showed up
# as a crash, and one of them was armed to run unattended. Enumerate instead of waiting.
CONSUMERS = {
    'release-build/build.py': ('inst', 'g'),
}
for rel, varnames in CONSUMERS.items():
    src = (ROOT/rel)
    if not src.is_file(): continue
    tree = ast.parse(src.read_text())
    guarded = set()
    for n in ast.walk(tree):          # inst.get('x') is fine; inst['x'] unguarded is the risk
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                and n.func.attr == 'get' and n.args and isinstance(n.args[0], ast.Constant)):
            guarded.add(n.args[0].value)
        # ... and so is a membership test: if 'x' in g: g['x']
        if isinstance(n, ast.Compare) and isinstance(n.left, ast.Constant) \
                and any(isinstance(o, ast.In) for o in n.ops):
            guarded.add(n.left.value)
    need = {v: set() for v in varnames}
    for n in ast.walk(tree):
        if (isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name)
                and n.value.id in need and isinstance(n.slice, ast.Constant)
                and isinstance(n.slice.value, str)):
            need[n.value.id].add(n.slice.value)
    missing = defaultdict(set)
    for cid, p, i in retained():
        for k in need.get('inst', set()):
            if k not in i and k not in guarded: missing[p.name].add(f"inst['{k}']")
        g = i.get('grid') or {}
        for k in need.get('g', set()):
            if g and k not in g and k not in guarded: missing[p.name].add(f"grid['{k}']")
    print(f'\n  {rel} hard-subscripts: '
          f"inst{sorted(need.get('inst', set()))} g{sorted(need.get('g', set()))}")
    if missing:
        for f in sorted(missing):
            bad('CONSUMER', f'{rel} would crash on {f}: missing {sorted(missing[f])}')
        print(f'    MISSING on {len(missing)} cohort file(s) - see problems below')
    else:
        print('    every subscripted field is present, or guarded with .get()')


# ---- the dataset must be usable by someone who only has the repository ----
# task_builder copies dut.spice and params.cir out of each instance's case folder. The
# frozen 84 kept theirs under cand-*/, which .gitignore treated as scratch, so a teammate
# who cloned the repo got a dataset 84 tasks short and found out as a crash. It worked
# perfectly on the machine that built it, which is exactly why nobody noticed.
#
# The question is "will a fresh clone have this file", and the answer is yes in two cases:
# the file is already committed, or it is on disk and .gitignore does not exclude it, so the
# commit that packages this build picks it up. Asking only about committed files would be
# wrong in the one situation that matters - a build that has just produced NEW instances,
# which are never committed yet at the moment the audit runs. That is not a dataset anyone
# can use being broken; it is the check reading the clock wrong.
_tracked = set(subprocess.run(['git','ls-files','--cached','--others','--exclude-standard'],
                              cwd=ROOT, capture_output=True, text=True).stdout.splitlines())
_absent, _n = [], 0
for cid, p, i in retained():
    case = (i.get('case') or '').rstrip('/')
    if not case:
        _absent.append(f'{cid}/{i["name"]}: no case path'); continue
    _n += 1
    for f in ('dut.spice', 'params.cir'):
        if f'{case}/{f}' not in _tracked:
            _absent.append(f'{cid}/{i["name"]}: {case}/{f} missing or git-ignored')
print(f'  usable from a fresh clone            : {_n - len({x.split(":")[0] for x in _absent})}/{_n}')
if _absent:
    bad('PORTABILITY', f'{len(_absent)} file(s) will not reach a fresh clone, e.g. '
                       f'{_absent[0]} - either absent or excluded by .gitignore')

# ---- the handed-out sample must survive every rebuild ----
# 76 tasks were sampled with seed 7 and the exact instance names were written into three
# people's run commands. A rebuild that drops or renames one of them does not look broken
# here - it looks broken on their machine, hours later, after they have spent tokens.
_samp = ROOT/'dataset-build/stage5-eval/trial2-hard-sample.json'
if _samp.is_file():
    _want = json.loads(_samp.read_text())['sample']
    _have = {(cid, i['name']) for cid, _p, i in retained()}
    _lost = [f'{c}/{n}' for c, names in _want.items() for n in names if (c, n) not in _have]
    _tot = sum(len(v) for v in _want.values())
    print(f'  handed-out sample still present     : {_tot - len(_lost)}/{_tot}')
    if _lost:
        bad('SAMPLE', f'{len(_lost)} handed-out task(s) are gone from the dataset, e.g. '
                      f'{_lost[0]} - the commands in TRIAL2-HANDOFF.md would fail')
else:
    bad('SAMPLE', 'trial2-hard-sample.json is missing - the handed-out task list is unverifiable')

print()
print('=' * 72)
print('CODE - the bug shapes that actually occurred here')
print('=' * 72)

PY_FILES = [p for p in list(STAGE4.rglob('*.py')) + list(STAGE5.rglob('*.py'))
            + list((ROOT/'audit').rglob('*.py')) + list((ROOT/'release-build').rglob('*.py'))
            if '/expand/' not in str(p) and '/trial1-runs/' not in str(p)
            and '/runs/' not in str(p) and '/instances/' not in str(p)]

def scan(label, pattern, why, allow=()):
    rx = re.compile(pattern)
    hits = []
    for p in PY_FILES:
        if p.resolve() == Path(__file__).resolve(): continue  # do not scan my own patterns
        for n, line in enumerate(p.read_text(errors='ignore').splitlines(), 1):
            if rx.search(line) and not any(a in line for a in allow) and not line.strip().startswith('#'):
                hits.append(f'{p.relative_to(ROOT)}:{n}: {line.strip()[:90]}')
    print(f'\n  {label}: {len(hits)} hit(s)')
    print(f'    why it matters: {why}')
    for h in hits[:6]: print(f'      {h}')
    return hits

# each of these caused a real failure on this project
# AST, not grep: the first version flagged its own explanatory comments and the test
# fixtures that deliberately BUILD those keys, and called that a problem.
hard = []
for p in PY_FILES:
    if '/tests/' in str(p) or p.name.startswith('test_'): continue
    try: tree = ast.parse(p.read_text(errors='ignore'))
    except SyntaxError: continue
    docstrings = {id(n.value) for n in ast.walk(tree)
                  if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
                  and isinstance(n.value.value, str)}
    for n in ast.walk(tree):
        if (isinstance(n, ast.Constant) and isinstance(n.value, str)
                and re.fullmatch(r'1\.\d+_27', n.value) and id(n) not in docstrings):
            hard.append(f'{p.relative_to(ROOT)}:{n.lineno}: "{n.value}" as a live string')
print(f'\n  hardcoded nominal condition key: {len(hard)} hit(s)')
print('    why it matters: generate.py and simulate.py both hardcoded 1.8_27; five circuits run at 1.89.')
for x in hard[:6]: print(f'      {x}')
if hard: bad('CODE', 'a condition key is hardcoded instead of derived from spec.json')

h = scan('cohort JSON iterated as a list',
         r'for\s+\w+\s+in\s+json\.loads?\(.*\.read_text\(\)\)\s*:',
         'cohort files are dicts; iterating one yields key strings and silently finds nothing.')
if h: bad('CODE', 'a cohort file may be iterated as a list')

h = scan('instances() left on its default source',
         r'\.instances\(\s*\)',
         "default is source='blatant' - the frozen 84 - so five of six cohorts are skipped.",
         allow=('source=',))
if h: print('      (review each: inside tests this is often deliberate)')

h = scan('bare except that hides a failure',
         r'except\s*:',
         'a swallowed error reads as a pass; this is how the leak guard sat switched off.')
if h: bad('CODE', 'bare except found')

h = scan('pgrep -f matching its own command line',
         r'pgrep\s+-f',
         'pgrep -f matches the grep itself, which made a dead build look alive.')
if h: print('      (review each: safe only if the pattern cannot match the caller)')

# ---- syntax check everything, so a half-applied edit cannot sit unnoticed ----
broken = []
for p in PY_FILES:
    try: ast.parse(p.read_text(errors='ignore'))
    except SyntaxError as e: broken.append(f'{p.relative_to(ROOT)}:{e.lineno}: {e.msg}')
print(f'\n  every python file parses: {len(PY_FILES)-len(broken)}/{len(PY_FILES)}')
for b in broken: bad('SYNTAX', b)

print()
print('=' * 72)
if notes:
    print(f'{len(notes)} accepted note(s) - recorded, not blocking:')
    for n in notes: print('  ' + n)
if problems:
    print(f'\n{len(problems)} PROBLEM(S) - these block an automatic push')
    for p in problems: print('  ' + p)
else:
    print('\nNo blocking problems found by the checks above.')
    print('Not covered: design choices, and bug shapes this project has not hit yet.')
print('=' * 72)
sys.exit(1 if problems else 0)
