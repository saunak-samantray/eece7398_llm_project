#!/usr/bin/env python3
"""Merge the per-circuit trial-2 result files into one, for stats.py and the report.

Trial 2 runs one circuit per output file. That is deliberate: --instances filters by name
across every circuit named in --circuit and the names repeat between circuits, and --resume
refuses a job list that differs from the manifest it first wrote. So the circuits cannot
share an output file while running, and have to be joined afterwards.

The counters are not recomputed here. runner.accounting and runner.aggregate are imported
and called on the merged rows, so a number in the merged file is produced by exactly the
code that produced it per circuit.

What this refuses to do quietly:
  - merge files whose pinned model, effort, thinking or CLI version differ. Mixing two
    agents into one results file is the failure the pins exist to prevent, and it would be
    invisible afterwards.
  - claim completeness it cannot see. It prints what is missing and exits non-zero unless
    --allow-partial is given.

  python3 merge_trial2.py --out trial2-complete.json
"""
import argparse, collections, glob, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import runner                                   # for accounting() and aggregate()

KEY = ('circuit', 'instance', 'condition', 'trial')
PINNED = ('model', 'cli_version', 'effort', 'thinking')
# How the agent authenticated is recorded by experiment.py:122 as preflight.auth, either
# 'sign_in' or 'api_key'. It was not checked here, so a file produced through a personal API
# key would have merged silently beside files produced through the account sign-in. The model
# is pinned and identical either way, but the routes need not be identical in throughput, and
# a run is bounded by a 900 s wall clock: anything that changes how much work fits inside that
# clock changes the measurement. The danger is not the difference itself, it is that a partial
# batch is almost never spread evenly over the conditions, so the difference lands on one
# condition and becomes indistinguishable from the effect under test. Refuse, and make the
# caller say out loud that they are mixing routes.


def key(row):
    return tuple(row.get(k) for k in KEY)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    # trial2-p*.json also matched trial2-partial-TEST.json, which would have been merged
    # in as if it were a circuit. The tags are always p<digit>..., so require the digit,
    # and exclude the -diagnosis.json sidecar a scoring run leaves beside a results file.
    # -cost.json and -sample.json are excluded for the same reason: they sit in this folder
    # under a trial2-*.json name but hold no rows and no pins, so a widened --glob pulls them
    # in and the merge then refuses on a pins or auth mismatch that is not real. Found on
    # 2026-12-07 when trial2-tier-*-cost.json broke 'trial2-[pt]*.json'.
    ap.add_argument('--glob', default='trial2-p[0-9]*.json',
                    help='per-circuit result files to merge (default: trial2-p[0-9]*.json)')
    ap.add_argument('--out', default='trial2-complete.json')
    ap.add_argument('--expect', type=int, default=228, help='runs the sample should contain')
    ap.add_argument('--allow-partial', action='store_true',
                    help='write the merge even when runs are missing')
    ap.add_argument('--allow-mixed-auth', action='store_true',
                    help='merge files produced through different credentials (sign-in vs API '
                         'key). Only with a line in the paper saying so.')
    a = ap.parse_args()

    files = sorted(p for p in glob.glob(str(HERE / a.glob))
                   if not p.endswith(('.jsonl', '.lock', '.schedule.json',
                                      '.experiment.json', '-diagnosis.json',
                                      '-cost.json', '-sample.json'))
                   and Path(p).name != a.out)
    if not files:
        sys.exit(f'no files matched {a.glob}')

    rows, source, pins_seen, env_seen, overlap = {}, {}, {}, [], {}
    auth_seen = {}
    for f in files:
        d = json.loads(Path(f).read_text())
        env = d.get('environment') or {}
        pre = (env.get('cli_preflight') or {})
        pf = pre.get('pins') or {}
        pins_seen[Path(f).name] = tuple(pf.get(k) for k in PINNED)
        auth_seen[Path(f).name] = pre.get('auth')
        env_seen.append((Path(f).name, env.get('claude_code'), env.get('ngspice')))
        for r in d.get('rows', []):
            k = key(r)
            if k in rows and source[k] != Path(f).name:
                overlap.setdefault((source[k], Path(f).name), []).append(k)
            rows[k] = r                         # last wins, as the journal does
            source[k] = Path(f).name

    # Two files describing the same task is never a merge, it is a choice - and taking the
    # last one silently is how a sensitivity variant ends up in a table nobody chose. The
    # reconciled lb_opamp_8_7 file and its unreconciled original are exactly this case: both
    # match the default glob, and '-reconciled' sorts BEFORE '.json', so the original would
    # quietly win. Refuse and make the caller name the file they mean with --glob.
    if overlap:
        print('REFUSING TO MERGE: these files describe the same tasks, so one would silently')
        print('overwrite the other. Pick one with --glob, or move the other aside.')
        for (a_name, b_name), keys in sorted(overlap.items()):
            print(f'  {a_name}  and  {b_name}  share {len(keys)} task(s), e.g.:')
            for k in sorted(keys)[:3]:
                print(f'      {k[0]} / {k[1]} / {k[2]}')
        sys.exit(2)

    # One results file must describe one agent, reached one way.
    routes = set(auth_seen.values())
    if len(routes) > 1 and not a.allow_mixed_auth:
        print('REFUSING TO MERGE: these files were not produced through the same credential.')
        print('The model is the same, but the routes need not match in throughput, and a run is')
        print('bounded by a 900 s wall clock. A partial batch is rarely spread evenly over the')
        print('conditions, so the difference lands on one condition and cannot be told apart')
        print('from the effect being measured. Re-run the odd files, or pass --allow-mixed-auth')
        print('and report it in the paper as a known limitation.')
        for name, r in sorted(auth_seen.items()):
            print(f'  {name:<44} auth={r}')
        sys.exit(2)
    if len(routes) == 1 and None in routes:
        print('NOTE: no file records an authentication route (older runs). Not checked.')

    # One results file must describe one agent. Refuse to hide a mismatch inside a merge.
    distinct = set(pins_seen.values())
    if len(distinct) > 1:
        print('REFUSING TO MERGE: the files were not produced by the same pinned agent.')
        for name, p in sorted(pins_seen.items()):
            print(f'  {name:<34} {dict(zip(PINNED, p))}')
        sys.exit(2)

    merged = list(rows.values())
    graded = [r for r in merged if r.get('legal') is not None]

    print(f'files merged      : {len(files)}')
    for f in files:
        n = sum(1 for k in source if source[k] == Path(f).name)
        print(f'    {Path(f).name:<34} {n:>3} rows')
    print(f'rows              : {len(merged)}  (expected {a.expect})')
    print(f'graded            : {len(graded)}')
    print(f'pinned agent      : {dict(zip(PINNED, distinct.pop()))}')
    versions = {v for _, v, _ in env_seen}
    print(f'CLI versions seen : {sorted(versions)}')
    if len(versions) > 1:
        print('REFUSING TO MERGE: more than one CLI version produced these rows.')
        sys.exit(2)

    # the design is paired: every task must carry all three conditions
    conds = collections.defaultdict(set)
    for r in merged:
        conds[(r['circuit'], r['instance'])].add(r['condition'])
    unpaired = {k: v for k, v in conds.items() if v != {'A', 'B', 'C'}}
    ungraded = [r for r in merged if r.get('legal') is None]
    print(f'tasks             : {len(conds)}  fully paired: {len(conds)-len(unpaired)}')

    problems = []
    if len(merged) != a.expect:
        problems.append(f'{len(merged)} rows, expected {a.expect}')
    if unpaired:
        problems.append(f'{len(unpaired)} task(s) missing a condition')
        for (c, i), v in sorted(unpaired.items())[:10]:
            print(f'    MISSING {c}/{i}: has {sorted(v)}, needs {sorted({"A","B","C"}-v)}')
    if ungraded:
        problems.append(f'{len(ungraded)} row(s) with no grade')
        for r in ungraded[:10]:
            print(f'    UNGRADED {r["circuit"]}/{r["instance"]}/{r["condition"]}: '
                  f'{r.get("status")} {r.get("infra_error") or ""}')

    out = dict(
        note='merged from the per-circuit trial-2 files by merge_trial2.py',
        merged_from={Path(f).name: sum(1 for k in source if source[k] == Path(f).name)
                     for f in files},
        environments=[dict(file=n, claude_code=v, ngspice=g, auth=auth_seen.get(n))
                      for n, v, g in env_seen],
        auth_routes=sorted({str(r) for r in routes}),
        circuits=sorted({r['circuit'] for r in merged}),
        conditions=sorted({r['condition'] for r in merged}),
        agents=sorted({r['agent'] for r in merged}),
        complete=not problems,
        problems=problems,
        aggregate=runner.aggregate(merged),
        accounting=runner.accounting(merged),
        accounting_by_condition={c: runner.accounting([r for r in merged if r['condition'] == c])
                                 for c in sorted({r['condition'] for r in merged})},
        rows=merged)

    if problems and not a.allow_partial:
        print('\nNOT WRITTEN. ' + '; '.join(problems))
        print('Re-run the missing work, or pass --allow-partial to write an incomplete merge.')
        return 1

    Path(HERE / a.out).write_text(json.dumps(out, indent=1) + '\n')
    print(f'\nwrote {a.out}')
    for c, acc in out['accounting_by_condition'].items():
        print(f"  {c}: verified {acc.get('verified_repair')}/{acc.get('scheduled')}  "
              f"infra {acc.get('infrastructure_failure')}")
    return 0 if not problems else 1


if __name__ == '__main__':
    sys.exit(main())
