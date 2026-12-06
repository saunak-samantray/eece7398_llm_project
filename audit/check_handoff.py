#!/usr/bin/env python3
"""Read every command in TRIAL2-HANDOFF.md the way runner.py would, and check it.

Three people run these commands on three machines. A mistake here does not fail here -
it fails on someone else's machine, hours later, after they have spent money. Two real
ones were found by hand on 2026-12-06: --resume on a first command (nothing to resume
from) and a smoke test sharing the real batch's archive directory (a fresh batch refuses
a non-empty one). A third was found only after the handed-out commands had been read line
by line: --resume into one output file with a different circuit, which runner.py refuses,
and which this script's own earlier rule actively required. This checks for those and for
the quieter class underneath them.

The quiet one: the runner selects instances by filtering the circuit's list by name. A
mistyped name matches nothing and is NOT an error - the batch is simply short, and the
only sign is a number that does not add up weeks later.

Run from the repository root:  python3 audit/check_handoff.py
"""
import json, pathlib, re, shlex, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
EVAL = ROOT/'dataset-build/stage5-eval'
sys.path.insert(0, str(EVAL))
import runner                      # noqa: E402  - for its argument parser
from task_ctx import Circuit       # noqa: E402

HANDOFF = EVAL/'TRIAL2-HANDOFF.md'
text = HANDOFF.read_text()
sample = json.loads((EVAL/'trial2-hard-sample.json').read_text())['sample']
known_flags = set(re.findall(r"add_argument\('(--[a-z0-9-]+)'", (EVAL/'runner.py').read_text()))

problems, notes = [], []


def flags_of(line):
    toks = shlex.split(line.split('python3 runner.py', 1)[1])
    out, i = {}, 0
    while i < len(toks):
        if toks[i].startswith('--'):
            if i+1 < len(toks) and not toks[i+1].startswith('--'):
                out[toks[i]] = toks[i+1]; i += 2
            else:
                out[toks[i]] = True; i += 1
        else:
            i += 1
    return out


cmds = [l.strip() for l in text.splitlines() if 'python3 runner.py' in l]
commanded, archives, firsts = {}, {}, []

for line in cmds:
    f = flags_of(line)
    cid = f.get('--circuit')
    names = [n for n in (f.get('--instances') or '').split(',') if n]
    smoke = 'smoke-p' in str(f.get('--out'))

    for flag in f:
        if flag not in known_flags:
            problems.append(f'{cid}: runner.py does not define {flag}')

    pool = {i['name'] for i in Circuit(cid).instances(source=f.get('--faults', 'blatant'))}
    missing = [n for n in names if n not in pool]
    if missing:
        problems.append(f'{cid}: {len(missing)} name(s) match no instance, so the batch would '
                        f'run short with no error: {missing}')

    for need in ('--experiment-config', '--live-root', '--run-root', '--faults', '--split'):
        if need not in f:
            problems.append(f'{cid}: missing {need}, which a real-agent run requires')
    if f.get('--faults') != 'all':
        problems.append(f'{cid}: --faults {f.get("--faults")} reads one cohort, not all six')
    if f.get('--split') != 'all':
        problems.append(f'{cid}: --split {f.get("--split")} drops half the dataset')
    if f.get('--agents') != 'claude':
        problems.append(f'{cid}: --agents {f.get("--agents")} is a stub, not the real agent')

    if smoke:
        # a fresh batch refuses a non-empty archive, so the smoke test must not share one
        archives.setdefault('smoke', set()).add(f.get('--run-root'))
    else:
        if f.get('--conditions') != 'A,B,C':
            problems.append(f'{cid}: conditions {f.get("--conditions")} are not paired A,B,C')
        commanded.setdefault(cid, set()).update(names)
        archives.setdefault(f.get('--out'), set()).add(f.get('--run-root'))
        firsts.append((f.get('--out'), cid, '--resume' in f))

for run_root in archives.get('smoke', ()):
    for out, roots in archives.items():
        if out != 'smoke' and run_root in roots:
            problems.append(f'the smoke test shares --run-root {run_root} with {out}; the real '
                            f'batch then refuses it as a non-empty archive')

# What --resume actually means, checked the way runner.py enforces it.
#
# This block used to require --resume on every command after the first one writing to a
# given output, and that rule is what shipped a broken handoff: it is satisfied by a
# command that --resumes a DIFFERENT circuit, which runner.py refuses outright. Line 545
# compares the job list against the manifest written the first time and raises 'resume
# schedule differs from the original manifest'; lines 549-551 raise 'resume output belongs
# to a different schedule' on the journal. Every person's second command hit this.
#
# So the real rule is about the circuit, not the flag: one output file belongs to one job
# list for its whole life.
for out in {o for o, _, _ in firsts}:
    seq = [(c, r) for o2, c, r in firsts if o2 == out]
    if seq and seq[0][1]:
        problems.append(f'{out}: the first command ({seq[0][0]}) has --resume, but no schedule '
                        f'or journal exists yet')
    base = seq[0][0] if seq else None
    for cid, res in seq[1:]:
        if cid != base:
            problems.append(f'{out}: {cid} writes to the same output as {base}. runner.py:545 '
                            f'compares the job list against the manifest and stops with "resume '
                            f'schedule differs from the original manifest", with or without '
                            f'--resume. Give each circuit its own --out and --run-root.')
        elif not res:
            problems.append(f'{out}: a second command for {cid} needs --resume, or the fresh-batch '
                            f'check refuses the archive the earlier one already wrote into')

# --instances filters by name across every circuit in --circuit, and names repeat between
# circuits, so a combined command silently runs tasks nobody chose.
for cid in commanded:
    if ',' in cid:
        problems.append(f'{cid}: several circuits in one --circuit. runner.py:471 filters '
                        f'--instances by name alone across all of them, and names repeat '
                        f'between circuits, so this adds tasks that are not in the sample.')

for cid, names in sample.items():
    got = commanded.get(cid, set())
    if got != set(names):
        problems.append(f'{cid}: commands cover {len(got)} tasks, the sample has {len(names)} '
                        f'(missing {sorted(set(names)-got)}, extra {sorted(got-set(names))})')
for cid in commanded:
    if cid not in sample:
        problems.append(f'{cid}: commanded but not part of the sample')

for who, stated, runs, body in re.findall(
        r'### Person (\d) — (\d+) tasks, (\d+) agent runs(.*?)(?=\n### |\n## |\Z)', text, re.S):
    n = sum(len(flags_of(l)['--instances'].split(','))
            for l in body.splitlines()
            if 'python3 runner.py' in l and 'smoke-p' not in l)
    if n != int(stated):
        problems.append(f'Person {who}: says {stated} tasks, commands give {n}')
    if int(runs) != 3*int(stated):
        problems.append(f'Person {who}: says {runs} runs, {stated} tasks x 3 conditions is '
                        f'{3*int(stated)}')

total = sum(len(v) for v in commanded.values())
want = sum(len(v) for v in sample.values())
print(f'  {len(cmds)} commands, {len(commanded)} circuits, {total}/{want} sampled tasks covered')
print(f'  every flag used is defined by runner.py: {"yes" if not any("does not define" in p for p in problems) else "NO"}')
for n in notes:
    print(f'  note: {n}')
print(f'\n{len(problems)} problem(s)')
for p in problems:
    print('  -', p)
sys.exit(1 if problems else 0)
