# Dataset analysis — Part 1 deliverable 3

Frozen 28 November 2026. Machine-readable: `DATASET-MANIFEST.json` (per-circuit checksums).
**10 circuits, 65 verified fault instances.** Proposal target was 8–12 circuits and ~60–72 instances.

## Coverage

| Family | Development | Held-out |
|---|---|---|
| Two-stage op-amp | `1_1`, `8_7`, `33_7`, `47_9` | `43_9` |
| Multi-stage amplifier | — | `fan_smc` |
| Active filter | `F1` Sallen-Key | `F2` Tow-Thomas |
| Bias reference | `B1` beta-multiplier | — |
| Voltage reference | — | `R1` bandgap |

**The held-out half covers all four proposal families.** The development half has no multi-stage
amplifier, because `fan_smc` is the only qualified one and family-complete evaluation was judged
more important than family-complete piloting. Stated as a limitation, not resolved.

| | count |
|---|---|
| instances | 65 (37 development / 28 held-out) |
| by category | structural 29, parameter 22, connectivity 14 |
| by method | fuzzed 35, rule-based 30 |
| by difficulty | easy 31, medium 17, hard 17 |

## Difficulty

Assigned from data already recorded per instance, with no extra simulation: **easy** = every spec
fails or the amplifier is grossly dead (gain below 0 dB); **medium** = several specs fail;
**hard** = exactly one spec fails while the others still look healthy. The hard tier is the
interesting one — e.g. a fault leaving UGF 4.4% under limit with gain, phase margin and swing all
nominal, or one that fails at only 6 of 9 conditions so nominal-only checking would miss it.

## Solvability

Every retained instance is solvable **by construction**: its reference passes every visible spec at
all nine conditions, and reversing the recorded patch restores that reference byte-for-byte. All 65
were independently re-verified (SHA-256 recomputed outside the pipeline): **65/65 reversible, zero
failures**. An agent may also submit any other repair satisfying the contract — the 28 Nov pilot
produced exactly that, an alternative fix that passed both visible and hidden checks.

## Verification method

Four gates per candidate: the reference must pass first (generation aborts otherwise); the faulty
netlist must still **simulate** but measurably **fail** at least one spec; reversal must restore the
reference byte-for-byte and pass again; the instance must be distinct. Simulator `exit 0` is never
treated as electrical correctness, and metrics absent *because the circuit is broken* (no 0 dB
crossing, so no UGF or phase margin) are classified as electrical failures, not infrastructure
errors — an early version got this backwards and discarded the three best faults.

## Yield and rejections

101 candidates generated, **65 retained (64%)**. Rejections: 19 simulated but still met every spec,
16 did not simulate (invalid geometry, empty netlist), 1 duplicate. Rejections are recorded with
reasons rather than discarded.

Acceptance rate separates sharply by generation method:

| Method | Candidates | Retained | Acceptance |
|---|---|---|---|
| Rule-based | 37 | 30 | **81%** |
| Fuzzed | 64 | 35 | **55%** |

Fuzzing pays for its coverage with roughly half its candidates: 14 mutations still met every visible
spec, 14 did not simulate, 1 duplicated a retained instance. Rule-based injection, aimed by hand at
elements known to matter, wastes about one try in five (5 still passed, 2 did not simulate). The gap
is the cost of randomized search, and it is the robustness measure the fuzzer exists to provide — not
a defect to tune away. Both figures are recorded in `DATASET-MANIFEST.json` under
`acceptance_by_method` and `rejections_by_method`.

Per-circuit yield varies a lot (4/9 to 9/13) and is **not** tuned for uniformity. `F1` is lowest at
6/14 because its design-equation bands (±5% cutoff, attenuation < −45 dB against an actual −56 dB)
are looser than the tolerance bands derived for amplifiers, so more perturbations survive in spec.
Tightening filter specs before any held-out run would raise its yield and difficulty.

## How the split avoids overlap

Groups were established by evidence, not assumption:

- **Subcircuit reuse** — `F1` contains two instances of `lb_opamp_1_1`; `F2` contains three of
  `lb_opamp_43_9`. A fault in the embedded op-amp is *literally the same netlist* as the standalone
  op-amp task, so each filter is pinned to its op-amp.
- **Structural duality** — `lb_opamp_1_1` (3 nfet / 5 pfet) and `lb_opamp_8_7` (5 nfet / 3 pfet) are
  exact complementary duals. All ten op-amp pairs were checked by device census; this was the only
  one, and no two share an identical census.

Verified on the frozen dataset: G1 (`1_1`, `8_7`, `F1`) all development; G2 (`43_9`, `F2`) all
held-out. **No group straddles the split.**

## Limitations

- **No combined (multi-) faults.** Single faults are now validated, so they are unlocked but unbuilt.
- **Instance split is 57/43, not two-thirds/one-third.** The *design-level* split is 6/4 (60/40);
  instance counts drifted because held-out circuits happened to yield more.
- **Development has no multi-stage amplifier** (see Coverage).
- **Role-based rule operators are LOADBench-shaped.** They identify the input pair and output device
  by net name, so on `fan_smc` and the flat references most faults came from fuzzing instead.
- **Two PDKs in one dataset**: LOADBench circuits (and the filters built on them) use LOADBench's
  continuous SKY130; the rest use pinned open_pdks 54435919.
- **No process-corner (ss/ff/sf/fs) or Monte Carlo verification** anywhere.
- **Faults are screened at nominal**; a fault failing only at a corner would be rejected at the screen.
- Four circuits (`F1`, `F2`, `B1`, `R1`) are project-authored, their limits from design equations
  rather than independent sources.
