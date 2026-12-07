#!/usr/bin/env python3
"""Check runner._compromised, the gate that decides whether --resume re-runs a task.

Tests the REAL function by loading runner.py, not a copy of it. A copy would keep
passing after the original changed, which is the failure mode this file exists to avoid.

Why the gate is not simply "retry anything a quota limit touched": a limit can arrive
AFTER the agent has worked. agents.py:197 sets partial=bool(tokens_total) for exactly
that case, and on 2026-12-06 three runs written off as empty had in fact spent $4.79
across 18 turns. Re-running one of those pays twice and overwrites a real measurement,
which is what the model-attempt.started marker exists to prevent.

The gate therefore tests SPEND, not turns. A refusal is itself reported as turns=1 with
zero tokens and zero cost: on 2026-12-06 lb_opamp_8_7 came back with three such rows
sitting beside three real ones that had spent $0.78, $1.31 and $0.34. Counting turns as
work left the three refusals stuck as permanent infrastructure failures, which is the
opposite of what the branch exists for.

    python3 audit/test_compromised.py
"""
import importlib.util, sys
from pathlib import Path

EVAL = Path(__file__).resolve().parent.parent / 'dataset-build' / 'stage5-eval'


def load():
    sys.path.insert(0, str(EVAL))
    spec = importlib.util.spec_from_file_location('runner_under_test', EVAL / 'runner.py')
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except SystemExit:
        pass
    return mod._compromised


LIMITED = dict(status='infrastructure_failure', agent_status='agent_failure',
               agent='claude', usage_limited=True)

CASES = [
    ('quota limit refused before the agent ran - nothing to protect, retry it',
     {**LIMITED, 'agent_meta': {'turns': None, 'tokens_total': 0},
      'edits': 0, 'candidate_id': None}, True),
    ('quota limit reported as one turn but nothing spent - a refusal, retry it',
     {**LIMITED, 'agent_meta': {'turns': 1, 'tokens_total': 0, 'cost_usd': 0},
      'edits': 0, 'candidate_id': 0}, True),
    ('quota limit after 18 turns of real work - keep it, do not pay twice',
     {**LIMITED, 'agent_meta': {'turns': 18, 'tokens_total': 240000},
      'edits': 1, 'candidate_id': 2}, False),
    ('quota limit after some tokens but before any candidate - still work, keep it',
     {**LIMITED, 'agent_meta': {'turns': 3, 'tokens_total': 9000},
      'edits': 0, 'candidate_id': None}, False),
    ('quota limit with an edit recorded but no turn count - keep it',
     {**LIMITED, 'agent_meta': {}, 'edits': 1, 'candidate_id': None}, False),
    ('an ordinary failed repair is a result, not a retry',
     dict(status='electrical_failure', agent_status='completed', agent='claude',
          usage_limited=False, agent_meta={'turns': 4}), False),
    ('a run cut off by the 900 s wall is a result too',
     dict(status='electrical_failure', agent_status='agent_timeout', agent='claude',
          usage_limited=False, agent_meta={}), False),
    ('the grader died before the agent ran - retry it',
     dict(status='unresolved', agent_status='not_completed', agent='claude'), True),
]


def main():
    compromised = load()
    bad = 0
    for name, row, want in CASES:
        got = compromised(row)
        ok = got == want
        bad += not ok
        print(f"  {'PASS' if ok else 'FAIL'}  retry={str(got):<5} expected={str(want):<5}  {name}")
    print(f"\n{len(CASES)-bad}/{len(CASES)} passed")
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
