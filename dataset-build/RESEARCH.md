# Part 1 dataset: source research and selection strategy

Date: 2026-11-27. Scope: how to build the Part 1 debugging dataset from open sources, and which circuits are worth using. Evidence is labelled **[local]** (inspected in this project folder), **[web]** (search result, not independently verified by opening the paper) or **[claim]** (taken from an earlier project document, not rechecked today).

## 1. What the dataset must satisfy

From the course topic PDF and the revised proposal (`EECE7398_Final_Project_Proposal_Changes_1_to_5.pdf`):

- 8–12 reference circuits, sizes to follow the instructor's later announcement. Practical, not toy, circuits. Families: active filters, multi-stage amplifiers, a two-stage op-amp, bias/reference circuits.
- Every reference must pass electrical checks (nominal plus small supply/temperature variations) **before** any fault is injected.
- Faults: connectivity, structural, parameter (rule-based, about 3 per design), plus seeded fuzzed faults (2–3 per design), all stored as reversible patches.
- Keep an instance only if: reference passes, faulty netlist simulates but measurably fails a spec, patch reversal restores a pass, and it is distinct from other tasks.
- Roughly one-third development, two-thirds held-out, split by design family so variants and related designs never straddle the split. (This line read the other way round until 30 November 2026 and is where the inverted split originated; the proposal says development about one-third.)
- Hidden tests authored separately (by a different team member) and frozen before agent runs.
- Named sources in the proposal: Open-Source Analog Circuit Sizing Benchmark Suite (jialinlu), SGAnalog, LOADBench (extra amplifiers), SKY130 models. Analog Design Bench is methodology only.

## 2. Candidate sources

| Source | What it gives | Simulator / PDK | Scale | Fit for us | Main risks |
|---|---|---|---|---|---|
| **Sizing Suite** (jialinlu/opensource-analog-circuits) [local] | 31 parameterized circuits with JSON specs and regex metric parsers: 20 AnalogGym-derived SKY130 amplifiers (3-stage compensation topologies), 5 LDOs, bandgap, POR, VCO, LP op-amp, charge pump, PTM op-amps | ngspice, SKY130 or PTM | Local checkout, tiny | **Best primary source.** Ready testbenches with `.meas` and spec limits. 3-stage amps are real multi-stage, non-trivial, 29–42 subcircuit instances each | Most per-circuit licenses say "original repository license" and must be traced; 3-stage amps share one template, so they are ancestry-related and must stay on one side of the split; the earlier fan_smc corner test hit a gain issue at low supply [claim] |
| **AnalogGym** (CODA-Team, ICCAD'24) [web] | Origin of the amplifier and LDO netlists. 30 topologies, but only 22 (16 amps, 6 LDOs) have ngspice/open-PDK support | ngspice + SKY130 | 22 usable | Upstream for provenance and license of the suite's amplifiers | Needs license check on the upstream repo; mostly sizing-oriented, not fault-oriented |
| **SGAnalog** [web, local] | Real Tiny Tapeout analog blocks with author testbenches. 273 distinct designs, 55-pair simulation demo set with ngspice 45.2 and SKY130; Apache-2.0 claimed | ngspice 45.2 + SKY130 | 55 demo pairs; our subset 8 | The only source of **active filters** and a real **bias generator**; real tapeout provenance | Some exports need hierarchy reconstruction; no numerical specs for many; held-out screening already observed |
| **LOADBench** [web] | 100+ op-amp topologies (1/2/3-stage) in SKY130, each with an ngspice testbench and NSGA-II sizing data; Zenodo DOI 10.5281/zenodo.21759759, scripts at FilipeAz/LOADBench-Scripts | ngspice 44.2 recommended | About 40 GB compressed, about 110 GB unpacked | Large pool for extra multi-stage amps and a better held-out set; sizing data gives many valid operating points | Download size; ngspice version differs from ours; license not confirmed |
| **AMPICBench** [local] | Op-amp and bias circuits with stability testbenches | ngspice | 3 decks checked locally | Good stability measurements | **CC BY-NC 4.0** (non-commercial), per local notes, and the web search did not locate the project, so provenance is unconfirmed; model multiplier warnings |
| **hanky2397/schematic_images** [claim] | Schematic image to HSPICE netlist pairs | HSPICE | Unknown | Textbook-style circuits | HSPICE conversion work; listed in the topic PDF only |
| **Analog Design Bench** [web, claim] | Hours-long design tasks, isolated electrical tests | Open tools | 50 tasks | Methodology reference for hidden tests and grading | Not a netlist source. Search did not return its repo page |
| **Textbook circuits written by us** | Sallen-Key, MFB band-pass, cascode and Wilson mirrors, beta multiplier | ngspice + SKY130 | Unlimited | Fills filter and reference-family gaps if sources fail; proposal permits it with provenance | Easier circuits; use only to fill gaps |

Related work found by search [web] (not circuit sources, useful for the report): NetlistBench (LLM reliability in SPICE netlist manipulation), SPICED (LLM detection of syntactic bugs in A/MS netlists), AnalogPortBench, Analog-DB (it re-verified amplifier entries for stability and flagged dead, unstable or marginal ones, which supports our requirement for qualified references). I found no independent record of a circuit-fault-injection benchmark with verified recovery on analog netlists, which supports the contribution claim, but this is a thin search and should not be written up as a literature survey.

**Could not verify.** A search for VERA (the circuit-repair paper in the topic PDF) returned nothing relevant, so its dataset design is known to me only from the topic PDF text. Read it directly from the OpenReview link before citing details.

## 3. Local screening evidence (stage 1)

Static inventory of the Sizing Suite [local, `stage1-screen/`]: 20 AnalogGym-derived SKY130 amplifiers (alfio_raffc, amp_nmcf, fan_smc, hoilee_affc, leung_dfcfc1/2, leung_nmcf, leung_nmcnr, peng_acbc/iac/tcfc, qu2017_azc, ramos_pfc, sau_cfcc, song_dacfc, yan_az, ...) with 26–42 subcircuit instances and 7–9 capacitors each; 5 LDOs (24 MOSFETs each, 11–31 subcircuit instances); sky130_bgr (35 instances); sky130_por, sky130_vco, sky130_ldo; PTM op-amps; plus simple circuits (bjt_ce_amp, chargepump, ota_iitb, 5T-style OTAs) that are smoke-test grade only. See `stage1-screen/screen-results.json` for default-point simulation results (section 6).

## 4. Selection criteria

1. **Qualifiable**: runs warning-free in our pinned ngspice and SKY130, with numeric specs that pass at nominal and 3 supply by 3 temperature points with margin.
2. **Non-trivial**: transistor-level, at least 8 active devices or 3 stages, and more than one coupled spec (gain, bandwidth, phase margin, reference voltage, regulation, etc.).
3. **Faultable**: enough distinct injection targets (components and nets) inside a clearly bounded DUT, with testbench, supplies, load and stimulus protected.
4. **Fault-sensitive**: single faults of each category produce a measurable failure on at least one spec.
5. **Traceable**: pinned upstream revision, license that permits use for a course project and redistribution of netlists, or an explicit note if redistribution is not allowed.
6. **Family balance**: at least one filter, one multi-stage amp, one two-stage op-amp and one reference/bias circuit, then fill to 10–12.
7. **Ancestry-aware**: circuits from the same template or same upstream author form one group on one side of the split.

## 5. Recommended pool shape (to be confirmed by screening and your answers)

| Family | Preferred circuits | Source |
|---|---|---|
| Multi-stage amplifiers | 3 to 4 of the 3-stage compensation designs, from at least two distinct compensation schemes (fan_smc, leung_nmcf or dfcfc, song_dacfc, peng_tcfc) | Sizing Suite / AnalogGym |
| Two-stage op-amp | sky130_lp_opamp, SGAnalog opamp_1, a LOADBench 2-stage if added | Suite, SGAnalog, LOADBench |
| Bias/reference | sky130_bgr, SGAnalog rburt bias_generator, one LDO (a regulator uses a reference and error amplifier, so it is a rich debugging target but it is outside the named four families) | Suite, SGAnalog |
| Active filter | TinyWhisper third-order MFB low-pass, filter22M | SGAnalog |

That pool is about 10 to 12 circuits and avoids basic circuits. Ancestry groups: AnalogGym 3-stage amps together; SGAnalog devinatkin (filter22M and opamp_1) together.

## 6. Stage-1 results

Run: all 34 suite circuits, default design point, disposable copies, system ngspice 42, suite parser and spec limits (`stage1-screen/screen_all.py`, `screen-results.json`). All 34 exited 0 and none timed out. This is a screen, not qualification. The suite's own `baseline_results_analoggym.json` reports the same default values for the circuits I compared (e.g. alfio_raffc gain -15.37), so the screen reproduces upstream.

| Group | Result at default point |
|---|---|
| Meet all configured specs | fan_smc (gain 69.9 dB, UGF 2.08 MHz, PM 81 deg), song_dacfc (90.3 dB, 1.16 MHz, 89 deg), qu2017_azc (97.9 dB, 2.02 MHz, 61.9 deg), sky130_lp_opamp (72.8 dB, 844 MHz), sky130_bgr (0.738 V), ldo_tb, plus simple ones (sky130_vco, sky130_por, bjt_ce_amp) |
| Gain and UGF pass, phase margin fails | amp_nmcf (44 deg), leung_dfcfc2 (57.7), peng_acbc (62, but UGF 0.69 MHz fails), peng_iac (1.9), sau_cfcc (12.7), hoilee_affc (8, UGF fails) |
| Negative or implausible phase margin | leung_dfcfc1, leung_nmcf, leung_nmcnr, peng_tcfc, ramos_pfc, yan_az (about -19 to -96 deg). Likely unsized defaults, or a phase-unwrapping artifact in the suite parser (earlier notes flagged this for qu2017_azc and song_dacfc); needs checking before drawing conclusions |
| Broken at default | alfio_raffc (gain -15 dB, no UGF), PTM and OTA decks (no model or warning-heavy), ldo_1/2/simple/folded_cascode (output near 0 V or negative, no PM), sky130_ldo (vout 2.0 reported as fail), chargepump |

Warnings: the three-stage amplifiers show 2 to 4 matched diagnostic lines each, ldo_tb and sky130_por show 10 (capped). Contents were not inspected yet.

What this means:

1. **Only about 8 of the 34 circuits are ready as references.** Of the multi-stage amplifiers, just fan_smc, song_dacfc and qu2017_azc pass as shipped. These three are the real, non-trivial starting set.
2. **The other 3-stage amplifiers can probably be used, but need sizing.** Their checked-in values are optimizer starting points, not tuned designs. Options: run the suite's GA/BO with its design variables to reach a passing point, or use AnalogGym's published sized values. Either is a project-defined reference and must be documented as such. This costs time (about 20 s per simulation).
3. **The LDOs are not usable as-is.** Treat them as stretch circuits.
4. **Filters and the SGAnalog bias cell are not in this suite**, so they come from the SGAnalog work already in the folder (TinyWhisper filter, rburt bias generator passed 38 development checks under ngspice 45.2).
5. **Simulator caveat.** These numbers use ngspice 42; qualification must be redone in the pinned ngspice 45.2. The earlier note that fan_smc fails gain at 1.71 V supply [claim] suggests corner checks will remove some circuits that pass nominally.

Current realistic pool: fan_smc, song_dacfc, qu2017_azc, sky130_lp_opamp, sky130_bgr (amps and reference), TinyWhisper filter and rburt bias (SGAnalog), opamp_1 and filter22M (SGAnalog, need open-loop and source limits), plus sized variants of two or three more AnalogGym amplifiers. That reaches 10 to 12 only if the sizing step works.

## 6b. LOADBench added (2026-11-27)

Record: Zenodo 10.5281/zenodo.21759759, license **CC-BY-4.0**, open access; paper arXiv 2610.21591 (MLCAD 2026). Scripts: https://github.com/FilipeAz/LOADBench-Scripts at commit `03cc45620afbbbee19652d83d625f26f3368d951` (no license file listed by the GitHub API; check before redistributing the scripts).

Downloaded to `dataset-build/loadbench/` with the user's approval: `AllCombinedTestbenches.zip` (0.3 MB, md5 matches Zenodo), `reduced_sky130_combined.zip` (0.6 MB, md5 matches), the scripts repo, and `TopologySelectionAndInverseSizingBenchmark.zip` (5.1 GB; the download stalled at 449 MB and the partial file is unusable. Needed files were instead pulled by HTTP range request into `loadbench/extracted/`; see `stage3-qualification/QUALIFICATION-2026-11-27.md`).

Findings from the testbenches [local]:
- 101 combined testbenches: 31 one-stage, 44 two-stage, 18 three-stage, 8 symmetrical op-amps, all SKY130 (lvt devices).
- Each `.cir` defines the op-amp as its own `.subckt` and the testbenches (unity-feedback transient, open-loop AC for gain, unity-gain frequency, phase, PSRR, CMRR, output-swing DC) outside it. This is a clean DUT boundary, which is what the fault-injection rules need. Sizing lives in a separate `params.cir`.
- A typical two-stage DUT has 17 transistors plus a compensation capacitor.
- The dataset ships NSGA-II Pareto-optimal sizings (FinalPOF CSVs) per topology. These can supply known-good sizing points, which addresses the unsized-defaults problem found in the Sizing Suite screen. Specs are not stated, so limits will be `project-defined` and derived from the measured Pareto front.
- Tested flow uses ngspice 44.2; ours is 45.2 and `.spiceinit` may need `set filetype=binary` if measurements read 999999999999.
- Full per-family archives (one-stage 8.2 GB, two-stage 15 GB, three-stage 7.3 GB, symmetrical 3.3 GB) were not downloaded.

## 7. Open questions for the team

Listed in the chat reply. The execution prompt is `PROMPT.md`.

## Sources

- LOADBench: https://arxiv.org/pdf/2610.21591
- AnalogGym: https://arxiv.org/html/2409.08534v1 and https://coda-team.github.io/AnalogGym
- SGAnalog: https://arxiv.org/pdf/2610.03934
- Long-Horizon Analog Design Bench: https://arxiv.org/pdf/2609.33356
- NetlistBench: https://arxiv.org/pdf/2608.12197
- SPICED: https://arxiv.org/pdf/2408.16018
- Analog-DB: https://arxiv.org/pdf/2609.01286
- Sizing Suite local README: `setup-2026-11-22/opensource-analog-circuits/README.md`
