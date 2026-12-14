#!/usr/bin/env python3
"""Agent-facing simulator tool (conditions B and C only). Runs in the agent workspace.

Counts simulator calls, runs the PROTECTED evaluator on the agent's current netlist
at the nominal condition only, and prints either unformatted metric values (B) or structured
metric/limit/deviation/pass-fail fields (C). It never reveals the reference, the fault, the
corner results or the hidden tests.
"""
import json,sys,subprocess,tempfile
from pathlib import Path
W=Path(__file__).resolve().parent
def _req(s):
    if s['op']=='between': return f"between {s['lo']:g} and {s['hi']:g}"
    return f"{s['op']} {s['limit']:g}"
def _ok(v,s):
    if v is None: return False
    if s['op']=='between': return s['lo']<=v<=s['hi']
    return v>s['limit'] if s['op']=='>' else v<s['limit']
def _dev(v,s):
    if s['op']=='between':
        if v<s['lo']: return (v-s['lo'])/abs(s['lo'])*100 if s['lo'] else None
        if v>s['hi']: return (v-s['hi'])/abs(s['hi'])*100 if s['hi'] else None
        mid=(s['lo']+s['hi'])/2
        return (v-mid)/abs(mid)*100 if mid else 0.0
    return (v-s['limit'])/abs(s['limit'])*100 if s['limit'] else None
def feedback(work, submitted=False):
    import candidates
    from grade_io import finite, read_result
    from task_ctx import Circuit
    try:
        condition, calls, cap, ticket = candidates.reserve(work, submitted=submitted)
    except candidates.Denied as exc:
        print(f'BUDGET DENIED: {exc}')
        return 2
    try:
        with candidates.transaction(work) as db:
            cid, number, key = db.execute(
                'SELECT circuit,c.id,c.hash FROM task CROSS JOIN call JOIN candidate c ON c.id=call.candidate WHERE ticket=?',
                (ticket,)).fetchone()
        circuit = Circuit(cid)
        specs = circuit.vis
        volts, temp = circuit.nominal_point
        print(f"[call {calls}/{cap}] candidate {number} ({key}) nominal {volts} V, {temp} °C")
    except (ValueError, KeyError, OSError, SystemExit, ImportError) as exc:
        candidates.finish(work, ticket, 'failed', dict(failure_kind='infrastructure',reason=f'{type(exc).__name__}: {exc}'))
        print('Nominal measurement unavailable.')
        return 1
    with tempfile.TemporaryDirectory(prefix='agent-sim-') as td:
        res=Path(td)/'r.json'
        proc = None
        try:
            proc = subprocess.run([sys.executable, *(['-I'] if sys.flags.isolated else []), str(Path(candidates.__file__).with_name('nominal_feedback.py')), str(work/'dut.spice'), str(res),
                            str(Path(td)/'case'), str(work/'params.cir'), ticket],
                           capture_output=True, text=True, timeout=1800)
            payload = read_result(res)
            point = payload['conditions'][circuit.nominal]
            measured = point['metrics']
            if (not isinstance(measured, dict) or type(point['ok']) is not bool or
                    payload.get('simulation_ok') is not point['ok'] or proc.returncode != int(not point['ok'])):
                raise ValueError('invalid nominal measurement')
        except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
            candidates.finish(work, ticket, 'failed', dict(failure_kind='infrastructure',reason=f'{type(exc).__name__}: {exc}',
                              returncode=getattr(proc, 'returncode', None),
                              stderr=(getattr(proc, 'stderr', '') or '')[-4000:]))
            print('Nominal measurement unavailable.')
            return 1

    print(f"ngspice status: {'completed' if point['ok'] else 'FAILED'}")
    # Both formats expose the same public metrics in their original units.
    # Keep missing and non-finite values distinct from numerical zero.
    metrics = {}
    for name in specs:
        value = measured.get(name)
        metrics[name] = value if finite(value) else None
    candidates.finish(work, ticket, 'completed' if point['ok'] else 'failed',
                      dict(nominal=circuit.nominal,metrics=metrics,ok=point['ok'],
                           failure_kind=None if point['ok'] else ('infrastructure' if point.get('reason')=='timeout' else 'electrical'),
                           reason=point.get('reason')))
    if condition=='B':
        for k, v in metrics.items():
            print(f" {k} = {'(no value)' if v is None else repr(v)}")
    else:
        print(f"{'metric':12s} {'value':>16s} {'target':>26s} {'deviation':>12s}  result")
        for k,sp in specs.items():
            v=metrics[k]; tgt=_req(sp)
            if v is None:
                print(f"{k:12s} {'not measurable':>16s} {tgt:>26s} {'n/a':>12s}  N/A"); continue
            verdict = ('PASS' if _ok(v, sp) else 'FAIL') if point['ok'] else 'N/A'
            dev = _dev(v, sp)
            ds='n/a' if dev is None else f'{dev:+.1f}%'
            print(f"{k:12s} {str(v):>16s} {tgt:>26s} {ds:>12s} {verdict}")
    return 0 if point['ok'] else 1
def main():
    # Copied wrappers are for trusted offline adapters. The model only receives
    # broker tools. The harness database lives outside the public workspace.
    task = json.loads((W/'.task.json').read_text())
    sys.path.insert(0, str(Path(task['evaluator']).parent))
    return feedback(W)


if __name__=='__main__': sys.exit(main())
