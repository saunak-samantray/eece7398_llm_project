#!/usr/bin/env python3
"""Independent grader. Re-simulates a CLEAN COPY of the agent's final netlist OUTSIDE the agent
workspace, against the visible specs at all nine conditions plus the hidden suite.

Verified repair success = legal AND executes AND passes every visible AND hidden check.
Also records visible-only passes, which measure specification overfitting.
"""
import json,sys,shutil,subprocess
from pathlib import Path
_COST=[None]
def _timeout(circ):
    """Scale the grading cap to how long this circuit's own reference needs. One flat 3600 s
    for every circuit killed the first held-out run: fan_smc's reference alone is 2778 s, and
    under contention a single grading of it went past the cap and took the whole run with it."""
    if _COST[0] is None:
        try:
            r=next(d for d in Path(__file__).resolve().parents
                   if (d/'audit/results/circuits.json').exists())
            _COST[0]=json.loads((r/'audit/results/circuits.json').read_text())
        except Exception: _COST[0]={}
    ref=(_COST[0].get(getattr(circ,'cid',None)) or {}).get('ref_seconds') or 600
    return max(3600,int(ref*6))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import hidden_tests
import candidates
from proc import run_contained
from task_ctx import Circuit
from grade_io import read_result, validate_grid, save_json
def failure(status, reason):
    verdict = False if status == 'invalid_submission' else None
    return dict(status=status, reason=reason, legal=verdict, visible_pass=verdict,
                hidden_pass=verdict, verified_repair=verdict, visible_detail=None,
                hidden_detail=None, nominal_metrics=None)


def grade(workdir, outdir, circuit):
    out = Path(outdir)
    try:
        result = _evaluate(Path(workdir), out, circuit)
    except subprocess.TimeoutExpired as exc:
        result = failure('grader_timeout', f'TimeoutExpired: {exc}')
        for name, log in [('stdout', exc.stdout), ('stderr', exc.stderr)]:
            if log:
                (out / f'evaluator.{name}').write_bytes(log if isinstance(log, bytes) else log.encode())
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as exc:
        result = failure('infrastructure_failure', f'{type(exc).__name__}: {exc}')
    result['circuit'] = circuit.cid if isinstance(circuit, Circuit) else circuit
    save_json(out / 'electrical-grade.json', result)
    return result


def _evaluate(work, out, circuit):
    circ = circuit if isinstance(circuit, Circuit) else Circuit(circuit)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for name in ('dut.spice', 'params.cir'):
        source = work / name
        if source.is_symlink() or not source.is_file() or not source.stat().st_size:
            return failure('invalid_submission', f'missing or invalid {name}')
        shutil.copy2(source, out / name)
    try:
        candidates.validate(candidates.files(out))
    except (candidates.Denied, UnicodeError) as exc:
        return failure('invalid_submission', str(exc))
    path = out / 'visible.json'
    proc = run_contained([sys.executable, str(circ.evaluator), str(out/'dut.spice'), str(path),
                          str(out/'vis'), str(out/'params.cir')], capture_output=True,
                         text=True, timeout=_timeout(circ))
    if proc is not None:
        for name, log in [('stdout', proc.stdout), ('stderr', proc.stderr)]:
            if log:
                (out / f'evaluator.{name}').write_text(log)
    if not path.exists():
        return failure('infrastructure_failure', 'evaluator produced no result')
    payload = read_result(path)
    validate_grid(circ, payload)
    if any(p.get('reason') == 'timeout' for p in payload['conditions'].values() if not p['ok']):
        return failure('grader_timeout', 'evaluator reported a simulator point timeout')
    legal = payload['simulation_ok']
    if proc is None or proc.returncode != int(not legal):
        return failure('infrastructure_failure', 'evaluator exit status disagrees with measurements')
    per = {key: ([k for k, spec in circ.vis.items() if hidden_tests._fails(point['metrics'][k], spec)]
                 if point['ok'] else ['<did not simulate>']) for key, point in payload['conditions'].items()}
    visible = legal and not any(per.values())
    hidden = hidden_tests.run(out/'dut.spice', out/'params.cir', out/'hidden', circ,
                              precomputed=payload, case_dir=out/'vis') if legal else dict(all_passed=False)
    passed = visible and hidden['all_passed'] is True
    return dict(status='verified' if passed else 'electrical_failure', reason=None, legal=legal,
                visible_pass=visible, hidden_pass=hidden['all_passed'] is True, verified_repair=passed,
                visible_detail=per, hidden_detail=hidden, circuit=circ.cid,
                nominal_metrics=payload['conditions'][circ.nominal].get('metrics'))
