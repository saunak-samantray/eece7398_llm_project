# Research prompt: what kinds of faults should this benchmark inject?

Written 5 December 2026. Executed the same day; the answer is `FAULT-TAXONOMY-2026-12-05.md`.

## Why this is being asked

Our generator has six operators. Five are used: scale a value, delete a device, swap two
terminals, move one terminal, swap transistor type. 258 edits across 153 instances come from
those five.

Trial 1 put all three conditions at the ceiling. The first explanation was that the faults are
visible by reading, and the December work tested that by making the *magnitude* gentler. But
magnitude is only one axis. The operator set itself may be the narrower problem: we inject the
faults that are easy to inject, not the faults that are hard to find or the ones that actually
happen.

So: what is the full space, and which parts of it are we not in?

## The question, in three parts

**1. What does the testing literature say an analog fault is?**

Analog and mixed-signal test has a standing vocabulary for this. Find it and report it on its own
terms, not ours. Specifically:

- The catastrophic / parametric split (also called hard / soft). What counts as each, and why the
  distinction is load-bearing for test generation.
- Opens and shorts: which terminals, what resistance is assumed, why a "short" is usually modelled
  as a small resistor rather than a wire.
- Bridging faults between nodes that should not be connected, and how candidate pairs are chosen
  (layout adjacency, inductive fault analysis).
- Parametric drift: single-parameter deviation, and whether the literature uses a standard
  deviation size.
- Whether there is an accepted *standard* fault list for analog, the way stuck-at is standard for
  digital, and if not, why not.

Report what fraction of published analog fault injection uses catastrophic versus parametric, if
that is stated anywhere.

**2. What do humans actually get wrong?**

Different question, different sources: design-error literature, schematic-review checklists, EDA
vendor guidance, and practitioner accounts. We want errors of *authorship*, not of manufacturing.

- Polarity and orientation: reversed polarised components, swapped differential inputs, an n-type
  where a p-type belongs.
- Connection errors: a terminal on the wrong net, a floating node, a missing connection, two nets
  accidentally merged by sharing a name.
- Wrong part: right value, wrong model; right model, wrong flavour.
- Value errors: a unit slip (picofarad for nanofarad), a decade slip, a transposed digit.
- Matching errors: a device that should match its twin and does not.
- Supply and bias errors: wrong rail, missing bias, a bulk tied to the wrong place.

For each, say how a reviewer normally catches it. That matters to us: a fault a human catches by
reading is a fault our agent can catch by reading.

**3. What can a SPICE netlist actually express?**

Our faults have to be one reversible line in `dut.spice` or `params.cir`. Some real failure modes
cannot be written that way. Say which of the above can be a single-line edit, which need two, and
which cannot be expressed at all in our format.

## Constraints that any proposal must respect

These are not negotiable; a proposed operator that breaks one is not usable.

1. **One line, uniquely identifiable.** The patch engine refuses an edit that is not exactly one
   complete line appearing exactly once. Multi-part faults are chains of such edits.
2. **Reversible to a byte-identical reference**, checked by fingerprint both ways.
3. **Inside the circuit only.** Never the testbench, the supplies, the stimulus, the control
   block, the model library or the grader.
4. **It must still simulate.** A fault that stops ngspice converging is rejected, not recorded.
5. **It must measurably break at least one visible specification**, or it is not a fault.
6. **No new file.** We can edit two files. Adding a device is possible only by rewriting an
   existing line, since we cannot insert one.

## What the answer must contain

- A taxonomy of fault types, with the literature's names, not invented ones.
- For each: can we inject it, do we inject it, and how many of our 153 instances use it.
- The gaps, ranked by how much they would change the benchmark — not by how easy they are.
- For each proposed new operator: the exact line transformation, which file, which constraint
  might bite, and roughly how many instances the current circuits could yield.
- An explicit list of what we cannot do and why, so nobody proposes it again.

## How to judge the answer

The useful output is the gaps, and a gap is only real if it would change what the benchmark
measures. "We do not inject X" is worth writing down only with a reason X would be harder or
different to find. Rank by that, and say plainly where the evidence is thin.

Cite sources for the literature claims. Where a claim is practitioner folklore rather than
published, say so.
