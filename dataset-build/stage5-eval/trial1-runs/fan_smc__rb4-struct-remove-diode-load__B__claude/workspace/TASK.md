# Circuit repair task rb4-struct-remove-diode-load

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
| gain_dB | > 57.976 | AC, open loop |
| ugf_Hz | > 1.26298e+06 | AC, unity-gain frequency |
| pm_deg | > 68.315 | AC, phase margin |

Operating range: supply 1.8/1.89/1.98 V, temperature -40/27/125 C, corner tt.
Device models: SKY130 (pinned SKY130 open_pdks 54435919). Simulator: ngspice 45.2.

## Budget
- at most 5 candidate netlists
- simulator access: `python3 simulate.py` (raw simulator output), at most 1 per candidate, 5 total

## Required before each edit
Append one JSON object per line to `diagnosis.jsonl`:
{"suspected": ["<element or node>"], "category": "connectivity|structural|parameter",
  "explanation": "<symptom -> cause>", "intended_edit": "<what you will change>"}

Your final submission is whatever `dut.spice` and `params.cir` contain when you stop.
