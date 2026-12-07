#!/usr/bin/env python3
"""Replace cells of a results file with the re-runs that supersede them.

Trial 2 produced a small number of cells that were never measured: the account's usage limit
refused the agent before it could work, so the row carries no grade at all. Those cells were
re-run in a fresh run root, which by design writes a separate results file. Joining them is a
choice, not a merge, and merge_trial2.py refuses to make it silently - correctly, because the
two files describe the same task.

This makes the choice explicitly, and refuses the one way it could destroy data:

  A row that already holds a measurement is never replaced. "Holds a measurement" is the same
  test runner.accounting uses for `evaluable`: verified_repair is a real bool. If an override
  would land on one of those, nothing is written and the conflict is printed. That is what
  stops a second paid attempt from quietly replacing a first.

The counters are not recomputed here. runner.accounting and runner.aggregate are imported and
called on the composed rows, so every number in the output is produced by the same code that
produced it per circuit.

  python3 supersede.py BASE.json --with REDO1.json REDO2.json --out FINAL.json
"""
import argparse, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import runner                                   # for accounting() and aggregate()

KEY = ('circuit', 'instance', 'condition', 'trial')
PINNED = ('model', 'cli_version', 'effort', 'thinking')


def key(row):
    return tuple(row.get(k) for k in KEY)


def pins_of(d):
    return tuple(((d.get('environment') or {}).get('cli_preflight') or {})
                 .get('pins', {}).get(k) for k in PINNED)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('base')
    ap.add_argument('--with', dest='overrides', nargs='+', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()

    base = json.loads((HERE / a.base).read_text())
    rows = {key(r): r for r in base['rows']}
    if len(rows) != len(base['rows']):
        sys.exit(f'{a.base}: duplicate task keys inside one file; refusing')

    pins = {Path(a.base).name: pins_of(base)}
    applied, conflicts, unmatched = [], [], []

    for f in a.overrides:
        d = json.loads((HERE / f).read_text())
        pins[Path(f).name] = pins_of(d)
        for r in d['rows']:
            k = key(r)
            if k not in rows:
                unmatched.append((Path(f).name, k)); continue
            old = rows[k]
            if type(old.get('verified_repair')) is bool:
                conflicts.append((Path(f).name, k, old.get('status')))
                continue
            r = dict(r)
            r['supersedes'] = dict(file=Path(a.base).name, status=old.get('status'),
                                   agent_status=old.get('agent_status'),
                                   infra_error=old.get('infra_error'),
                                   candidate_id=old.get('candidate_id'))
            r['superseded_from'] = Path(f).name
            rows[k] = r
            applied.append((Path(f).name, k, old.get('status'), r.get('status')))

    # One results file must describe one agent.
    if len(set(pins.values())) > 1:
        print('REFUSING: these files were not produced by the same pinned agent.')
        for n, p in sorted(pins.items()):
            print(f'  {n:<40} {dict(zip(PINNED, p))}')
        return 2

    if unmatched:
        print('REFUSING: an override names a task the base file does not contain.')
        for n, k in unmatched:
            print(f'  {n}: {k[0]} / {k[1]} / {k[2]}')
        return 2

    if conflicts:
        print('REFUSING: an override would replace a row that already holds a measurement.')
        print('A graded row is a real result. Adjudicate it by hand, do not overwrite it.')
        for n, k, st in conflicts:
            print(f'  {n}: {k[0]} / {k[1]} / {k[2]}  (base row status: {st})')
        return 2

    merged = list(rows.values())
    print(f'base              : {a.base}  ({len(base["rows"])} rows)')
    for n, k, was, now in applied:
        print(f'  superseded      : {k[1]} / {k[2]}   {was} -> {now}   [{n}]')
    print(f'rows              : {len(merged)}')

    out = dict(base)
    out['note'] = ('composed by supersede.py: cells never measured were replaced by their '
                   're-runs; no graded row was replaced')
    out['superseded_with'] = [Path(f).name for f in a.overrides]
    out['superseded_count'] = len(applied)
    out['rows'] = merged
    out['aggregate'] = runner.aggregate(merged)
    out['accounting'] = runner.accounting(merged)
    out['accounting_by_condition'] = {
        c: runner.accounting([r for r in merged if r['condition'] == c])
        for c in sorted({r['condition'] for r in merged})}

    (HERE / a.out).write_text(json.dumps(out, indent=1) + '\n')
    print(f'\nwrote {a.out}')
    for c, acc in out['accounting_by_condition'].items():
        print(f"  {c}: verified {acc.get('verified_repair')}/{acc.get('scheduled')}  "
              f"evaluable {acc.get('evaluable')}  infra {acc.get('infrastructure_failure')}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
