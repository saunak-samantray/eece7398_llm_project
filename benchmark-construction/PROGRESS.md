# EECE 7398 benchmark construction: steps 1–5

## Executed task prompt

Review the proposal, select eight practical source candidates with traceable provenance and suitable family coverage, determine defensible electrical specifications and test conditions from source evidence, independently check references at nominal and prescribed corners, and only after a reference passes, implement seeded reversible rule-based and fuzzed faults and retain distinct simulated failures that restore on reversal. Record every result, rejection, uncertainty, dependency, and verification command. Do not invent source requirements or describe a simulator exit as electrical qualification.

## Current result (2026-11-22)

Eight specific SGAnalog demonstration pairs were screened by `screen_candidates.py`; machine-readable records and complete logs are under `screening-output/`. This is a shortlist, NOT a final eight-design dataset. The selected set does not yet cover two confirmed active-filter designs or confirmed distinct multi-stage and bias/reference families. `opamp_1` and `filter22M` share source project and hierarchy; group related designs together for the eventual split. Other designs may also share designs or hierarchy; audit before selection and splitting. Upstream class labels and reported device counts are not proof of topology.

Native screen used system ngspice 42+ds-3build1 and the other sizing benchmark's local SKY130 tree. Source decks were copied into temporary directories; only container PDK prefix was changed in each copy; SHA-256 hashes of source and adapted files are recorded. SGAnalog pinned environment uses ngspice 45.2 and a different, unverified SKY130 model tree. No claims of numerical equivalence to upstream are made. The source tasks metadata was used to map each selected pair; upstream specs may apply to a full chip or different operating condition and are not automatically individual DUT requirements. Simulator screen checks exit, data rows and warning/error words; it is not a full SPICE correctness check.

- `filter22M`: exit 0, transient 10268 rows, AC 61 rows, no matched warnings/errors. AC results written to the same upstream raw filename as the transient data, so do not assume the raw file contains both analyses.
- `opamp_1`: exit 0, 10016 rows, no matched warnings/errors. Existing waveform inspection is not a gain/bandwidth or corner verification.
- `diff_amp`: exit 0 but negative model-parameter warnings; investigate against PDK and simulator before selection.
- `ota_n`, `nauta_ota`, `mirror_n`, `mirror_p`: analyses returned rows, but interactive `plot` commands were ignored in batch and the decks wrote no raw data. Need a separate instrumented testbench/measurement wrapper and compare with the original; do not mark as a functional pass.
- `ibias_10nA`: exit 1 due to missing `sky130_fd_sc_hd.spice` include in this local PDK tree.

All eight are electrically UNQUALIFIED. No final numeric thresholds or tolerances have been asserted, no reference has passed required nominal/corner checks, and no faults or instances have been generated. This respects the earlier explicit instruction not to begin fault generation before a valid baseline. Two clean simulator exits are not evidence that the analog design meets any project specification.

## Source specification audit

`sganalog-original-opamp/docs/opamp_1_design.md` gives design targets including unity-gain frequency >= 50 MHz and DC gain >= 5000; `docs/info.md` describes a design target around 50 MHz and a 5 pF load, and notes transistor sizing was adjusted after the design. These are source design targets, not verified achieved limits for the provided closed-loop transient testbench. A suitable independent AC testbench, actual measured crossover, DC gain, stability, margin, corner ranges and criteria are needed before qualification. The SGAnalog metadata also contains whole-system oscillator and filter specs; do not attribute those to `opamp_1` itself. For candidates whose metadata says null, derive requirements from primary source documentation or explicitly label and justify project-defined task requirements; never misstate them as author specifications.

## Remaining work in steps 1–5

1. Obtain and review pinned original source documentation for each candidate; document license, circuit role, external port contract, dependencies and circuit-family suitability. Identify a second defensible active filter or document that SGAnalog cannot fill the family and use another proposal-approved source. Confirm instructor's dataset-size requirement and the final proposal snapshot.
2. Define fixed inputs, loads, numerical acceptance limits and relevant analyses per circuit. Distinguish author-stated requirements from explicit project-defined targets. Establish simulator and PDK provenance, model hashes and version compatibility. Use AC/DC/transient instrumentation as appropriate.
3. Measure each reference across chosen supply/temperature conditions with defensible guard bands; perform independent reference checks. Investigate all anomalous warnings and compare against a known environment. Only label a reference qualified after its specified checks pass.
4. Implement component-aware, seeded, reversible JSON mutations with protected testbench/models, one operator at a time before combined fuzzing. Validate against supported syntax and device semantics; malformed and convergence-failed attempts are rejects.
5. Retain unique cases only when reference passes, faulty candidate simulates and fails a specified measurement, and exact reversal restores the passing reference. Store complete provenance, patches, seeds, measurements, logs and rejection reasons. Target approximately 3 rule-based plus 2–3 fuzzed cases per reference, not a guarantee.

Reference/solution and fault records must not be exposed to future agents; independent hidden tests are a later separate step and must be frozen before any agent run. No autonomous agent evaluation or new installation was performed.

Re-run locally from this package: `python3 screen_candidates.py`. This overwrites screening logs, so copy them first if retaining a previous run; logs contain no waveforms. Full raw data is created in scratch and discarded. This script uses absolute project paths and requires Python 3 and system ngspice. Screening each deck is limited to 45 seconds and each output file to 100 MiB. Review scripts and model includes before use on external untrusted circuits.
