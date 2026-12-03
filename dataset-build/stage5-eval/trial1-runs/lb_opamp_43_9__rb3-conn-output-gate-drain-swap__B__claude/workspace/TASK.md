# Circuit repair task rb3-conn-output-gate-drain-swap

A fault was introduced into the circuit below. It still simulates, but it no longer meets its
specification. Find the fault and repair it.

## Files you may edit
- `dut.spice`   - the amplifier subcircuit (devices and connectivity)
- `params.cir`  - device sizing for that subcircuit

Nothing else may be changed. The testbench, supplies, stimulus, load, device models and the
grading code are fixed and are not in this directory.

## Specification the repaired circuit must meet
| metric | requirement | analysis |
|---|---|---|
| gain_dB | > 75.106 | AC, open loop |
| ugf_Hz | > 1.47529e+07 | AC, unity-gain frequency |
| pm_deg | > 50.283 | AC, phase margin |
| swing_V | > 0.734 | DC sweep, output range |

Operating range: supply 1.62/1.8/1.98 V, temperature -40/27/125 C, corner tt.
Device models: SKY130 (LOADBench continuous SKY130 (reduced_sky130_combined)). Simulator: ngspice 45.2.

## Budget
- at most 5 candidate netlists
- simulator access: `python3 simulate.py` (raw simulator output), at most 1 per candidate, 5 total

## Required before each edit
Append one JSON object per line to `diagnosis.jsonl`:
{"suspected": ["<element or node>"], "category": "connectivity|structural|parameter",
  "explanation": "<symptom -> cause>", "intended_edit": "<what you will change>"}

Your final submission is whatever `dut.spice` and `params.cir` contain when you stop.
