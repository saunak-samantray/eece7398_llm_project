#!/usr/bin/env python3
"""Recover the grades of runs the account limit truncated AFTER they had submitted.

Why this exists. When a usage limit lands, runner.py has already graded the agent's final
submitted candidate and written the verdict to <taskdir>/graded/electrical-grade.json
(runner.py:203-221). Only afterwards does runner.py:226-230 replace the in-memory verdict
with an infrastructure failure, because res['usage_limited'] is set. The verdict on disk is
never rewritten. So a real measurement exists for a row the results file reports as ungraded.

What this does NOT do. It never re-runs an agent and never re-grades. It reads the verdict
already on disk, checks it belongs to the candidate the row names, and writes a NEW file.
The input file is never modified (ORACLE-CHECK.md:94 - "a new output path").

What it keeps visible. status, infra_error, reason, usage_limited, agent_status,
failure_stage and wall_seconds are left exactly as they were, so the limit stays countable:
runner.accounting derives infrastructure_failure from infra_error, independently of the
grade fields. Each recovered row is flagged recovered_from_checkpoint and truncated, and
carries the budget it had left when it was cut off.

THE JUDGEMENT THIS FILE DOES NOT MAKE. A truncated run's last candidate is a LOWER BOUND on
what the agent would have submitted, not its answer. On 2026-12-06 sb11-subtle-2/B was cut
off having used 2 of 5 candidates and 6 of 30 turns, and its final netlist is byte-identical
to a candidate that the same instance's condition-C agent tried, discarded and replaced
twice. Counting it as that agent's answer understates the condition. The truncation was also
correlated with condition - every condition-A run finished before the limit landed in the
middle of B - so it is not noise. Whether these rows belong in the denominator is a team
decision; this tool exists so BOTH denominators can be reported, not to settle it.

    python3 reconcile_truncated.py trial2-p3-lb_opamp_8_7.json --out <new.json>
"""
import argparse, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import runner

GRADE_FIELDS = ('legal', 'visible_pass', 'hidden_pass', 'verified_repair',
                'visible_detail', 'hidden_detail', 'nominal_metrics')


def tag(r):
    suffix = '' if r.get('trial', 1) == 1 else f"__t{r['trial']}"
    return f"{r['circuit']}__{r['instance']}__{r['condition']}__{r['agent']}{suffix}"


def budget_left(taskdir, row):
    """What the agent still had when it was cut off - the evidence that it was not finished."""
    out = {}
    hist = taskdir / 'candidate-history.json'
    if hist.exists():
        try:
            h = json.loads(hist.read_text())
            out['candidates_used'] = row.get('candidate_id')
            out['candidates_allowed'] = h.get('max_candidates')
            out['simulations_allowed'] = h.get('max_simulations')
        except (OSError, ValueError):
            pass
    meta = row.get('agent_meta') or {}
    out['turns_used'] = meta.get('turns')
    out['wall_seconds_used'] = row.get('wall_seconds')
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('results')
    ap.add_argument('--out', required=True)
    ap.add_argument('--run-root', default=None)
    a = ap.parse_args()

    src = HERE / a.results
    dst = HERE / a.out
    if dst.exists():
        sys.exit(f'{a.out} exists; this tool refuses to overwrite a results file')
    d = json.loads(src.read_text())
    root = Path(a.run_root or d.get('run_root') or (HERE / 'runs'))

    recovered, skipped = [], []
    for r in d['rows']:
        if type(r.get('verified_repair')) is bool:
            continue                                  # already graded, leave alone
        td = root / tag(r)
        gf = td / 'graded' / 'electrical-grade.json'
        why = None
        if not gf.exists():
            why = 'no checkpoint on disk'
        else:
            g = json.loads(gf.read_text())
            if not g.get('candidate_id'):
                why = f"checkpoint is candidate 0 - the unmodified faulty netlist, not a submission"
            elif r.get('candidate_sha256') and g.get('candidate_sha256') != r['candidate_sha256']:
                why = 'checkpoint checksum does not match the candidate the row names'
            elif not r.get('candidate_sha256'):
                why = 'row names no candidate to check the checkpoint against'
        if why:
            skipped.append((r, why)); continue
        for k in GRADE_FIELDS:
            if k in g: r[k] = g[k]
        r['recovered_from_checkpoint'] = True
        r['truncated'] = True
        r['truncation_cause'] = 'account usage limit'
        r['budget_remaining_at_truncation'] = budget_left(td, r)
        r['recovery_note'] = ('grade read from the on-disk checkpoint written before the limit '
                              'override; the agent had budget left, so this is a lower bound')
        recovered.append(r)

    print(f'rows recovered : {len(recovered)}')
    for r in recovered:
        b = r['budget_remaining_at_truncation']
        print(f"    {r['instance'][:34]:<36}{r['condition']}  verified={r['verified_repair']}  "
              f"candidate {b.get('candidates_used')}/{b.get('candidates_allowed')}  "
              f"turns {b.get('turns_used')}  wall {b.get('wall_seconds_used')}s")
    print(f'rows left alone: {len(skipped)}')
    for r, why in skipped:
        print(f"    {r['instance'][:34]:<36}{r['condition']}  {why}")

    d['rows'] = d['rows']
    d['accounting'] = runner.accounting(d['rows'])
    d['accounting_by_condition'] = {c: runner.accounting([r for r in d['rows'] if r['condition'] == c])
                                    for c in sorted({r['condition'] for r in d['rows']})}
    d['aggregate'] = runner.aggregate(d['rows'])
    d['reconciliation_note'] = (
        'Rows truncated by an account usage limit after submitting a candidate carry the grade '
        'written to disk before the limit override. No agent was re-run and no re-grading was '
        'done. The limit remains recorded on each row. A truncated run had budget left, so its '
        'last candidate is a LOWER BOUND on what the agent would have submitted, and the '
        'truncation was correlated with condition rather than random. Report alongside the '
        'unreconciled file as a sensitivity analysis, never on its own.')
    d['reconciled_rows'] = [{k: r.get(k) for k in ('circuit', 'instance', 'condition', 'verified_repair')}
                            for r in recovered]
    dst.write_text(json.dumps(d, indent=1) + '\n')
    print(f'\nwrote {a.out} (input untouched)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
