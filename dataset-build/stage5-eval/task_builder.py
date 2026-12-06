#!/usr/bin/env python3
"""Build an ISOLATED agent workspace for one fault instance.

The workspace contains ONLY what the proposal allows the agent to see: the faulty netlist and
sizing (both editable), the visible specs with numeric limits, operating ranges, model info and
edit rules. Withheld: the reference netlist, the injected patch, the grader, the hidden tests and
the evaluator internals. A post-build assertion checks none of those leaked in.
"""
import re,json,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=next(d for d in HERE.parents if (d/'dataset-build').is_dir())
sys.path.insert(0,str(HERE))
from task_ctx import Circuit,fmt_req
# The real secrets: the correct line the fault replaced, the reference files themselves, the
# hidden-test thresholds, and the grader. Checking for the bare word "hidden" is useless - it
# appears in docstrings that explain what is withheld.
# Every hidden probe name, derived from task_ctx rather than listed by hand: the hand-written
# pair covered 2 of the 8 declared probes, so slew_min_Vs and the filter/fan probes could have
# appeared in an agent workspace without the guard noticing.
from task_ctx import HIDDEN_PROBES as _HP
HIDDEN_LIMIT_TOKENS=tuple(sorted({t for ps in _HP.values() for t in ps}))
# Instances built before make_deletion existed still carry a `* removed X` marker. Counted so
# the known leak stays visible rather than silent - and ACTUALLY REPORTED: the counter used to
# be written and never read anywhere, which is the same as not counting. tell_report() is
# called by the runner at the end of a trial; it is also safe to call directly.
import threading
TELL_COUNTS={}
_TELL_LOCK=threading.Lock()   # the runner builds workspaces from worker threads

def tell_report():
    """One line per legacy marker still reaching an agent workspace, or a clean bill."""
    with _TELL_LOCK:
        if not TELL_COUNTS: return 'tells: none - no workspace carried a fault marker'
        n=sum(TELL_COUNTS.values())
        top=', '.join(f'{k}x{v}' for k,v in sorted(TELL_COUNTS.items(),key=lambda x:-x[1])[:6])
        return f'tells: {n} workspace(s) carried a legacy `* removed` marker ({top})'

TASK_MD="""# Circuit repair task {tid}

A fault was introduced into the circuit below. It still simulates, but it no longer meets its
specification. Find the fault and repair it.

## Files you may edit
- `dut.spice`   - the amplifier subcircuit (devices and connectivity)
- `params.cir`  - device sizing for that subcircuit

Nothing else may be changed. The testbench, supplies, stimulus, load, device models and the
grading code are fixed and are not in this directory.

## Specification the repaired circuit must meet
{spec_table}

Operating range: supply {supplies} V, temperature {temps} C, corner {corner}.
Device models: SKY130 ({pdk}). Simulator: {sim}.

## Budget
- at most {max_cand} candidate netlists
- simulator access: {sim_access}

## Required before each edit
Append one JSON object per line to `diagnosis.jsonl`:
{{"suspected": ["<element or node>"], "category": "connectivity|structural|parameter",
  "explanation": "<symptom -> cause>", "intended_edit": "<what you will change>"}}

Your final submission is whatever `dut.spice` and `params.cir` contain when you stop.
"""
def build(instance, cond, workdir, circuit=None, max_cand=5):
    circ=circuit if isinstance(circuit,Circuit) else Circuit(circuit or instance['circuit_id'])
    SPEC=circ.spec
    w=Path(workdir)
    if w.exists(): shutil.rmtree(w)
    w.mkdir(parents=True)
    case=Path(instance['case'])
    if not case.is_absolute(): case=ROOT/case   # records store a project-relative path
    # the faulty files as the agent receives them
    shutil.copy2(case/'dut.spice',w/'dut.spice')
    shutil.copy2(case/'params.cir',w/'params.cir')
    vs=SPEC['visible_specs']
    rows='\n'.join(f"| {k} | {fmt_req(v)} | {v['analysis']} |" for k,v in vs.items())
    spec_table="| metric | requirement | analysis |\n|---|---|---|\n"+rows
    access={'A':'none - you may not run the simulator',
            'B':'`python3 simulate.py` (raw simulator output), at most 1 per candidate, 5 total',
            'C':'`python3 simulate.py` (structured results), at most 1 per candidate, 5 total'}[cond]
    (w/'TASK.md').write_text(TASK_MD.format(tid=instance['name'],spec_table=spec_table,
        supplies='/'.join(str(x) for x in SPEC['conditions']['supply_V']),
        temps='/'.join(str(x) for x in SPEC['conditions']['temperature_C']),
        corner=SPEC['conditions']['corner'],pdk=SPEC['pdk'],sim=SPEC['simulator'],
        max_cand=max_cand,sim_access=access))
    (w/'spec.json').write_text(json.dumps({'visible_specs':vs,'conditions':SPEC['conditions']},indent=1))
    (w/'diagnosis.jsonl').write_text('')
    if cond in ('B','C'):
        shutil.copy2(HERE/'simulate.py',w/'simulate.py')
        # the agent-facing simulator needs to know WHICH protected evaluator to call; it is told
        # the path only, never the reference contents
        (w/'.task.json').write_text(json.dumps({'evaluator':str(circ.evaluator),'circuit':circ.cid}))
        (w/'.budget.json').write_text(json.dumps({'calls':0,'max':max_cand,'condition':cond}))
    leak_check(w,instance,circ)
    return w
class LeakError(Exception):
    """The agent workspace contains something that gives the answer away.

    Its own type, not AssertionError, because build() calls leak_check internally: raised as an
    AssertionError it was indistinguishable from any other failure, and the runner's per-job
    handler filed it as an ordinary infrastructure failure and carried on. A leak is systematic
    - the workspace is built the same way for every instance - so that would have excluded the
    contaminated circuit from the results without leaving a trace of why."""

def leak_check(w,instance=None,circuit=None):
    """Fail loudly if anything the agent must not see ended up in the workspace. Every
    assertion below is a leak, so all of them convert to LeakError."""
    try:
        return _leak_check(w,instance,circuit)
    except AssertionError as e:
        raise LeakError(str(e)) from None

def _leak_check(w,instance=None,circuit=None):
    """Fail loudly if anything the agent must not see ended up in the workspace.

    Checks for the actual secrets, not keywords: the pre-fault line (which is the answer), the
    reference files, protected filenames and the hidden-test thresholds."""
    w=Path(w)
    names={p.name for p in w.rglob('*')}
    # task_ctx.py carries every hidden limit and probe declaration, so it is as much a secret
    # as hidden_tests.py itself. simulate.py, the only harness file copied in, imports neither.
    for bad in ('testbench.cir','evaluator.py','hidden_tests.py','grader.py','instances.json',
                'runner.py','agents.py','task_ctx.py','task_builder.py'):
        assert bad not in names, f'LEAK: {bad} present in agent workspace'
    blobs={p:p.read_text(errors='ignore') for p in w.rglob('*')
           if p.is_file() and p.suffix in ('.json','.jsonl','.md','.spice','.cir','.py')}
    if instance is not None:
        # whole-line comparison: "...Pmos6=1" is a PREFIX of the faulty "...Pmos6=10", so a
        # substring test false-positives on every parameter fault.
        pat=instance['patch']
        # A deletion's old_line is TWO lines (the doomed line plus a surviving neighbour used
        # as the anchor), so comparing it whole against single stripped lines could never match
        # and the guard was off for every rebuilt instance. Compare line by line instead - but
        # the answer is only what the fault REMOVED, which is old_line minus new_line. The
        # anchor survives into the delivered netlist on purpose; flagging it is a false alarm.
        parts=pat['parts'] if pat.get('kind')=='chain' else [pat]
        answers=[]
        for q in parts:
            kept={ln.strip() for ln in (q.get('new_line') or '').splitlines() if ln.strip()}
            answers+=[ln.strip() for ln in q['old_line'].splitlines()
                      if ln.strip() and ln.strip() not in kept]
        for p,t in blobs.items():
            lines=[ln.strip() for ln in t.splitlines()]
            for answer in answers:
                assert answer not in lines, \
                    f'LEAK: a pre-fault line (the answer) appears as a line in {p.name}'
        for p,t in blobs.items():
            hashes=[q['reference_sha256'] for q in pat['parts']] if pat.get('kind')=='chain' \
                   else [pat['reference_sha256']]
            for h in hashes:
                assert h not in t, f'LEAK: reference hash in {p.name}'
    # TELLS, as distinct from secrets. Everything above hides the answer. This asks whether the
    # faulty netlist advertises WHICH line is wrong, so an agent could repair it by proofreading
    # instead of by reasoning about the circuit. op_remove used to leave `* removed XM3` behind,
    # which names the fault outright; it now deletes the line outright (patches.make_deletion).
    # Instances generated before that change still carry the marker. They are allowed through,
    # because rewriting the frozen set would change what a rerun of trial 1 means - but they are
    # counted, so the leak is never silent.
    legacy=set()
    if instance is not None:
        pat=instance['patch']
        for q in (pat['parts'] if pat.get('kind')=='chain' else [pat]):
            if re.match(r'^\*\s*removed\b',q['new_line'].strip()): legacy.add(q['new_line'].strip())
    for pth,t in blobs.items():
        for ln in t.splitlines():
            if re.match(r'^\*\s*(removed|deleted|fault|broken|injected)\b',ln.strip()):
                assert ln.strip() in legacy, f'TELL: {pth.name} names the fault: {ln.strip()!r}'
                key=f"{circ.cid if 'circ' in dir() else instance.get('circuit_id','?')}/{ln.strip().split()[-1]}"
                with _TELL_LOCK: TELL_COUNTS[key]=TELL_COUNTS.get(key,0)+1
    circ=circuit if isinstance(circuit,Circuit) else Circuit(circuit or instance['circuit_id'])
    ref_dut=(circ.ref/'dut.spice').read_text()
    for p,t in blobs.items():
        if p.name!='dut.spice':
            assert ref_dut[:200] not in t, f'LEAK: reference netlist content in {p.name}'
    for p,t in blobs.items():
        if p.name!='simulate.py':
            for tok in HIDDEN_LIMIT_TOKENS:
                assert tok not in t, f'LEAK: hidden-test field {tok} in {p.name}'
    return True
