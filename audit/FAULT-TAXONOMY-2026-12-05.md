# What kinds of faults should this benchmark inject?

Answer to `FAULT-TAXONOMY-PROMPT.md`. Written 5 December 2026.

Two literature searches ran in parallel; every feasibility claim below was tested by running
ngspice on our own circuits, and the numbers in the result tables are measured, not estimated.

---

## 0. The finding that reframes everything else

**The analog test literature is not about us.** It has a precise, standardised vocabulary, and
that vocabulary deliberately excludes what we do.

IEEE Std 2427-2025 (approved this year, from the P2427 draft) separates three words we have been
using loosely:

| Word | What it means in the standard |
|---|---|
| **defect** | an unwanted *physical* change — something fabrication got wrong |
| **fault** | a *model* of the misbehaviour a defect produces |
| **failure mode** | the deviant behaviour you can see at the output |

So the standard-compliant sentence is "inject a defect, simulate the fault." But the deeper point
is the one in the definition of *defect*: the whole field models **what manufacturing got wrong in
a correct design**. We model **what the designer got wrong**. A transposed gate and a drain tied to
the wrong net are not defects in that taxonomy at all. They are *design errors*, and the test
literature excludes them on purpose.

This is worth stating plainly in the report, for two reasons.

- **If we do not say it, a reviewer from the test community will.** Calling a transposed gate a
  "fault" without qualification reads as not having done the reading.
- **If we do say it, it is a contribution rather than a gap.** There is no standard fault list for
  analog — the field tried for thirty years and gave up; what finally got standardised in 2025 is a
  *coverage accounting method*, not a list. And the one published analog-netlist bug benchmark,
  SPICED (Chaudhuri et al., arXiv 2408.16018 and the TVLSI 2025 extension), turns out on inspection
  to be a **SPICE syntax test**: of its eighteen bugs, fourteen are things ngspice itself rejects
  (missing `.END`, missing model name, `1K` versus `1k`, malformed `.tr`). Our five operators are
  already past the published state of the art for design-error injection. There is no taxonomy to
  copy, which is why this document has to assemble one.

A second, smaller reframing. The standard's language for an injected change is **"defect
universe"** — the enumerated set of reasonably likely changes for a given circuit. That is a better
phrase for what our generator holds than "fault list", and it carries the right implication: the
set is per-circuit, and it is a judgement call, not a derivation.

---

## 1. What the test literature says, on its own terms

Reported here because the report needs it, and because two of its results bear directly on our
scoring. Sources are listed in section 8.

### Catastrophic versus parametric

- **Catastrophic** (also hard, gross): a change of *topology* — an open in a connection, or a short
  between two connections. The classification is Milor & Visvanathan's, 1989.
- **Parametric** (also soft): a change in the *value* of a circuit element, topology intact.
  "Fractional deviations in circuit components from their nominal values... subtle deviations in
  output or performance."

The split is load-bearing because the two demand different things of a test.

- A catastrophic fault needs a **stimulus**. The set is finite and enumerable, the output deviation
  is large compared with process spread, so detection is close to binary. Coverage is reportable as
  a clean percentage.
- A parametric fault needs a **limit**. The fault-free circuit also deviates — analog design is
  built around tolerating process variation — so you cannot ask "did the output change?", only "did
  it change by more than the good population does?" The metrics stop being coverage and become
  *test escape* and *yield loss*.

Savir & Guo put a hard number on the difficulty: the smallest detectable parameter fault is often
**two to five times the normal parameter drift**. For a 5 % part you may be unable to detect
anything under 10–25 %, whatever test you use.

### Opens and shorts

The convention is per-device, not per-net: **six defects per MOS** (shorts gate–source, gate–drain,
drain–source; opens on gate, drain, source), **two per passive**. The bulk terminal is usually
excluded — Synopsys's defect-weight patent gives a body-terminal open a weight of zero.

A short is modelled as a **small resistor, not a wire**, for an empirical reason: measured silicon
bridges are not zero ohms. Rodríguez-Montañés et al. measured them on process monitors and found a
tail running to about 20 kΩ. The values in use:

| Source | Short | Open |
|---|---|---|
| IEEE P2427 draft | few mΩ to 20 kΩ | several MΩ to infinity |
| Sunter / Tessent DefectSim | **50 Ω to 5 kΩ** | series resistor **plus a leakage resistor to a rail at each end** |
| Common academic practice | 1 Ω or 10 Ω | 1 GΩ |

The leakage-resistor detail is the one most SPICE benchmarks get wrong. A bare 1 GΩ in series with
a MOS gate leaves the gate undefined; DefectSim adds a path to a rail so the gate has a voltage.
Sunter also warns that a resistive open in series with a gate "usually has no effect" because
analog time constants are long. **For an op-amp benchmark, a gate open is often a non-event.**

### Bridging

You do not bridge arbitrary node pairs. Adjacency has to be justified physically, by one of:

- **Inductive fault analysis.** Scatter spot defects onto the real layout by Monte Carlo, using the
  process's defect density and size distribution; work out geometrically which nets got joined or
  severed; emit a likelihood-weighted fault list. Harvey et al. ran 100 000 defects onto a 10-bit
  DAC layout and got 313 shorts, 11 opens, 5 new parasitic gates, 5 source–drain shorts — shorts
  about 94 %.
- **Parasitic extraction as a cheap surrogate** (current industrial practice). Every extracted
  parasitic capacitor marks two conductors running close together, so it is a candidate short, with
  likelihood proportional to the capacitance. Every extracted parasitic resistor is a candidate
  open.
- **Without layout, the field does not invent net-pair bridges.** It falls back to the per-device
  terminal pairs above.

That last line matters for us: **we have no layout.** A bridge between two arbitrary nets of our
netlists is not a standard analog fault and cannot be justified as one. If we inject them we must
either call them hypothetical or restrict them to pairs that would plausibly be adjacent — the two
halves of a differential pair, a row of mirror devices, parallel bias lines — and say so.

### Parametric drift size

**There is no standard, and no standard sigma multiple.** Three conventions coexist:

1. *Tolerance-relative* (the formally correct one): a parametric fault is any deviation outside the
   design's own tolerance band. Sindia et al. define the **minimum size detectable fault** per
   parameter per test; the number is derived, not chosen.
2. **±50 %** — the de facto convention in the fault-dictionary and ML-classification literature,
   with ±30 % the common second choice.
3. *Extreme variation* (P2427 / industrial): size set by the designer, and — this is the refinement
   almost no academic benchmark honours — **increases and decreases are neither equally likely nor
   equally sized.** Sunter: "It is very unlikely that a capacitance would increase by 50 %, but an
   open in an array of capacitors could decrease its capacitance by 50 %."

If we want a citable default, ±50 % is it, named as a convention rather than a standard.

### Why there is no standard fault list

Sunter enumerates the rejected candidates. Shorts-and-opens-only was rejected because analog design
is about tolerating variation and real parts fail parametrically. Parametrics-only was rejected
because designers already run Monte Carlo and process control already polices parameters.
Behavioural defect models were rejected because they do not correlate with silicon.

Underneath those: there is no Boolean alphabet to stick a value to, so no fault collapsing by
implication; defect likelihoods vary enormously, so equal-weight enumeration — the thing that makes
a digital fault list a *list* — is invalid; every defect needs a full SPICE run, so a list nobody
can simulate is useless; and detection is relative to the test limits, so "the fault list" cannot
be separated from "the test."

Two benchmark sets exist. **ITC'97** (Kaminska et al.) is the old one; its homepage is dead. **ITC'17**
(Sunter & Sarson) is the live one, distributed free by the P2427 working group, and it is
uncomfortably close to us: CMOS op-amps, bandgap references, comparators and regulators, with SPICE
netlists, testbenches, specs, corner models — and **"a list of potential defects for each A/MS
netlist, with area-based likelihoods."** We should look at it before the report goes out, both to
cite it and to be sure we are not duplicating it. (We are not: theirs are manufacturing defects with
layout-derived likelihoods, ours are design errors with no layout. But that sentence is much
stronger once someone has actually opened the files.)

### The catastrophic/parametric share of published work

**Nobody has quantified it, and we should not claim a number.** The systematic review of the area
(Azam et al., TCAD 2024, n = 79 papers after screening 1 580) classifies by *simulation technique*,
not by fault class. The widely repeated "80–90 % of analog faults are shorts and opens" is a claim
about **defect populations in silicon**, traced to Milor & Visvanathan 1989, not about what papers
do; and it is routinely conflated with a different 80 % figure (analog is ~20 % of a system but
causes ~80 % of failures).

The two defensible numbers are both about populations, not papers: Harvey's IFA run gave ~94 %
shorts, and Sunter reports that in production processes **shorts are 3–10× more likely than opens**.

### Two results that bear on our scoring

**Fault equivalence.** Sunter: "In a differential pair of transistors, a high threshold voltage in
one of the transistors is equivalent to a low threshold in the other, so only one of the defects
must be simulated." Guerreiro & Santos measured the reduction: transistor stuck-on/stuck-off
defects collapse to 31 % of their original count. The formal name for the general case is an
**ambiguity group** — a set of components that the available measurements cannot tell apart.

> This is a real hole in our diagnosis scoring and it is the first thing a reviewer will find.
> Our circuits are full of matched pairs and mirror twins. If an agent names the twin of the device
> we injected into, and the measurements genuinely cannot distinguish them, it is not wrong.
> Scoring against a single ground-truth device with no equivalence class is not defensible.
> This should go on the decisions list.

**Masking.** Three distinct mechanisms, all loosely called masking:
*structural redundancy* (an open in one finger of a 20-finger array is undetectable — and our
`m=` arrays are exactly that); *feedback masking* (a loop restores the observable — closed-loop DC
gain is insensitive to large open-loop gain loss, which is **why a correct repair can report
degraded open-loop numbers and still pass**, independently confirming the `--quick` note already in
my memory); and *parameter masking*, where a within-tolerance drift in one component cancels an
out-of-tolerance drift in another.

Note also the **single-fault assumption**: near-universal in analog fault injection, and codified in
the ISO 26262-derived automotive flow as "one fault at a time." Our combo-fault runs are a
deliberate departure and should be flagged as one.

---

## 2. What humans actually get wrong

Different question, different sources. The honest headline first.

**There is no published taxonomy of analog *authorship* errors with frequencies.** The quantitative
material is of three kinds, none of them exactly what we want: digital RTL design-error studies,
industry respin surveys that say "analog" without saying which mistake, and the test literature
above, which is about manufacturing.

### The one dataset with real numbers

Van Campenhout, Al-Asaad, Hayes, Mudge & Brown, *High-Level Design Verification of Microprocessors
via Error Modeling*, ACM TODAES 1998. They hooked a questionnaire to CVS: every bug-fix commit
recorded the error class, the motivation, and how the bug was found. Relative frequency, %:

| Category | DLX | PUMA | LC-2 |
|---|---|---|---|
| **Wrong signal source** | **29.9** | **28.4** | **25.0** |
| Conceptual error | 39.0 | 19.1 | 0.0 |
| Case statement | 0.0 | 10.1 | 0.0 |
| Gate or module input | 11.2 | 9.8 | 0.0 |
| Wrong gate/module type | 12.1 | 0.0 | 5.0 |
| **Wrong constant** | **0.4** | **5.7** | **10.0** |
| Logical expression wrong | 0.0 | 5.5 | 10.0 |
| Missing input(s) | 0.0 | 5.2 | 0.0 |
| Verilog syntax error | 0.0 | 3.0 | 0.0 |
| Bit width error | 0.0 | 2.2 | 15.0 |
| remaining 6 categories | ≤3.1 each | ≤1.6 each | ≤5.0 each |

Four things to take from it.

1. **Connectivity dominates.** "Wrong signal source" is 25–30 % across three independent project
   groups — the most stable number in this entire literature, and it maps precisely onto our
   move-a-terminal operator.
2. **Conceptual errors are first or second** — and are the thing we cannot inject at all.
3. **Value errors are 0.4–10 %.** Our most-used operator is the literature's least common category.
   See section 4.
4. **Categories the tools already catch are rare in the data** (syntax 0–3 %) *because* the tools
   catch them. Our constraint 4 does the same filtering, which is the right design.

Limits, stated honestly: digital RTL, not analog; academic projects, not industry; self-reported by
the engineer who made the error; LC-2's column rests on n ≈ 20. The authors collected a
"detected by" field — the one that would directly answer our question — and **never published its
distribution.**

### Industry survey data

The biennial Wilson Research Group study (sponsored by Siemens EDA) is the standard respin
reference: analog tuning was cited in **41 % of respin-contributing flaws in 2020**, and in 2022
nearly half of sub-1M-gate designs had an analog-caused respin. Self-reported, vendor-sponsored,
coarse, and multi-select so the percentages exceed 100. Useful for motivating that analog
authorship errors matter economically; useless for choosing operators.

### Slips versus mistakes — the explanation we did not have

Reason's framing splits human error into *slips* (right plan, wrong execution) and *mistakes*
(wrong plan). A 2008 design-process study found **mistakes 72 %, slips 22 %, lapses 6 %** —
design work is dominated by planning errors.

**Our five operators inject slips, almost exclusively.** Scale a value, swap two terminals, move one
terminal, delete a device: every one of them is right-plan-wrong-execution. If the 72/22/6 split is
even directionally right for analog, we are sampling the minority class.

That is a better explanation for the trial-1 ceiling than fault magnitude is, and unlike the
magnitude story it predicts something: faults shaped like mistakes should be harder. Of the
mistake-shaped faults in section 3, exactly one is available to us — see the ranking.

### The detection ladder

Which rung an error is caught on is the single most useful property for us, because a fault a human
catches by reading is a fault our agent can catch by reading.

| Rung | What it catches |
|---|---|
| R0 netlist parse | arity, undefined models, syntax — *our constraint 4 already excludes these* |
| R1 reading cold | symmetry violations, naming anomalies, obviously wrong rails |
| R2 reading against intent | wrong net, reversed mirror, wrong ratio |
| R3 ERC / topology check | floating gates and bulks, bulk ties, no DC path |
| R4 operating point | devices out of saturation, dead branches, current imbalance |
| R5 AC / transient | compensation, stability, loop polarity, slew |
| R6 corners and Monte Carlo | matching margin, start-up across PVT |
| R7 reliability ERC | oxide overstress, wrong voltage-class device |
| R8 silicon only | layout matching, device orientation, strain |

### What reviewers actually do, which is less than you would assume

The real analog design-review checklists are **simulation-evidence checklists, not
schematic-reading checklists.** The CSU-Sacramento analog design methodology's preliminary design
review asks whether all simulations are complete, run over all standard corners, over special
corners, for borrowed blocks, with accurate load models. The only genuinely reading-based
requirements are that W/L ratios be legible and that the designer narrate the purpose of every
transistor and **name the devices requiring matching**.

So in industry, connectivity and value errors are caught because the simulation fails the spec, not
because a human spotted the wire. The reading channel is real but narrow, and it is concentrated on
exactly two things: matched sets and device sizing. Two consequences for us — an agent that reads
should outperform the human review process on connectivity, which is a point in favour of the
benchmark's framing; and if we want faults that *survive* a realistic review, we want faults that
pass the corner suite.

### The categories, with detection rung and expressibility

| Human error | Caught at | One line in a SPICE netlist? |
|---|---|---|
| Reversed polarised component | eye, or smoke | **not expressible** — SPICE caps are unpolarised |
| Swapped differential inputs | R2 reading; else R4/R5, output railed | 2 lines flat, **1 line across a subcircuit boundary** |
| n-type where p-type belongs | R4 immediately, dead circuit | 1 line |
| Reversed current mirror | R2 reading; else R4 | 1 line |
| **Terminal on the wrong net** | R2 reading; else R4 | 1 line |
| Floating node | R3 ERC, or parse failure | 1 line, but usually breaks constraint 4 |
| Missing connection | parse failure | **not expressible** — collapses into device deletion |
| Nets merged by a shared name | R4, late; LVS does not help | 1 line |
| Bulk on the wrong supply | R3 ERC; DC-invisible if the source sits at that rail | 1 line |
| **Wrong threshold flavour** | R4/R5, looks like a value error | 1 line |
| Wrong voltage class | **R7 or silicon** | 1 line, but breaks constraint 5 |
| Unit or decade slip | R1 sometimes; R4/R5 reliably | 1 line |
| **Transposed digit** | only by comparison against an invariant | 1 line |
| Broken twin / mirror ratio | **R1 — the one reviewers are told to do**; R4; R6 | 1 line |
| Layout matching, orientation | **silicon only** | **not expressible** |
| Wrong rail | R1/R2 reading | 1 line |
| Missing bias current | R4, loudly | structural (device deletion) |
| Incorrect reference | R5/R6, a PSRR problem not a DC one | 1 line |
| Missing start-up, degenerate bias point | **R5 with a supply ramp only** — invisible to `.op` | structural, or 1 line if a start-up device exists |
| **Subcircuit port order** | cross-reference the definition; else R4/R5 | 1 line |
| Stale copy-paste | R1 only if you notice the value belongs elsewhere | 1 line — a *selection rule*, not an operator |
| CMFB polarity | **R5 with common-mode stimulus only** | 1 line |
| Compensation / stability | **R5 only** — invisible at the operating point | 1 line |
| Conceptual error | R2 by an expert, or never | **not expressible** |

Two notes on that table. *Reversed polarised component* is in the prompt but cannot exist in a CMOS
transistor-level netlist — `C1 a b 1p` and `C1 b a 1p` are the same circuit; a backwards
electrolytic is a board-level mistake with zero simulation signature. And **source/drain
transposition on a MOS** is close to a no-op, because the device is geometrically symmetric, unless
the bulk tie changes meaning — in which case it is the bulk fault we already inject. Our census
below confirms this: of 29 terminal swaps, exactly **one** is drain↔source.

---

## 3. What we actually inject

Measured from the retained instances, not from the stale manifest.

**153 instances, 258 edits.**

| Edit | Count | Share | Operator |
|---|---:|---:|---|
| Change a number (w, l, m, R, C) | 126 | 48.8 % | `op_parameter`, `op_param_inline`, `op_scale_passive` |
| Delete a device | 72 | 27.9 % | `op_remove`, `op_remove_passive` |
| Swap two terminals of one device | 29 | 11.2 % | `op_pin_swap` |
| Swap transistor type (n↔p) | 17 | 6.6 % | `op_swap_type` |
| Move one terminal to another net | 14 | 5.4 % | `op_rewire`, `op_rewire_passive` |

Faults per instance: 84 single, 33 double, 36 triple. Cohorts: 84 base, 45 subtle, 24 combined3.
Files edited: 154 in `dut.spice`, 104 in `params.cir`.

Breaking the connectivity edits down further, because it matters for the bulk question:

- terminal swaps: drain↔gate **19**, bulk↔gate **9**, drain↔source **1**
- terminal moves: bulk **8**, gate **5**, passive **1**

So **17 of 258 edits are bulk-related** — the bulk-tie error is represented, and the
bulk-equals-source invariant is what makes it findable.

`op_break_match` exists in the code and has **zero** instances.

### Mapping our set onto both literatures

| Our operator | Test literature | Human-error literature | Their frequency |
|---|---|---|---|
| Change a number | parametric / soft defect | value error — "wrong constant" | **0.4–10 %** |
| Delete a device | catastrophic open (all terminals at once) | missing bias / missing device | not separately counted |
| Swap two terminals | **not a defect** — a design error | connection error | within the 25–30 % |
| Swap transistor type | **not a defect** — a design error | wrong part | not separately counted |
| Move one terminal | **not a defect** — a design error | **wrong signal source** | **25–30 %** |

Read the two right-hand columns together. **Our most-used operator is the literature's least common
error, and our least-used operator is its most common one.** 126 value edits against 14 wire moves,
where the only hard frequency number in the field says wire errors are 25–30 % of everything and
value errors under 10 %.

That is the clearest, most citable thing in this document, and it does not depend on any claim about
difficulty.

---

## 4. The gaps, ranked by how much they would change what the benchmark measures

Not by how easy they are. Every "verified" line below was run on our own circuits today; the
measurements are in section 5.

### 1. Subcircuit port order — the only mistake-shaped fault available to us. **Verified.**

Subcircuit terminals bind **by position, not by name**. Pin order is the most-cited common mistake
in all the SPICE practitioner material, and at IC level the same error appears as symbol/cellview
pin-order drift — someone edits the terminals and does not regenerate the symbol.

Why it ranks first: finding it is **a different reasoning step from everything else we inject**. You
cannot see it by reading the instance line, because the instance line is well-formed and every net
on it exists. You have to cross-reference the definition, or compare sibling calls. Nothing else in
our set requires that.

And on the filters it takes its best form. `filter_F2` instantiates the *same* amplifier three times
inside `dut.spice`. Transposing two ports on one of the three leaves two correct calls beside it —
the tell is a comparison between siblings, exactly like the invariants we already rely on, but at a
level of the netlist we have never touched.

**Sites: 115 header pairs across 8 circuits, plus 75 instance-call pairs in the two filters.**

### 2. Rebalance toward connectivity.

No new operator, no new code. 14 of 258 edits move a wire, against a literature figure of 25–30 %.
Raising the wire share is the single change best supported by evidence, and it is free.

A caveat worth recording: a *bridge* between two arbitrary nets is not justifiable without layout
(section 1). What `op_rewire` does — moving one terminal onto another existing net — is a wrong
signal source, which is exactly the TODAES category, so the realism argument holds for the operator
we have. It would not hold for a resistor dropped between two nets we picked.

### 3. The copy-paste value rule — a selection rule, not an operator.

A block is copied and one thing is not re-edited: a width left at the old block's value, a bias net
still pointing at the source block's node. What makes this survive review is that the wrong value is
**not arbitrary — it is the right value for a different context.**

We already have the machinery, pointing the wrong way. `subtle.py` filters candidates with
`twin_free=True`, deliberately *rejecting* edits whose value another device still holds, so that
"no single line reads as wrong." That is a defensible goal and it is the opposite of this one.

Two facts make this worth acting on. First, the known defect: `twin_index` strips only trailing
digits, so `param_lNormalTransistorPmos8` and `param_lDiodeTransistorPmos2` are never compared even
when both hold 7.16 — which is why `symmetry_tell` reads 0 for all 45 subtle instances while **25 of
45 actually edit a value an untouched parameter still holds.** Second, that means a quarter of the
"invisible" cohort is already, accidentally, the copy-paste fault.

Fixing the twin rule and then choosing deliberately — twin-free for one cohort, twin-valued for
another — turns an accident into a controlled variable, with the invariant-based reading channel as
the thing being varied.

### 4. Wrong threshold flavour. **Verified, but only on 3 of 10 circuits.**

Right polarity, right geometry, wrong device from the library. A semantic fault that looks nothing
like a geometry fault: the agent cannot resolve it by arithmetic on W/L, it has to reason about what
the model library contains.

**The blocker is our own PDK.** The LOADBench reduced library's `tt` corner includes only
`continuous/models_fet.spice`, which defines exactly two models: `nfet_01v8_lvt` and
`pfet_01v8_lvt`. A standard-threshold swap on those seven circuits does not fail a spec — it fails
to *parse* ("unknown subckt"), which constraint 4 rejects. The three circuits on the pinned full PDK
(`bias_B1`, `fan_smc`, `ref_R1`, 40 MOS devices) have the whole family and work today.

Extending the reduced library is a copy from the same upstream source. It costs a re-run of the
97-task oracle to confirm nothing moved for the existing instances. That is a known, cheap, already
tooled job — but it is the kind of change that invalidates a frozen dataset if done carelessly, so it
is a decision, not a chore.

### 5. Wrong resistor family. **Verified.**

`res_high_po_1p41` → `res_xhigh_po_1p41`: same footprint, same width, different sheet resistance.
One token. 17 sites across `bias_B1` and `ref_R1`.

Ranked below the threshold swap only because it reaches two circuits and leaves a slightly better
reading tell (the family name is right there next to a width that suits the other family).

### 6. Fix the removal comment.

`op_remove` writes `* removed XM3`, which announces both that a line was removed and which device it
was. That is **72 of 258 edits — 28 % of the corpus — carrying a leak in the fault itself.**

The comment is not laziness; it is structurally necessary as the patch engine stands. `_replace_once`
requires the search text to appear exactly once, so the reverse patch needs a unique anchor, and an
empty string is not one. The fix is in the patch engine, not the operator: anchor the reverse patch
on surrounding context (the preceding line plus the deleted line) instead of on the deleted line
alone. Then a removal can be a true deletion.

This is listed sixth because it changes no fault *type* — but it is the item with the largest
reach, and trial 1 already showed no detectable advantage from the leak, which makes it cheap to
fix and awkward to leave.

### 7. Value-error shape: decade slip, unit slip, transposed digit.

These are three different mechanisms that we currently lump into one factor. A decade slip announces
itself; a transposed digit does not, and the only reading-level handle on it is **comparison against
an invariant** — exactly the invariants already written down in my notes (gate-diode current density,
mirror reference shares its length, cascode legs share a width). That is independent confirmation
that the comparison channel is the real reading channel.

No new operator is needed: `op_parameter` already takes an arbitrary factor, and `match_format`
preserves the numeric style. What is needed is a named value-shape in the generator so the three are
distinguishable in the results, plus the asymmetry the standard notes — increases and decreases are
neither equally likely nor equally sized.

---

## 5. Measured results

Every variant below was built by a one- or two-line edit on a reference netlist and run through that
circuit's own evaluator at the nominal grid point (1.8 V, 27 °C).

### Amplifier `lb_opamp_43_9` — reference: gain 86.85 dB, UGF 32.40 MHz, PM 56.36°

| # | Edit | Lines | Result |
|---|---|---|---|
| A | one input-pair device `pfet_01v8_lvt` → `pfet_01v8` | 1 | **does not parse** — unknown subckt |
| B | output device `pfet_01v8_lvt` → `pfet_01v8` | 1 | **does not parse** — unknown subckt |
| C | `in1`/`in2` transposed on both pair devices' gates | 2 | simulates; **gain −190.55 dB**, no UGF, no PM |
| H | `in1`/`in2` transposed on the `.subckt` header | **1** | simulates; **gain −190.55 dB**, no UGF, no PM |

H and C give bit-identical metrics, which is the point: **the port-order operator buys the
differential-input-swap fault as a one-line edit.**

### Filter `filter_F2_tow_thomas` — spec: peak gain 5–7 dB, f₀ 47.5–52.5 kHz, Q 4–6, DC gain −9 to −7 dB

| # | Edit | Lines | Result |
|---|---|---|---|
| I | inputs transposed on `XA2` only, of three identical amplifier calls | **1** | simulates cleanly; peak gain **−26.28 dB**, f₀ **199.5 kHz**, Q **0.267**, DC gain **−118.4 dB** |

All four visible specs fail, the netlist is well-formed, every net on the line exists, and two
correct sibling calls sit beside it. This is the best single fault found in this exercise.

### Bias reference `bias_B1_beta_multiplier` — spec: I_out 5–20 µA, mirror ratio 2. Reference: 9.868 µA, ratio 2.000

| # | Edit | Lines | Result |
|---|---|---|---|
| D | mirror device `pfet_01v8` → `pfet_01v8_lvt` | 1 | simulates; **62.92 µA** — fails; **mirror ratio still 2.000** |
| E | `res_high_po_1p41` → `res_xhigh_po_1p41` on one of three | 1 | simulates; **3.68 µA** — fails; ratio still 2.000 |
| F | `XM2` source moved from `sR` to ground, shorting the resistor chain | 1 | simulates; **273.5 µA** — fails |
| G | `pfet_01v8` → `pfet_01v8_hvt` | 1 | simulates; **3.21 µA** — fails; mirror ratio still 2.000 |

D is the clean demonstration of the threshold-flavour fault: **the only symptom is the absolute
current.** Geometry is right, wires are right, the ratio is right, and the device sits in a matched
pair whose twin now carries a different model name — which is the reading tell, and the only one.
D and G move the current in opposite directions from the same device, so the operator has a
direction to choose as well as a site.

F is worth noting separately: it is `op_rewire`, which we already have, and it produces a **short** —
the degeneration resistors are bypassed. So we *can* express a short, as a net merge. What we cannot
express is a *resistive* short, because that needs a new line.

### Injection sites for the proposed operators

| Circuit | Header port pairs | Instance-call pairs | Resistor lines | MOS on the full PDK |
|---|---:|---:|---:|---:|
| bias_B1_beta_multiplier | 0 | 0 | 3 | 6 |
| fan_smc | 10 | 0 | 0 | 24 |
| filter_F1_sallen_key_lp4 | 15 | 30 | 0 | 0 |
| filter_F2_tow_thomas | 15 | 45 | 0 | 0 |
| lb_opamp_1_1 | 15 | 0 | 0 | 0 |
| lb_opamp_33_7 | 15 | 0 | 0 | 0 |
| lb_opamp_43_9 | 15 | 0 | 0 | 0 |
| lb_opamp_47_9 | 15 | 0 | 0 | 0 |
| lb_opamp_8_7 | 15 | 0 | 0 | 0 |
| ref_R1_bandgap | 0 | 0 | 14 | 10 |
| **total** | **115** | **75** | **17** | **40** |

Pair counts are all unordered pairs of ports; the usable fraction will be lower, since some
transpositions will not simulate and some will not break a spec. Treat them as upper bounds.

---

## 6. Proposed operators, exactly

### `op_port_order(dut, target, i, j, seed)` — **recommended**

Transpose two positional terminals on a `.subckt` header or on an internal subcircuit call.

```
file:      dut.spice
old_line:  .subckt SimpleTwoStageOpAmp_SimpleOpAmp43_9 ibias in1 in2 out sourceNmos sourcePmos
new_line:  .subckt SimpleTwoStageOpAmp_SimpleOpAmp43_9 ibias in2 in1 out sourceNmos sourcePmos
```
```
file:      dut.spice
old_line:  XA2 nib_A2 n2 vcm o2 0 vdd SimpleTwoStageOpAmp_SimpleOpAmp43_9
new_line:  XA2 nib_A2 vcm n2 o2 0 vdd SimpleTwoStageOpAmp_SimpleOpAmp43_9
```

Both forms verified. Which constraint might bite: **5** — some transpositions will leave the circuit
passing, and `out`↔`sourceNmos`-class swaps may fail to converge and be rejected under **4**.
Guards needed: refuse if the two ports already carry the same net; and for the header form, refuse
to touch a port the testbench does not drive, since the whole fault depends on the caller's binding
staying put. Yield estimate: with 190 pairs and the acceptance rates our other operators see
(53–81 %), tens of instances, concentrated in the filters where the sibling comparison exists.

### `op_model_flavour(dut, instance, to_flavour, seed)`

Change a model-name token between threshold flavours, polarity unchanged.

```
old_line:  XM4 vbn vbp vdd vdd sky130_fd_pr__pfet_01v8 w=16 l=1 m=1
new_line:  XM4 vbn vbp vdd vdd sky130_fd_pr__pfet_01v8_lvt w=16 l=1 m=1
```

Verified on `bias_B1`. Which constraint bites: **4**, on seven of ten circuits, until the reduced PDK
carries the standard-threshold models. Available flavours in sky130: `nfet_01v8` / `nfet_01v8_lvt`;
`pfet_01v8` / `pfet_01v8_lvt` / `pfet_01v8_hvt`. There is no `nfet_01v8_hvt`. Sites today: 40.

### `op_device_family(dut, instance, to_model, seed)`

Change a model-name token within a passive family, same footprint.

```
old_line:  XR1 r1 r2 0 sky130_fd_pr__res_high_po_1p41 w=1.41 l=7.8
new_line:  XR1 r1 r2 0 sky130_fd_pr__res_xhigh_po_1p41 w=1.41 l=7.8
```

Verified. Constraint 5 is the one to watch — on `ref_R1` a single resistor out of fourteen may not
move a spec. Sites: 17. Keep the width suffix consistent with `w=`, or the tell becomes trivial.

### `op_parameter`, with named value shapes

No new function. Add a shape label to the existing factor so results can separate the three
mechanisms: **decade** (×10, ×0.1), **unit** (×1000, ×0.001, passives only), **transpose** (the
factor that turns 194.96 into 149.96). Record the shape in the instance record. `match_format` and
`render` already preserve numeric style and already reject a factor that the file's integer style
would round away.

### Selection rule, not an operator: twin-valued candidates

In `subtle.py`, fix `twin_index` so twins are compared across name stems, then make `twin_free` a
three-way choice: *avoid* twin-valued candidates (today's behaviour), *require* them (the copy-paste
fault), or *ignore*. Record which was used. One line changes; the cohort it produces is new.

---

## 7. What we cannot do, and why

So nobody proposes these again.

| Not possible | Why |
|---|---|
| Reversed polarised component | SPICE capacitors are unpolarised; `C1 a b` and `C1 b a` are the same circuit |
| A resistive short between two nets | needs a new device line — **constraint 6** |
| A resistive open in series with a terminal | same; and per Sunter a gate open with no rail leakage is usually a non-event anyway |
| A layout-justified bridging fault | **we have no layout.** Without adjacency extraction or IFA, an arbitrary net pair is not a defect the literature recognises |
| Wrong voltage class / oxide overstress | it is specifically the error that breaks nothing in simulation — **constraint 5**. Caught only by reliability ERC or in silicon |
| Missing connection (dropped terminal) | changes arity, the netlist fails to parse — **constraint 4**. Collapses into device deletion, which we already do |
| Floating node | usually a singular matrix or no-DC-path error — **constraint 4** |
| CMFB polarity | **no DUT is fully differential.** Every one of our ten has a single output port |
| Missing start-up circuit | none of our references contains a start-up device to disable. It is also invisible to `.op`, so our grid would not see it |
| Layout matching: orientation, common centroid, dummies | not in the netlist at all. Silicon only |
| Conceptual errors | **not expressible as a line edit** — and 19–39 % of real design errors |
| Specification errors | out of scope by construction |

The last two are the important ones, and they should be a stated **scope boundary in the report, not
a buried limitation**: the benchmark structurally cannot contain the largest real category of design
error, so a ceiling score on it measures the agent against the *expressible* subspace. Saying that
plainly is stronger than having a reviewer say it.

---

## 8. Sources

**Test literature**
- S. Azam, N. Dall'Ora, E. Fraccaroli, R. Gillon, F. Fummi, "Analog Defect Injection and Fault
  Simulation Techniques: A Systematic Literature Review," *IEEE TCAD* 43(1):16–29, Jan 2024,
  doi:10.1109/TCAD.2023.3298698. Open access via iris.univr.it. **Read in full.**
- IEEE Std 2427-2025, *Standard for Analog Defect Modeling and Coverage* (from P2427/D0.35, Mar
  2022). **Not read — every P2427 claim here is relayed through Azam et al. or trade press.**
- S. Sunter, "Part 1: Analog Fault Simulation Challenges and Solutions," Mentor Graphics whitepaper.
  **Read in full.**
- L. Milor, V. Visvanathan, "Detection of Catastrophic Faults in Analog Integrated Circuits," *IEEE
  TCAD* 8(2):114–130, Feb 1989.
- L. Milor, "A tutorial introduction to research on analog and mixed-signal circuit testing," *IEEE
  TCAS-II* 45(10):1389–1407, Oct 1998. **Bibliographic record only — verify wording before quoting.**
- J. Savir, Z. Guo, "Test limitations of parametric faults in analog circuits," *IEEE TIM*
  52(5):1444–1454, Oct 2003.
- S. Sindia, V. Singh, V. D. Agrawal, "Bounds on Defect Level and Fault Coverage in Linear Analog
  Circuit Testing," VDAT 2009. **Read in full.**
- R. J. A. Harvey, A. M. D. Richardson, H. G. Kerkhoff, "Defect Oriented Test Development Based on
  Inductive Fault Analysis," Lancaster eprint 51007. **Read in full; the PDF carries no venue line —
  cite the ITC 1994 Harvey/Richardson/Bruls/Baker paper instead.**
- J. P. Shen, W. Maly, F. J. Ferguson, "Inductive Fault Analysis of MOS Integrated Circuits," *IEEE
  Design & Test* 2(6):13–26, Dec 1985.
- R. Rodríguez-Montañés, E. Bruls, J. Figueras, "Bridging defects resistance in the metal layer of a
  CMOS process," *JETTA* 1996, doi:10.1007/BF00136074.
- S. Sunter, P. Sarson, "A/MS benchmark circuits for comparing fault simulation, DFT, and test
  generation methods," *ITC* 2017. Circuits distributed free at sagroups.ieee.org/2427.
- B. Kaminska et al., "Analog and Mixed-Signal Benchmark Circuits — First Release," *ITC* 1997.
  **Circuit list unconfirmed; homepage dead.**
- N. Guerreiro, M. Santos, "Mixed-signal fault equivalence: Search and evaluation," *ATS* 2011.
- US11443092B2 (Synopsys), "Defect weight formulas for analog defect simulation," 2022.
- H.-G. Stratigopoulos, S. Sunter, "Efficient Monte Carlo-based analog parametric fault modelling,"
  *VTS* 2014. **Could not retrieve — this is the gap in the parametric-size section.**

**Design-error literature**
- J. Van Campenhout, H. Al-Asaad, J. P. Hayes, T. Mudge, R. Brown, "High-Level Design Verification
  of Microprocessors via Error Modeling," *ACM TODAES* 1998. Table 1 is the frequency table above.
- Wilson Research Group Functional Verification Study, 2020 and 2022 (Siemens EDA).
- A. Chaudhuri et al., "SPICED: Syntactical Bug and Trojan Pattern Identification in A/MS Circuits,"
  arXiv 2408.16018; SPICED+ in *TVLSI* 2025.
- Z. Li, S. Lu, S. Myagmar, Y. Zhou, "CP-Miner," *OSDI* 2004 — copy-paste bug rates, software.
- "Error in Architectural Design Process: Towards a Cognitive Model," International Design
  Conference 2008 — mistakes 72 %, slips 22 %, lapses 6 %.
- P. Heedley, B. Dyer, *Analog Design Methodology*, CSU Sacramento — the review checklists.
- analogicus, *Analog Design* (aic2025) — IC tapeout checklist, net-naming hazards.
- CMOSedu bad-design catalogue — twelve canonical conceptual mistakes.
- Analog Dialogue 41-08, "If All Else Fails, Read This Article" — DC return path, reference PSRR.
- Cadence ERC patent US 7,934,187; overstress DRC patent US 8,510,701.

**This project**
- `dataset-build/stage4-faults/fault_ops.py`, `subtle.py`, `dataset-build/patches.py`
- `dataset-build/stage4-faults/instances/*/{,subtle-,combined3-}instances.json` — the census
- `dataset-build/loadbench/reduced_pdk/reduced_sky130_combined/continuous/models_fet.spice` — the
  two-model limitation
- experiment scratch: `/tmp/claude-1000/s/563025258763/scratchpad/{vt-test,bias,port}`

---

## 9. What I would do next, in order

1. **Implement `op_port_order`.** It is verified, it is one function, it reaches eight circuits, and
   it is the only fault available to us that behaves like a mistake rather than a slip.
2. **Raise the connectivity share.** Free, and it is the change the one hard frequency number
   supports.
3. **Add an equivalence class to the diagnosis ground truth.** Not a generator change — a scoring
   change. Matched twins and mirror pairs make some of our instances genuinely ambiguous, the
   literature has a name for it, and this is the hole a reviewer finds first.
4. **Fix `twin_index`, then choose twin-free or twin-valued deliberately.** Turns an accident
   affecting 25 of 45 subtle instances into a controlled variable.
5. **Fix the removal anchor in the patch engine.** 28 % of edits currently carry a leak.
6. **Decide on extending the reduced PDK** — it unlocks the threshold-flavour fault on seven
   circuits and costs one oracle re-run, but it touches a frozen dataset.
7. **Open the ITC'17 benchmark files** before the report goes out, so the "we are not duplicating
   prior work" sentence rests on having looked.
