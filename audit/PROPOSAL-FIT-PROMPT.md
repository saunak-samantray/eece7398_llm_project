# Do the circuits fit the proposal?

One question: does the data we actually built match what
`docs/proposal-reference.tex` promised? Not "is it good" — "is it what we said".

## Rule

Check against **the proposal text itself**, quoted. Not against a later status
document, not against `audit/AUDIT-PROMPT.md`. Those are restatements, and a
restatement can drift. Where a restatement disagrees with the proposal, the
proposal wins and the drift is itself a finding.

## What to check

Each row: quote the proposal, measure the build, give a verdict of FITS,
DRIFTED or BROKEN.

| # | proposal claim | measure |
|---|---|---|
| F1 | 8–12 reference designs | count circuits |
| F2 | four families: active filter, multi-stage amp, two-stage op-amp, bias/reference | family of each circuit; also the specific topologies the proposal names |
| F3 | candidates from LOADBench, SGAnalog, Analog Design Bench, HF `hanky2397/schematic_images` | provenance of each circuit; which named sources actually contributed |
| F4 | measurable specs covering op point, gain, bandwidth, cutoff, Q, phase margin, swing, bias current, reference voltage, transient | spec table of every circuit; analyses in every testbench |
| F5 | references pass with margin at nominal and at small supply/temperature variation | the qualification grid |
| F6 | three fault categories, combined after singles | category counts |
| F7 | fuzzer operators: rewire to random net, log-uniform scale, delete, duplicate, retype, perturb model params, stack 1–3 | operator census; fault-count distribution |
| F8 | ~3 rule-based + 2–3 fuzzed verified faults per design | per-design, per-method counts |
| F9 | every instance: passing reference, measurably fails, reverses to passing, distinct | the verifier |
| F10 | rejections recorded; fuzzing yield reported per filter stage | rejection and acceptance tables |
| F11 | instance record stores identifier, provenance, family, netlists, models, category, count, method, affected elements and nodes, component count, **seed**, patch, specs, settings, measured outcomes | field census on the released record |
| F12 | split assigned **development about one-third, held-out about two-thirds**, before prompt tuning | instances and designs per split; which circuits any real agent run has touched |
| F13 | no design's variants cross the split | ancestry groups |
| F14 | hidden suite uses stimuli no feedback exposes, incl. transient step response when visible checks are AC/DC | hidden checks vs visible specs; which circuits each hidden check applies to |

## Output

`audit/PROPOSAL-FIT.md`. Lead with the verdict. For anything that does not
fit, say whether the honest fix is to change the data or to correct the
sentence in the report — and say which one costs less.
