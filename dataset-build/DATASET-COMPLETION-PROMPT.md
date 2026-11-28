# Execution brief: complete the Part 1 fault dataset

Standing brief for finishing the debugging dataset. Read `stage4-faults/README.md` first — it
records the pipeline that already works and two bugs that must not be reintroduced.

## Goal

A frozen dataset of ~60 verified fault instances across **10 reference circuits**, covering all
four proposal families, with a development/held-out split that no related design straddles.

## Scope decision (recorded)

Drop `tinywhisper_mfb_lp` and `rburt_bias_generator`. They are the two highest-effort circuits to
repackage AND the only two qualified on a narrow ±5% supply, 17–37 °C grid with limits chosen after
exploration. Dropping them leaves **10 circuits (proposal allows 8–12)**, keeps all four families on
both sides of the split, and makes **every** retained circuit one qualified on the full 9-point grid.
This raises evidence quality; it is not a convenience cut.

## Invariants (do not relax)

1. No fault is generated for a circuit until its reference passes every visible spec at all nine
   conditions. `generate.py` aborts otherwise.
2. A fault is retained only if: the faulty netlist **simulates** but measurably **fails** ≥1 spec,
   reversing the patch restores the reference **byte-for-byte** (SHA-256), and it is distinct.
3. Parse errors, non-convergence and no-op mutations are rejected and recorded with the reason.
   They are never counted as electrical failures.
4. Faults go only in DUT-owned files. Testbenches, supplies, stimuli, loads, models, `.control`
   blocks, graders and hidden tests are protected.
5. Visible specs are a **tolerance band below the reference's own verified worst case** across all
   nine conditions, with stated margin, frozen before generation. Selection-grade limits (gain>40 dB
   for a 62 dB amp) leave ~22 dB of slack and let real faults pass — Stage 4 proved this.
6. Agent-visible material never contains the pre-fault line, reference content or hidden-test fields.

## Spec rule (uniform, so limits are not hand-tuned per circuit)

From the stage-3 verified worst case over the 9-point grid:
`gain_dB: worst − 6`, `ugf_Hz: worst / 1.6`, `pm_deg: worst − 5.7`, `swing_V: worst − 0.23`.
Reference-type circuits use their own metric set with an equivalent documented band.

## Known defects to fix while doing this

- **Numeric-formatting leak** (found in the 28 Nov pilot): a mutated parameter can be identifiable
  by its formatting rather than its electrical effect. Write mutated values in the surrounding
  file's style.
- **Rule-based operators are too gentle**: only 2 of 4 survived on `lb_opamp_1_1`. Use stronger
  default perturbations.

## Work, in order

| Phase | Circuits | Work |
|---|---|---|
| 1 | — | make `build_reference.py` / `generate.py` config-driven, not hardcoded to one circuit |
| 2 | `lb_opamp_8_7/33_7/47_9/43_9` | identical structure to the working one; machinery carries over |
| 3 | `fan_smc` | clean `.subckt`, but measurements live in `.control` — needs its own extractor |
| 4 | `filter_F1`, `filter_F2` | split inline decks into DUT/testbench; filter evaluator (f−3dB, attenuation, f0, Q) |
| 5 | `bias_B1`, `ref_R1` | flat decks — define a DUT boundary; evaluators for current, Vref, TC, startup |
| 6 | all | combined (multi-) faults, difficulty labels, freeze with checksums |

## Output

`stage4-faults/references/<id>/` per circuit and `stage4-faults/instances/<id>/instances.json`.
Record yield and every rejection reason. Report what failed plainly; do not claim coverage that was
not measured.
