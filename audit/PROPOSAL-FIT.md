# Do the circuits fit the proposal?

Checked against `docs/proposal-reference.tex` itself, quoted, not against any
later restatement of it.

> **Revised 30 November.** Every claim in the first version was re-checked
> against evidence. Six were corrected: the cascode circuits were named from
> the role table, which covers only fault-touched devices, and were wrong
> (F2); the fuzzer drifts are now read from the generator source rather than
> from the faults that survived, which turned up a third drift (F7); the
> suggestion that the old audit was written from the Nov-27 status document
> is an inference git cannot settle, and is now labelled one (F12); and the
> split finding gained the measurement that matters most — held-out holds 3
> of the 19 hard faults (F12). One row is new (F15, budgets). Nothing in the
> original verdict changed.

## Verdict

**The circuits fit. The split does not, and the sources do not.**

Ten circuits, four families, specs and faults built the way the proposal said.
Two things are out of line with the text we submitted:

1. The development/held-out split was **inverted** — the proposal says about
   one-third development and we had built 61%. **Fixed on 30 November**, before
   any held-out run. See F12.
2. Three of the four named candidate sources contributed **nothing**, and one
   source we never named contributed a circuit.

Neither is a defect in the data. Both are sentences in the proposal that the
report has to correct, and one of them changes what Part 2 can claim.

| | fits | drifted | broken |
|---|---|---|---|
| count | F1 | | |
| families | F2 | | |
| sources | | | F3 |
| specs | F4 F5 | | |
| faults | F6 F9 F10 | F7 F8 | |
| record | | F11 | |
| split | F12 F13 | | |
| hidden tests | | F14 | |

---

## F1 — count. Fits.

> "We will begin with 8--12 reference designs"

Ten.

## F2 — families. Fits, unevenly.

> "four practical families: active filters ...; multi-stage amplifiers ...; a
> two-stage transistor-level op-amp; and biasing and reference circuits"

All four are present.

| family | circuits |
|---|---|
| active filter | `filter_F1_sallen_key_lp4`, `filter_F2_tow_thomas` |
| multi-stage amplifier | `fan_smc` |
| two-stage op-amp | `lb_opamp_1_1`, `_8_7`, `_33_7`, `_43_9`, `_47_9` |
| bias / reference | `bias_B1_beta_multiplier`, `ref_R1_bandgap` |

Half the dataset is one family. The proposal named three multi-stage
topologies (two-stage CS/CE, differential pair with gain stage, cascode) and
we built one circuit for the family. It named Sallen-Key low **and** high-pass
plus a multiple-feedback band-pass; we built the low-pass and a Tow-Thomas
biquad instead of the MFB. It named cascode and Wilson mirrors; neither exists
as a circuit, though cascode stages do appear **inside** `lb_opamp_33_7`,
`lb_opamp_43_9` and `lb_opamp_47_9` — each carries cascode-bias nets
(`VoltageBiasXXnXX1Yinner` and kin) in its netlist — and inside `fan_smc`,
where `xm15` is filed as a cascode in the role table. `filter_F2` inherits
them through the `lb_opamp_43_9` block it embeds.

The proposal says "8--12 ... from four practical families", not four per
family, so this fits as written. The report should not imply broader topology
coverage than this table.

## F3 — sources. Broken.

> "Candidates will come from LOADBench, SGAnalog, the Analog Design Bench
> repository, and the Hugging Face dataset hanky2397/schematic\_images"

| source | named in proposal | circuits delivered |
|---|---|---|
| LOADBench | yes | 5 |
| SGAnalog | yes | **0** |
| Analog Design Bench | yes | **0** |
| HF `hanky2397/schematic_images` | yes | **0** |
| AnalogGym sizing suite | **no** | 1 (`fan_smc`) |
| project-authored | as fallback | 4 |

Two of the four project-authored circuits embed LOADBench op-amps; the bandgap
is corrected from the sizing suite's `sky130_bgr`.

The proposal does allow project-authored circuits — "where a source yields no
usable design for a family, the team implements a textbook version and records
its provenance" — and provenance **is** recorded per circuit. So the dataset is
defensible. The sentence listing the sources is not. It has to be rewritten to
name LOADBench and AnalogGym, and to say plainly that SGAnalog, Analog Design
Bench and the Hugging Face set were screened and dropped.

## F4 — specifications. Fits.

Every measurable the proposal lists is present somewhere:

| proposal | where |
|---|---|
| operating point | `iout1_A`, `mirror_ratio`, `vref_V`, `iq_A` |
| gain | `gain_dB`, `gain_10k_dB`, `peak_gain_dB`, `lp_dc_gain_dB` |
| bandwidth | `ugf_Hz` |
| cutoff frequency | `f3dB_Hz`, `f0_Hz` |
| quality factor | `q` (`filter_F2_tow_thomas`) |
| phase margin | `pm_deg` |
| output swing | `swing_V` |
| bias current | `iout1_A`, `iq_A` |
| reference voltage | `vref_V` |
| transient response | measured, never used — see F14 |

## F5 — verification grid. Fits.

> "References must pass with margin at nominal conditions and at predefined
> small supply and temperature variations."

Three supplies x three temperatures, corner `tt`, enforced as a gate before any
fault is injected. 10/10 references pass all nine points, with
`ref_points_failing` empty for every circuit in `audit/results/circuits.json`
— a recorded simulation run, not a quoted verdict.

## F6, F9, F10 — fault generation, validity, yield. Fit.

Three categories plus combined: parameter 23, structural 30, connectivity 15,
combined 16. All 84 patches apply and reverse byte-for-byte. Rejections are
recorded with reasons (17 still passed, 26 did not simulate, 4 duplicates) and
acceptance is reported per method (rule-based 30/37, fuzzed 38/64, combined
16/30).

## F7 — fuzzer operators. Drifted, slightly.

> "deleting, duplicating, or retyping an element ... and stacking one to three
> mutations"

Three drifts, all confirmed in `dataset-build/stage4-faults/generate.py`
rather than inferred from the faults that survived:

- **No `duplicate` operator.** The structural fuzz step picks from
  `['remove','swap_type']`. Duplication is not implemented at all.
- **Stacks cannot reach three.** `combined()` calls `rng.sample(pool, 2)` —
  two is hard-coded, not an accident of the filter. 68 instances carry one
  fault, 16 carry two, none three.
- **Scale factors are not log-uniform.** The proposal says "scaling a
  parameter by a log-uniform factor"; the fuzzer draws from the fixed set
  `[0.1, 0.25, 4.0, 10.0]` (and `[0.1, 0.3, 3.0, 10.0]` for passives).

One more, smaller: the proposal lists "perturbing model parameters" as its own
operator. Nothing here touches a SKY130 model card. `device_param` scales
instance geometry — `w`, `l`, `m` — on the device line.

Ten operators are implemented: `remove` 34, `param_scale` 17, `pin_swap` 15,
`type_swap` 10, `rewire` 7, `device_param` 6, `passive_remove` 5,
`passive_scale` 4, `passive_rewire` 1, `inline_param` 1. Cheapest fix is one
sentence in the report.

## F8 — faults per design. Drifted.

> "approximately three rule-based and two to three fuzzed verified faults per
> design"

| circuit | rule-based | fuzzed | combined | total |
|---|---|---|---|---|
| `bias_B1_beta_multiplier` | 3 | 3 | 2 | 8 |
| `fan_smc` | **1** | 5 | 1 | 7 |
| `filter_F1_sallen_key_lp4` | 5 | **1** | 1 | 7 |
| `filter_F2_tow_thomas` | 5 | 4 | 1 | 10 |
| `lb_opamp_1_1` | 3 | 4 | 2 | 9 |
| `lb_opamp_33_7` | **2** | 4 | 1 | 7 |
| `lb_opamp_43_9` | 3 | 5 | 3 | 11 |
| `lb_opamp_47_9` | 3 | 5 | 3 | 11 |
| `lb_opamp_8_7` | **2** | 5 | 2 | 9 |
| `ref_R1_bandgap` | 3 | **2** | **0** | 5 |

Overall rule-based lands exactly on target (30 / 10 designs). Fuzzed runs above
it at 3.8 per design. Four designs sit outside the band on one method, and the
bandgap has no combined fault at all — its 39 devices make a double fault that
still simulates hard to find.

## F11 — instance record. Drifted: seed is missing.

The proposal lists the fields each instance stores, including **seed**. Every
other field is present in `dataset-release/dataset.json`. The seed is recorded
in `dataset-build/stage4-faults/instances/*/instances.json` but is **not
carried into the released record**. Affected nodes are present only for
rewires, where the target string names them; element-level targets are always
present.

Cheap fix: copy the seed through into the release.

## F12 — the split. Was broken; redrawn 30 November. Now fits.

> "Designs and their variants, rule-based or fuzzed, are assigned to
> development (**about one-third**) or held-out testing (**about two-thirds**)
> before prompt tuning."

As first built, and as it stands now:

| | first draw | redrawn |
|---|---|---|
| designs | 6 dev / 4 held-out | **4 dev / 6 held-out** |
| instances | 51 dev (61%) / 33 held-out | **32 dev (38%) / 52 held-out (62%)** |
| hard faults held out | 3 of 19 | **10 of 19** |
| families in held-out | 4, one circuit each | 5 labels, two-stage has 2 circuits |
| bias reference held out | no | **yes** |

The first draw asked for the opposite of what the proposal says.
`lb_opamp_47_9` and `bias_B1_beta_multiplier` were moved to held-out; the
change is recorded in `dataset-build/stage4-faults/circuits.py` and the audit
now checks the claim the proposal actually makes. **The original audit missed it** —
`audit/AUDIT-PROMPT.md` row A20 stated the claim as "about two-thirds
development" and `AUDIT-REPORT.md` marked it PASS on "6/10 designs
development". The check behind it tested `dev/tot >= 0.55`, which is the
inverted rule written out in code. Row A3 was paraphrased wrongly too
("Sizing Suite + SGAnalog primary, LOADBench supplementary"), though it failed
either way. Both rows now quote the proposal, and the split check passes on
the correct rule.

What is provable: both rows contradict the proposal, and both match the
framing of the Nov-27 status document, which describes an SGAnalog-primary
plan. What is **not** provable: that the audit was written from that document.
All three files entered git in the same initial commit, so nothing orders
them. The drift is evidenced; its cause is a guess and is left as one.

What the first draw cost the held-out set, and what the redraw recovered:

- **One circuit per family.** Held-out is `filter_F2` (filter), `fan_smc`
  (multi-stage), `lb_opamp_43_9` (two-stage), `ref_R1_bandgap` (reference).
  Results "by circuit family" will rest on a single circuit each.
- **Bias references were absent from held-out entirely.** The beta multiplier
  was development-only, so the family the proposal names first under biasing
  would never have been tested. It is held out now.
- **The hard faults were on the wrong side.** Held-out held 3 of the 19
  hard-tier instances against development's 16. The project's own pilot had
  already concluded that "the hard tier ... is where a difference could appear"
  (`stage5-eval/BUDGET.md`), after all three conditions scored 4/4 on an
  easy-tier sample. The first draw pointed the experiment at the easy end of
  its own dataset. The hard tier is now 9 development / 10 held out.

**Why redrawing was legal.** All 14 real Claude runs were on `lb_opamp_1_1`,
which stays development. The circuits that moved appear in the run directory
only under the `oracle` synthetic agent, which applies the known reverse patch
and does no prompting. Nothing about agent behaviour had been learned from
either of them, so moving them to held-out holds them out in fact and not just
in name.

`bias_B1_beta_multiplier` alone carries 6 of the 19 hard faults, which is what
made it the circuit worth moving. `filter_F1` and `lb_opamp_1_1` /
`lb_opamp_8_7` had to stay development; they are tied by shared netlists.

Nothing re-simulated — the split is metadata, so no netlist, patch or
measurement changed, and all 84 patches still reverse byte-for-byte. The cost
is in Part 2: 52 instances x 3 conditions x 3 trials = **468 runs**, against
297 under the first draw.

**What it cost.** Development is now two families wide — active filter and
two-stage op-amp. The multi-stage amplifier, bias reference and voltage
reference are all held out, so no pilot can be run on any of them. That is the
trade: the harder, more varied circuits went to the side that gets measured,
and the side that gets tuned against became narrower. The report should say so
rather than present the split as free.

## F13 — ancestry. Fits.

No group of circuits sharing a netlist straddles the split. `filter_F1` and its
two embedded `lb_opamp_1_1` copies are all development; `filter_F2` and its
three `lb_opamp_43_9` copies are all held-out; the complementary-dual pair
`lb_opamp_1_1` / `lb_opamp_8_7` are both development.

## F14 — hidden tests. Drifted, and it bites the held-out set.

> "It uses stimuli and analyses that no feedback condition exposes, such as
> supply, temperature, and load corners within the stated ranges **and
> transient step responses when visible checks are nominal AC or DC**."

Every visible check in this dataset is nominal AC or DC. So the proposal's own
prescription points straight at transient — and the five LOADBench op-amp
testbenches **already run** `tran 1n 1u` and measure slew rate. No hidden check
uses it. Neither do PSRR, CMRR or ICMR, which those decks also compute and no
visible spec reports. Three ready-made hidden checks are sitting unused.

What the hidden suite does check: H1 corner compliance (all circuits), H2 input
offset and H3 supply current (only where the testbench exposes the probe).

| held-out circuit | instances | hidden checks beyond corners |
|---|---|---|
| `filter_F2_tow_thomas` | 10 | none |
| `bias_B1_beta_multiplier` | 8 | none |
| `fan_smc` | 7 | none |
| `ref_R1_bandgap` | 5 | none |
| `lb_opamp_43_9` | 11 | offset, supply current |
| `lb_opamp_47_9` | 11 | offset, supply current |

**30 of 52 held-out instances are graded on corner compliance alone.** The
redraw improved the proportion — 22 of 52 now carry a second check, against 11
of 33 before — but the majority still do not. For
those, the hidden suite is the visible specs re-run at eight more
supply/temperature points. That is a real independent check — feedback only
ever simulates nominal — but it is much weaker than the proposal describes, and
it narrows what we can say about specification overfitting on three of four
held-out circuits.

Also, the hidden suite shares one simulation run with the visible evaluator
rather than using its own deck. That is already disclosed in the docstring of
`hidden_tests.py` and flagged PARTIAL by the existing audit (B6).

Cheapest real improvement in the whole list: add slew rate as a hidden check on
the five op-amps, and give `filter_F2`, `fan_smc` and the bandgap one hidden
quantity each. That would lift the hidden suite from one check to two or three
on every held-out circuit, using measurements the decks already produce.

## F15 — budgets. Broken, and already known.

> "All conditions allow up to ten minutes and 20,000 input-plus-output tokens
> per task, stopping at the first limit."

Frozen in `agents.py` after the pilot: **900 s** and **120,000 tokens**.

Both proposal numbers are wrong, and the token figure is wrong by 5x. The
cheapest task in the cheapest condition used 23,116 tokens; a 20,000-token cap
would have terminated every one of the twelve pilot tasks mid-repair, and the
results would have read as agent failure rather than as a budget artefact.
`stage5-eval/BUDGET.md` records the measurement and says so.

This is the proposal being corrected by data, which is the right direction —
but the report cannot quote the proposal's numbers. The candidate-edit budget
of five is unchanged and still enforced.

---

## What to do

| | action | cost |
|---|---|---|
| 1 | ~~Decide the split.~~ **Done 30 Nov** — redrawn to 38% development, before any held-out run. | done |
| 2 | Rewrite the sources sentence: LOADBench + AnalogGym + project-authored; SGAnalog, ADB and the HF set screened and dropped. | one paragraph |
| 3 | Add hidden checks for the four circuits that have only corners. Slew rate is already measured. | small |
| 4 | Carry `seed` into the released instance record. | trivial |
| 5 | ~~Correct `audit/AUDIT-PROMPT.md` rows A20 and A3.~~ **Done 30 Nov** — both quote the proposal; the split check tested the inverted rule in code and now tests the right one. | done |
| 6 | Note in the report: no `duplicate` operator, stacks capped at two by design, scale factors discrete not log-uniform, no model-card perturbation, four designs outside the per-design band, bandgap has no combined fault. | one paragraph |
| 7 | Replace the proposal's 10 min / 20,000 token budget with the measured 900 s / 120,000, and say why. | one paragraph |
