# Dataset analysis — Part 1 deliverable 3

Frozen 28 November 2026. Machine-readable: `DATASET-MANIFEST.json` (per-circuit checksums).
**10 circuits, 84 verified fault instances.** Proposal target was 8–12 circuits and ~60–72
instances; the per-design rate was exceeded, mostly because combined faults were added after the
proposal was written (see *Combined faults* below).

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
| instances | 84 (32 development / 52 held-out) |
| by category | structural 30, parameter 23, combined 16, connectivity 15 |
| by method | fuzzed 38, rule-based 30, combined 16 |
| by difficulty | easy 42, medium 23, hard 19 |
| by fault count | single 68, double 16 |

## Combined faults

16 instances carry **two** faults instead of one. They are stored as an ordered, hash-chained pair
of patches: part 1's output hash must equal part 2's input hash, and reversal replays the chain
backwards, so a combined instance is exactly as reversible as a single one. Part 2 is generated
against the *intermediate* netlist, not the reference, so the two edits genuinely compose.

Difficulty is measured by how loud the failure is, not by how many faults there are — a two-fault
instance usually breaks every spec at once and lands in **easy**, which is why the easy tier grew.
A combined fault is harder to *diagnose completely* (the agent must find both) while being easier
to *notice*. Those are different axes and the dataset keeps them separate.

## Difficulty

Assigned from data already recorded per instance, with no extra simulation: **easy** = every spec
fails or the amplifier is grossly dead (gain below 0 dB); **medium** = several specs fail;
**hard** = exactly one spec fails while the others still look healthy. The hard tier is the
interesting one — e.g. `lb_opamp_1_1 fz1-parameter` leaves UGF 6.8% under limit with gain, phase
margin and swing all nominal, and fails at only 7 of 9 conditions; `lb_opamp_8_7
rb1-param-input-width` fails at 6 of 9, so nominal-only checking would miss it at three.

## Where faults show up

Every retained instance was re-run over the full 9-point grid (`characterize.py`), so the record
says *where* it fails, not just that it fails at nominal:

| conditions failing | instances |
|---|---|
| 9 of 9 | 78 |
| 8 of 9 | 3 |
| 7 of 9 | 2 |
| 6 of 9 | 1 |

**Six instances are corner-dependent, and all six are parameter faults** — `lb_opamp_1_1 fz1`,
`lb_opamp_8_7 rb1` and `fz4`, `lb_opamp_43_9 rb1`, `lb_opamp_47_9 fz1` and `fz5`. A nominal-only
check would declare these circuits healthy while they sit out of spec at the edges of the supply
and temperature range. That is the concrete argument for grading at nine points rather than one,
and it is why hidden test H1 reads the eight non-nominal points the agent never sees.

Structural, connectivity and combined faults all fail everywhere. Breaking a connection or removing
a device is not a marginal effect; mis-sizing a transistor is.

## Solvability

Every retained instance is solvable **by construction**: its reference passes every visible spec at
all nine conditions, and reversing the recorded patch (or patch chain) restores that reference
byte-for-byte. All 84 were independently re-verified by `audit/verify_dataset.py`, which recomputes
SHA-256 outside the pipeline and re-derives each instance's failing specs from raw metrics:
**84/84 reversible, 0 problems.** An agent may also submit any other repair satisfying the
contract.

## Verification method

Four gates per candidate: the reference must pass first (generation aborts otherwise); the faulty
netlist must still **simulate** but measurably **fail** at least one spec; reversal must restore the
reference byte-for-byte and pass again; the instance must be distinct. Simulator `exit 0` is never
treated as electrical correctness, and metrics absent *because the circuit is broken* (no 0 dB
crossing, so no UGF or phase margin) are classified as electrical failures, not infrastructure
errors — an early version got this backwards and discarded the three best faults.

## Yield and rejections

131 candidates generated, **84 retained (64%)**. Rejections: 26 did not simulate, 17 simulated but
still met every spec, 4 duplicates. Rejections are recorded with reasons rather than discarded.

Acceptance rate separates sharply by generation method:

| Method | Candidates | Retained | Acceptance |
|---|---|---|---|
| Rule-based | 37 | 30 | **81%** |
| Fuzzed | 64 | 38 | **59%** |
| Combined | 30 | 16 | **53%** |

Rule-based injection, aimed by hand at elements known to matter, wastes about one try in five
(5 still passed, 2 did not simulate). Fuzzing pays for its coverage with roughly two candidates in
five (12 still met every visible spec, 13 did not simulate, 1 duplicate). Combined faults are the
least efficient (11 did not simulate, 3 duplicates) because stacking two edits roughly doubles the
chance of producing a netlist ngspice refuses — and none were rejected for *still passing*, which
is the expected shape. The gap between methods is the cost of randomized search, and it is the
robustness measure the fuzzer exists to provide, not a defect to tune away. All figures are in
`DATASET-MANIFEST.json` under `acceptance_by_method` and `rejections_by_method`.

Per-circuit yield varies a lot and is **not** tuned for uniformity:

| Circuit | Retained / candidates |
|---|---|
| `lb_opamp_43_9` | 11/12 |
| `lb_opamp_47_9` | 11/12 |
| `filter_F2_tow_thomas` | 10/16 |
| `lb_opamp_1_1` | 9/13 |
| `lb_opamp_8_7` | 9/12 |
| `bias_B1_beta_multiplier` | 8/13 |
| `filter_F1_sallen_key_lp4` | 7/17 |
| `lb_opamp_33_7` | 7/12 |
| `fan_smc` | 7/11 |
| `ref_R1_bandgap` | 5/13 |

`ref_R1_bandgap` is lowest at 5/13: a bandgap is a tightly balanced loop, so most stacked edits stop
it converging altogether rather than shifting it off spec. `filter_F1` is next at 7/17 because its
design-equation bands (±5% cutoff, attenuation < −45 dB against an actual −56 dB) are looser than the
tolerance bands derived for amplifiers, so more perturbations survive in spec. Tightening filter
specs before any held-out run would raise its yield and difficulty.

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

- **Instance split is 38/62 against a design-level 4/6 (40/60).** Instance counts drift from
  design counts because yield varies per circuit. The split was redrawn on 30 November 2026,
  before any held-out run: the first draw was 61/39 the other way, which inverted the proposal
  and left 16 of 19 hard-tier faults on the development side. `lb_opamp_47_9` and
  `bias_B1_beta_multiplier` moved; the hard tier is now 9 development / 10 held out.
- **Combined faults are pairs only.** Three-or-more chains are supported by the patch format but
  were not generated: at two faults the simulate-rate is already 63%, and longer chains would mostly
  be rejected.
- **Development is now two families wide** — active filter and two-stage op-amp only. The
  multi-stage amplifier, bias reference and voltage reference are all held out, so no
  pilot can be run on them. This is the cost of putting the harder circuits on the
  measured side, and it is the trade the redraw accepted.
- **Role-based rule operators are LOADBench-shaped.** They identify the input pair and output device
  by net name, so on `fan_smc` and the flat references most faults came from fuzzing instead.
- **Two PDKs in one dataset**: LOADBench circuits (and the filters built on them) use LOADBench's
  continuous SKY130; the rest use pinned open_pdks 54435919.
- **No process-corner (ss/ff/sf/fs) or Monte Carlo verification** anywhere.
- **Faults are screened at nominal**; a fault failing only at a corner would be rejected at the screen.
- Four circuits (`F1`, `F2`, `B1`, `R1`) are project-authored, their limits from design equations
  rather than independent sources.
