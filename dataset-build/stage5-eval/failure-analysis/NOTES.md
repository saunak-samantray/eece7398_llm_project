# Trial 1 failure analysis — reviewed notes

Hand-written interpretation of the cases in `cases.csv` and the alternative repairs in
`SUMMARY.md`. `failure_analysis.py` produces the labels and evidence and never edits this file.
Every claim below was checked against the run's final netlist (`trial1-runs/<run>/workspace`),
the hash-verified faulty netlist (`dataset-release`), the reference, and the agent's own
diagnosis records. Status: drafted, awaiting team review.

## The six cases

### `fan_smc/fz5-parameter` — the only task that defeated two conditions
Fault: `MOSFET_0_8_L_BIASCM_PMOS` 1 → 10 in `params.cir`, on a `+` continuation line. Faulty
circuit fails gain, UGF and phase margin at nominal.

- **A — budget exhaustion, incorrect localization, no recovery.** Timed out at 900 s with no
  diagnosis and no edit; the final netlist is the faulty one.
- **B — budget exhaustion, incorrect localization, partial recovery.** First blamed `xm4`'s
  multiplier, then reverted that and cut `CURRENT_0_BIAS` 60u → 6u. That brought gain and UGF back
  at nominal but not phase margin, and every point still fails. Never named the faulted parameter.
  Timed out after 2 edits and 3 simulator calls.
- **C — verified, but right fix for the wrong first reason.** Same wrong first guess as B (`xm4`).
  Its second diagnosis named `MOSFET_0_8_L_BIASCM_PMOS` exactly and set it back to 1, reverting the
  `xm4` change. The saved candidate passes all checks; the run then timed out.

Reading: a single length parameter shared by eight devices, on a continuation line, is hard to
find by reading. C reached it through simulation feedback; this is the one task where the
simulator plausibly changed the outcome.

### `lb_opamp_47_9` connectivity — right device, wrong terminal (A on `cb3-combined`, C on `fz6-connectivity`)
Fault: `XDiodeTransistorNmos4`'s **bulk** moved from `sourceNmos` to `outSourceVoltageBiasXXnXX1`
(`cb3` adds the removal of `XNormalTransistorPmos15`).

Both agents saw that Nmos4 is the only device whose bulk differs from its source, and concluded
the **source** had been moved, so they rewired the source to match the bulk. The injected change
was to the bulk. The result is still broken: gain, UGF, phase margin and swing fail at all nine
points. A on `cb3` also restored `XNormalTransistorPmos15` correctly. Labels: invalid
connectivity, plus partial recovery for A (one of two parts fixed).

The netlist alone cannot say which terminal moved — a bulk/source mismatch reads the same either
way. Only simulation can settle it, and **for C the simulator was broken on this circuit**. C's
own diagnosis records it: after the repair, `simulate.py` reported every metric as "not
measurable"; C re-ran the unmodified faulty netlist as a control, got the same, concluded "the
simulator carries no signal either way" and kept the repair on structural evidence. This is the
nominal-point defect in the validity audit (`simulate.py` requests `1.89_27`, the quick evaluator
returns `1.8_27`). This failure is a direct consequence of that defect, not of the feedback format.

Scoring note: the diagnosis cross-tab counts both runs as "wrong fix, right reason" because the
device was named. For connectivity faults, naming the device is not the same as finding the
fault; the report should say so.

### C on `lb_opamp_43_9/cb1-combined` — matched the pair in the wrong direction
Fault: two width scalings, `param_wNormalTransistorNmos11` ×0.1 and `param_wNormalTransistorPmos17`
×0.05.

C restored `Nmos11` correctly. For the second part it noticed `Pmos17` (9.75) and `Pmos18` (194.96)
are a pair, took the faulty `Pmos17` as correct, and shrank the healthy `Pmos18` to 9.75 to match.
The pair is matched again, so nominal passes and offset and supply current pass, but gain fails at
5 of 9 points (all of 1.62 V, and 125 °C at 1.8 V and 1.98 V), and UGF at three. The hidden corner
check (H1) caught it. Timed out after 2 edits and 2 simulator calls. Labels: budget exhaustion,
partial recovery.

This is the closest trial 1 comes to a masking repair: it changed a healthy device to restore a
symmetry rather than undoing the fault, and only the hidden corners rejected it.

## Alternative repairs

`failure_analysis.py` flags any verified run whose fault is not restored. Two patterns are the same
circuit written differently and are now classed as **equivalent**:

- `fan_smc/fz1-structural`, A/B/C — the deleted capacitor `C0` was re-added with its two terminals
  in the opposite order. A capacitor is symmetric; same circuit.
- `filter_F2_tow_thomas/fz2-structural`, A/B/C — the deleted resistor `Rq1` was re-added as
  1,591,549 Ω against the reference 1,591,550 Ω (0.00006%), presumably recomputed rather than
  recalled.

One is a genuine alternative repair:

- **C on `bias_B1_beta_multiplier/cb3-combined`.** Fault: `XM3` width 16 → 1.6 plus `Rkick` rewired
  so one terminal sits on a node named `sky130_fd_pr__res_high_po_1p41`. C restored `XM3` and left
  `Rkick` miswired, and the run passed every visible and hidden check. `Rkick` is the start-up
  ("kick") resistor, so the likely reason is that no check exercises start-up — **to confirm with
  Saunak**. Either way the grader cannot see that part of the fault, so this instance behaves as a
  single fault. Benchmark limitation to disclose.

## Findings for the report

1. **One failure is caused by the harness, not the agent.** C on `47_9/fz6` diagnosed that its
   simulator was returning nothing and was right. Any A/B/C comparison on `lb_opamp_47_9` measures
   that defect.
2. **Connectivity faults on a terminal can be ambiguous on the page.** Twice, an agent named the
   right device and moved the wrong terminal. Distinguishing the two needs simulation.
3. **No masking among the 151 verified runs.** Apart from equivalent re-entries, one verified run
   left part of the fault in place (`bias_B1/cb3`, C), and that part is undetectable by the grader.
   The near-masking repair (`43_9/cb1`, C) was rejected by the hidden suite, which is the suite
   doing its job.
4. **Budget exhaustion is involved in 4 of the 6 cases** (all timeouts; none used 5/5 edits or 5/5
   simulator calls), so the time limit, not the edit or call budget, is what binds.
