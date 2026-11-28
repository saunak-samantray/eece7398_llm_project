# Stage 4 — first verified fault instances (lb_opamp_1_1), 27 November 2026

**First working end-to-end fault pipeline on a real circuit.** 9 candidates generated, **6 retained**, 3 rejected with recorded reasons. Every retained instance was independently re-verified as byte-for-byte reversible.

Run it: `python3 build_reference.py && python3 generate.py && python3 characterize.py`

## Reference package (also the handoff artifact)

`references/lb_opamp_1_1/` separates what a fault may touch from what it may not:

| File | Role |
|---|---|
| `dut.spice` | the DUT `.subckt` only — **mutable** (connectivity, structural faults) |
| `params.cir` | DUT device sizing — **mutable** (parameter faults) |
| `testbench.cir` | testbenches, supplies, stimulus, loads, `.control` — **protected** |
| `evaluator.py` | runs ngspice 45.2, emits metrics as JSON — **protected** |
| `spec.json` | visible specs, limits, conditions — **protected**, disclosed to the agent |

The shipped deck had the DUT and its testbench in one file, so a fault could not be scoped safely. Splitting them is behaviour-preserving: after the split the reference reproduces the stage-3 qualification **exactly** (gain 62.102 dB, UGF 194465818.763 Hz, PM 62.445 deg, swing 1.472 V at 1.8 V / 27 C).

## Retention protocol (proposal II-B), enforced per candidate

1. the reference passes every visible spec at all nine conditions (checked first; generation aborts otherwise),
2. the faulty netlist still **simulates** but measurably **fails** at least one spec,
3. reversing the recorded patch restores the reference **byte-for-byte** (SHA-256) and it passes again,
4. the instance is distinct from those already retained.

Patches reuse the existing tested primitive in `dataset-pipeline/patches.py` (`make_patch`/`apply`, hash-checked both directions) rather than a reimplementation. New operators added here: pin swap, rewire-to-another-net, device removal, complementary device-type swap, `.param` scaling, and matched-pair breaking.

## Results — 6 retained of 9

| Instance | Category | Method | Target | Fails | Conditions failing |
|---|---|---|---|---|---|
| rb3-conn-output-gate-drain-swap | connectivity | rule-based | `XNormalTransistorNmos3` drain<->gate | all 4 specs (gain −247.9 dB) | 9/9 |
| rb4-struct-remove-diode-load | structural | rule-based | `XDiodeTransistorNmos1` removed | all 4 specs (gain −163.6 dB) | 9/9 |
| fz3-structural | structural | fuzzed | `XNormalTransistorPmos8` removed | all 4 specs (gain −198.9 dB) | 9/9 |
| fz2-parameter | parameter | fuzzed | `param_mNormalTransistorPmos6` x10 | phase margin only (19.3 deg) | 9/9 |
| fz4-parameter | parameter | fuzzed | `param_wDiodeTransistorPmos2` x4 | UGF only (66.6 MHz) | 9/9 |
| fz1-parameter | parameter | fuzzed | `param_mNormalTransistorPmos6` x0.1 | UGF only (95.6 MHz, 4.4% below limit) | **6/9** |

Difficulty spans a useful range: three catastrophic faults that kill the amplifier outright, two single-spec faults with the other three specs still healthy, and one (`fz1`) that is both single-spec and **condition-dependent** — it passes at three of nine corners, so nominal-only checking would miss it.

## Rejections — all three are correct

- `rb1-param-input-width` (input pair width x0.2) — **simulates and still passes everything**: gain 60.5 dB, UGF 130.6 MHz, PM 73.5 deg, swing 1.45 V. A 5x narrower input pair lowers transconductance, which drops UGF and *raises* phase margin, but crosses no limit.
- `rb2-param-break-input-match` (break the matched input pair, x0.3) — also still passes. **This exposes a real spec-coverage gap**: input-pair mismatch shows up chiefly as input-referred offset, and none of the four visible specs measures offset. A mismatch fault is undetectable under this contract. Adding a Vos or CMRR spec would make a whole fault family reachable.
- `fz5-parameter` — genuine infrastructure rejection: `could not find a valid modelname`, no AC data, empty netlist. The mutation pushed a device geometry outside the model's valid range. Correctly rejected rather than counted as an electrical failure.

## Two corrections made during this run (disclosed)

1. **Evaluator taxonomy was wrong.** It first marked any non-finite metric as an infrastructure failure, which rejected the three best faults: a dead amplifier has no 0 dB crossing, so UGF and phase margin are legitimately absent. That is an *electrical* result, not a simulator error. `simulation_ok` now means "the simulation ran and produced data"; absent metrics are passed to the spec check as failures. Only `could not find a valid modelname`, empty netlist, non-convergence and singular-matrix are infrastructure rejections.
2. **The shipped testbench leaked the fault location.** Its `write result_op.raw` line probed individual DUT devices by name, so removing a device made the testbench itself print `no such device or model name ... xdiodetransistornmos1` — naming the faulty element to the agent. Those per-device probes are stripped; `build_reference.py` asserts none remain.

## Specs were tightened, and why

Stage-3 limits (gain>40 dB, UGF>10 MHz, PM>45 deg, swing>0.5 V) were *selection* thresholds for admitting many sized points. For a 62 dB amplifier they leave about 22 dB of slack, so genuine faults pass them. The contract is now a tolerance band below the reference's own verified worst case across all nine conditions, with stated margin: gain>55 dB (worst 61.0), UGF>100 MHz (worst 164), PM>55 deg (worst 60.7), swing>1.0 V (worst 1.23).

**Disclosure:** the basis for the limits (reference worst case minus margin) is independent of any fault, and they were frozen before the generation run that produced these instances. But the *decision to tighten* was prompted by observing that the loose limits swallowed faults in an earlier run. Both facts belong in the report.

## Limitations

- **One circuit of twelve.** The other eleven have no instances. This is the pipeline proven end-to-end, not the dataset.
- Combined (multi-fault) instances are not implemented; the proposal defers them until single faults are validated, which this run now establishes.
- Fault screening uses nominal 1.8 V / 27 C; the 9-point grid is run afterwards for characterisation. A fault that fails *only* at a corner and passes nominal would currently be rejected at the screen.
- 6 instances for one design against the proposal's target of about 3 rule-based plus 2-3 fuzzed per design, but only 2 of the 4 rule-based candidates survived, so the rule-based operator set needs more aggressive defaults.
- Difficulty labels are not assigned; the `grid` field (conditions failing) is the raw material for them.
