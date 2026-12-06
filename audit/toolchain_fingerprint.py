#!/usr/bin/env python3
"""Print a fingerprint of this machine's simulator setup, for comparing across machines.

Two people can only merge results if their simulators AGREE ON THE NUMBERS. Matching
version strings is not enough and shipping one person's compiled binary is not either:
what matters is that the same reference deck produces the same metrics. This prints
those metrics so three machines can be compared by eye or by diff.

Usage:  python3 audit/toolchain_fingerprint.py
"""
import json, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NG   = ROOT/'tools/ngspice-45.2/bin/ngspice'
REF  = ROOT/'dataset-build/stage4-faults/references/lb_opamp_1_1'

def main():
    ver = subprocess.run([str(NG),'--version'],capture_output=True,text=True).stdout
    line = next((l for l in ver.splitlines() if 'ngspice-' in l), '?').strip()
    print(f'ngspice      : {line}')
    print(f'KLU solver   : {"yes" if "KLU" in ver else "NO - rebuild with --enable-klu"}')
    pdks = sorted(p.name for p in (ROOT/'tools').iterdir() if p.name.startswith('pdk-'))
    print(f'PDK          : {", ".join(pdks) or "MISSING"}')
    print(f'reduced PDK  : {"present" if (ROOT/"dataset-build/loadbench/reduced_pdk").is_dir() else "MISSING"}')
    print(f'python       : {sys.version.split()[0]}')
    print('\nSimulating lb_opamp_1_1 over its nine-point grid. This takes a few minutes.\n')
    with tempfile.TemporaryDirectory() as td:
        out = Path(td)/'r.json'
        # swallow the evaluator's own progress line: this output is meant to be pasted
        # into a chat and compared by eye, so it must contain nothing but the table
        subprocess.run([sys.executable,str(REF/'evaluator.py'),str(REF/'dut.spice'),str(out),
                        str(Path(td)/'case'),str(REF/'params.cir')],check=False,
                       capture_output=True,text=True)
        if not out.exists():
            print('FAILED: the evaluator produced no result'); return 1
        d = json.loads(out.read_text())
    keys = sorted({k for v in d['conditions'].values() for k in (v.get('metrics') or {})})
    print(f'{"condition":>12} | ' + ' | '.join(f'{k:>14}' for k in keys))
    print('-'*(14+3+17*len(keys)))
    for cond in sorted(d['conditions'], key=lambda c:(float(c.rsplit('_',1)[0]), float(c.rsplit('_',1)[1]))):
        v = d['conditions'][cond]; m = v.get('metrics') or {}
        cells = []
        for k in keys:
            x = m.get(k)
            cells.append(f'{x:>14.6g}' if isinstance(x,(int,float)) else f'{"-":>14}')
        flag = '' if v.get('ok') else '   <- POINT FAILED'
        print(f'{cond:>12} | ' + ' | '.join(cells) + flag)
    print('\nPaste this whole block to the team. Every number must match to the digits shown.')
    return 0

if __name__ == '__main__':
    sys.exit(main())
