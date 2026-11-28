# Stage 3 qualification, 2026-11-27

Run: ngspice 45.2 (`tools/ngspice-45.2`), pinned SKY130 open_pdks 54435919, tt corner, supply 1.62/1.8/1.98 V x temperature -40/27/125 C (9 points, `qualify.py`, `judge.py`, logs in `runs/`, tallies in `judge-results.json`). Process corners (ss/ff) and Monte Carlo NOT run. Limits for the amplifiers are the Sizing Suite's configured specs (label: suite-config, not original-author specs). Supply-range exceptions allowed by the user (2026-11-27); temperature exceptions not allowed.

| Circuit | Result | Verdict |
|---|---|---|
| fan_smc | Pass at 1.8 and 1.98 V, all temps. Worst: gain 63.98 dB, UGF 2.02 MHz, PM 74.0 deg. Fails gain at 1.62 V (19.7-27.4 dB). 0 warnings. | QUALIFIED, supply range 1.8-1.98 V |
| song_dacfc | Gain/PM pass; UGF 0.91-0.95 MHz at 125 C fails 1 MHz at every supply; 27 C margin ~16%. | NOT qualified (temperature failure; awaiting user decision) |
| qu2017_azc | PM 58-86 deg across points, fails at 2 points, 120 dB gain at 1.98 V/27 C; looks like phase-measurement artifact. | NOT qualified; fix PM measurement first |
| sky130_lp_opamp | PM ~0 (rad/deg units unclear), gain ~30 dB at -40 C. Too small to be non-trivial. | DROP |
| sky130_bgr | vref 0.704 V at 1.8 V/27 C (limit 0.7, 0.6% margin); 0.674 V at 1.62 V; drifts 0.77 to 0.62 V over -40..125 C at 1.8 V and by ~60 mV over the supply range. Not a flat reference. | NOT qualified (marginal, weak reference) |

Net: 1 of 5 qualified. Stage-1 results at ngspice 42 reproduce under 45.2 at nominal (fan_smc 69.9 dB / 2.08 MHz / 81 deg).
Caveat: supply range for fan_smc was set after seeing results (post-hoc), so it is not an independent limit.

---
# Update: second round (LOADBench + SGAnalog reuse), same day

Harnesses: `stage3-loadbench/lb_qualify.py`, `lb_robust.py`, `lb_judge.py`; results `lb-robust-results.json`, `lb-judge.json`; logs in `stage3-loadbench/runs/`. Simulator ngspice 45.2.
LOADBench designs (CC-BY-4.0, Zenodo 10.5281/zenodo.21759759) use the dataset's own continuous SKY130 model library (`loadbench/reduced_pdk`, zip sha256 2a593d73...a224ad7), NOT the pinned open_pdks tree: with the pinned binned models the sized points find no model. Only the needed files were pulled by HTTP range request; the 5 GB zip was NOT downloaded in full (the earlier partial file is truncated and unusable).
Harness check: for SimpleTwoStageOpAmp_SimpleOpAmp1_1 the sized point from FinalPOFfull.csv reproduces the dataset's published metrics (gain 48.627 vs 48.63 dB, UGF 795.55 vs 795.6 MHz, PM 57.35 vs 57.35 deg).
Specs (project-defined, fixed before the runs): two-stage gain>40 dB, UGF>10 MHz, PM>45 deg, output swing>0.5 V; three-stage gain>70 dB, UGF>1 MHz, PM>45, output DC margin>0.15 V.
Sized point per design = a row of the dataset's Pareto table chosen by a seeded search (first row passing at 1.8 V at -40 C and 125 C). **This selection used corner data, so the corner verdicts are not independent of it.** The 9-point sweep itself is a separate run.

| Circuit | Verdict | Worst case (all 9 pts) |
|---|---|---|
| LOADBench TwoStage OpAmp1_1 | QUALIFIED 1.62-1.98 V | gain 61.0 dB, UGF 164 MHz, PM 60.7, swing 1.23 V |
| LOADBench TwoStage OpAmp43_9 | QUALIFIED 1.62-1.98 V | gain 81.1, UGF 23.6 MHz, PM 56.0, swing 0.96 |
| LOADBench TwoStage OpAmp33_7 | QUALIFIED, recommend 1.8-1.98 V | 1.62 V/-40 C gain is 40.06 dB vs 40 limit (no margin); 1.8-1.98 V worst 44.2 dB |
| LOADBench TwoStage OpAmp47_9 | QUALIFIED 1.8-1.98 V (supply range) | fails swing (0.44 V) at 1.62 V/125 C |
| LOADBench TwoStage OpAmp8_7 | QUALIFIED 1.8-1.98 V (supply range) | gain 26.7 dB at 1.62 V/125 C |
| LOADBench ThreeStage x5 (1_1_4, 1_2_1, 47_2_pfc1, 54_2_1, 8_1_7) | NOT QUALIFIED | 0 of 30 sized points each (150 total) held a valid DC operating point at 125 C (145/150 stuck at a rail) and -40 C. Passes at 27 C only. Cause not diagnosed: could be real hot/cold behaviour at fixed 10 uA bias or a limit of my DC-feedback bench. |
| TinyWhisper MFB low-pass filter (SGAnalog) | QUALIFIED (development grade) | fresh rerun 2026-11-27 of `sganalog-selection/development-contracts/reproduce_fresh.py`: 38/38 checks pass; grid 1.71/1.8/1.89 V x 17/27/37 C only; limits chosen after exploration |
| rburt bias generator (SGAnalog) | QUALIFIED (development grade) | same 38/38 rerun; ~1.00 uA over the same narrow grid |
| fan_smc | QUALIFIED 1.8-1.98 V | (first round) |

Count: 8 qualified (5 two-stage, 1 three-stage amp, 1 filter, 1 bias). Target is 10-12.
Limits: LOADBench icmr/raw-write error lines in logs come from testbench sections our specs do not use; "3 diag lines" on some points are those lines, no model warnings were seen in the metric-bearing analyses (not exhaustively audited).
Family balance is poor: 5 of 8 are two-stage op-amps; only one filter and one bias cell, both with a narrower grid than the proposal's.
Ancestry: all five LOADBench designs come from one dataset/pipeline and share the testbench; their topologies differ, but keep them as one group per source if the split must be conservative.

---
# Update: third round (filters and bias), same day

Rejected as sources (checked, not run to completion): SGAnalog exports for most bias/filter candidates have missing DUTs (Sud-ana bandgap_1/2, mattvenn bandgap, devstdin bmbg, premiummayonnaise bias-net, Wulff PTAT, Lohan bandpass top level, Essenceia rc_filter, gfcwfzkm ptat). AsalGolmanesh `BGRwOpamp` (Apache-2.0, self-contained, 13 devices) was run under 45.2: floating gate node `VP` gives singular-matrix warnings, and vbgr collapses to 0.47-0.56 V at some temperatures (no working startup): **rejected** (`stage3-bias-filter/bgr_asal/`).

Project-authored circuits (standard textbook topologies; component values from design equations; scripts `stage3-bias-filter/filters.py`, `bias_bm.py`; results `filters-results-*.json`, `bias-bm-results.json`):
| Circuit | Spec (set before the run, derived from design equations) | Result on 9-point grid (1.62/1.8/1.98 V x -40/27/125 C) |
|---|---|---|
| F1: 4th-order Butterworth Sallen-Key low-pass, fc 1 MHz, 2 op-amps (LOADBench 1_1) | gain@10k in +-0.3 dB; f-3dB in 0.95-1.05 MHz; attenuation@5 MHz < -45 dB | QUALIFIED all 9: f-3dB 993-999 kHz, att -55.7 to -56.1 dB (theory -56), 0 warnings |
| F2: Tow-Thomas biquad, f0 50 kHz, Q 5, 3 op-amps (LOADBench 43_9) | BP peak gain 5-7 dB; f0 47.5-52.5 kHz; Q 4-6; LP dc gain -9..-7 dB | QUALIFIED all 9: peak 6.11-6.17 dB, Q 5.08-5.12, 0 warnings |
| B1: self-biased beta-multiplier reference + resistor-kick startup + 1x/2x outputs (12 devices, pinned PDK) | Iout1 5-20 uA; Iout2/Iout1 1.8-2.2; line ratio (1.98/1.62 V) < 1.15; startup from 0 V reaches 0.9x final within 20 us | QUALIFIED all 9: Iout1 8.0-12.3 uA, ratio 2.00, startup < 1.1 us, 0 warnings |

Honest notes on the design iterations (all disclosed): F2 first run at f0 = 200 kHz gave Q 6.5 because of finite op-amp GBW (spec unchanged, f0 lowered to 50 kHz); the first LP-gain spec (+6 dB) was my equation error (correct H_LP(0)=Rf/Rin=-7.96 dB, which the sim matches to 0.01 dB); the first Q measure was grid-quantised and was replaced by an interpolated -3 dB-edge measure; the B1 resistor length was tuned at nominal to give ~10 uA (design step). These are project-authored limits with no external source spec.
Ancestry: F1 contains LOADBench op-amp 1_1 and F2 contains 43_9, so each must sit on the same side of the split as its op-amp reference. LOADBench sizing is CC-BY-4.0; attribute it.

## Totals after the third round: 11 qualified references
Two-stage op-amps (5): LOADBench 1_1, 43_9 (full supply range), 33_7 (use 1.8-1.98 V), 47_9, 8_7 (1.8-1.98 V). Multi-stage amp (1): fan_smc (1.8-1.98 V). Filters (3): TinyWhisper (development grade), F1, F2. Bias/reference (2): rburt (development grade), B1.
Gaps: only one multi-stage (3-stage) amplifier; no real bandgap (the proposal's reference family is thin: 2 current/bias cells and no voltage reference); five of eleven are the same op-amp class; TinyWhisper/rburt used a narrower grid (+-5% supply, 17-37 C). No process-corner or Monte Carlo checks anywhere.

---
# Update: fourth round (bandgap voltage reference), same day

Scripts `stage3-bandgap/probe.py`, `bgr.py`; results `stage3-bandgap/bandgap-results.json`; logs in `stage3-bandgap/runs/`.

## Upstream defect found in the Sizing Suite `sky130_bgr`
Probing its operating point under ngspice 45.2 + pinned SKY130 showed the two PNP emitter voltages differing by **1.3 mV** where the stated 1:8 emitter-area ratio requires VT*ln(8) = 53.7 mV. Cause: the deck sets the ratio with `mult=8` on `sky130_fd_pr__pnp_05v5_W3p40L3p40`, but that subcircuit applies `mult` **only** to Monte-Carlo mismatch terms (`bf_mm`, `is_mm`, `xti_mm`, each `/sqrt(mult)`, and all three `_slope` params default to 0.0), while its internal `q` device carries no `area=` or `m=` parameter. The emitter area is therefore never scaled: all three PNPs are electrically identical, no PTAT term is generated, and the output is a bare VEB-like node. This fully explains the first-round result (vref 0.70 V, drifting -0.92 mV/K). Evidence: `stage3-bandgap/probe/probe.log`, PDK model file `libs.ref/sky130_fd_pr/spice/sky130_fd_pr__pnp_05v5_W3p40L3p40.model.spice`.

## R1: corrected bandgap reference (project-modified from the upstream topology)
Changes from upstream, each a deliberate design decision:
1. Q2 realised as **8 physically parallel PNP instances** instead of `mult=8`. Restores dVBE = 54.6 mV measured vs 53.7 mV theory.
2. Mirror devices lengthened (PMOS l=16 w=40 m=4; NMOS l=8 w=40 m=8, from l=2/l=1) to cut channel-length modulation. Line regulation over the full 1.62-1.98 V range improved 5.42% -> 1.88%.
3. R_B/R_A retuned to 8.00 (12 segments of l=10.25 um over 2 of l=7.8 um) for first-order TC compensation. Upstream ratio was 6.6. Tuned at 1.8 V/nominal only; specs were then frozen before the 9-point run.
4. Startup injection strengthened (xmp6 m=2 -> 8).

Specs frozen before the grid run: vref(27 C) in 1.10-1.22 V; TC < 100 ppm/C over -40..125 C; line regulation < 2% across the supply range; startup to 0.95*final < 250 us from a 0->vdd ramp; settled value within 2% of the DC value; zero unexplained diagnostics.

Result on the 9-point grid (1.8/1.89/1.98 V x -40/27/125 C): **QUALIFIED, 0 failures.**
| vdd | vref -40/27/125 C | span | TC | Iq | diag |
|---|---|---|---|---|---|
| 1.80 V | 1.1513 / 1.1568 / 1.1533 V | 5.64 mV | 30 ppm/C | 40.5 uA | 0 |
| 1.89 V | 1.1579 / 1.1618 / 1.1576 V | 4.17 mV | 22 ppm/C | 41.1 uA | 0 |
| 1.98 V | 1.1633 / 1.1664 / 1.1617 V | 4.65 mV | 24 ppm/C | 41.6 uA | 0 |

Line regulation 0.73-1.04% across 1.8-1.98 V. Startup reaches 0.95*final in 5.0-132 us at all nine points and settles to within 0.007% of the DC value every time.

**Documented supply range 1.8-1.98 V** (the exception the user approved on 2026-11-27). At 1.62 V the circuit is recorded as failing: TC degrades to 389 ppm/C because vref falls to 1.0714 V at -40 C (headroom loss), and the 1.62 V/-40 C startup transient did not reach the DC value within the window. That evidence is kept in `runs/q2_*_v1.62_*` and `bandgap-results.json` from the earlier full-range attempt.
Known weaknesses, not hidden: startup is slow at cold (132 us at 1.8 V/-40 C) because of the long-channel mirrors chosen for line regulation; raising the startup drive 16x only moved the worst corner 180->103 us, so the limit is the loop itself, not the injection. Line regulation (~5%/V) is far from production bandgap practice (<0.1%/V); a cascoded mirror or an op-amp-forced (Kuijk/Banba) core would fix it but costs headroom at low supply. A stray numeric line, `Error: ..., 2 out of range for ^` in `b.xrb3.brhrpoly_1p41`, appeared once in an earlier 1.98 V full-range run (SKY130 poly-resistor model expression overflowing at an intermediate solver iterate); it does not appear in any of the nine final runs, which report 0 diagnostics.
Provenance: topology from the Sizing Suite `sky130_bgr` (trace its upstream licence before redistribution); the corrections and all numeric limits are project-defined. Ancestry: keep R1 and the upstream `sky130_bgr` in the same split group.

## Totals after the fourth round: 12 qualified references
Two-stage op-amps (5): LOADBench 1_1, 43_9 (1.62-1.98 V); 33_7, 47_9, 8_7 (1.8-1.98 V).
Multi-stage amp (1): fan_smc (1.8-1.98 V).
Filters (3): TinyWhisper (development grade), F1 Sallen-Key, F2 Tow-Thomas.
Bias/reference (3): rburt (development grade), B1 beta-multiplier, **R1 bandgap**.
This meets the 10-12 target with all four proposal families represented. Remaining gaps: only one multi-stage (3-stage) amplifier; five of twelve are the same two-stage op-amp class; TinyWhisper/rburt rest on a narrower grid (+-5% supply, 17-37 C); no process-corner (ss/ff) or Monte Carlo checks anywhere; no faults generated yet.
