#!/usr/bin/env python3
"""Verify a local ngspice installation against a known RC response."""
import math
import re
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
spice = root / '.local/ngspice/usr/bin/ngspice'
netlist = root / 'smoke/rc_lowpass.cir'
if not spice.is_file():
    raise SystemExit('ngspice is missing; see README.md')
run = subprocess.run([str(spice), '-b', str(netlist)], capture_output=True, text=True, timeout=30)
output = run.stdout + run.stderr
print(output)
if run.returncode:
    raise SystemExit(f'ngspice failed: {run.returncode}')
for frequency, name in [(10, 'gain_10hz'), (1000, 'gain_1khz')]:
    match = re.search(rf'(?im)^\s*{name}\s*=\s*([-+\deE.]+)', output)
    if not match:
        raise SystemExit(f'Missing measurement: {name}')
    magnitude = float(match.group(1))
    if magnitude <= 0:
        raise SystemExit(f'{name}: non-positive magnitude')
    actual = 20 * math.log10(magnitude)
    expected = -10 * math.log10(1 + (2 * math.pi * frequency * 1000 * 1e-6) ** 2)
    if abs(actual - expected) > 0.05:
        raise SystemExit(f'{name}: {actual:.4f} dB differs from expected {expected:.4f} dB')
print('PASS: measured gains agree with the RC transfer function within 0.05 dB.')
