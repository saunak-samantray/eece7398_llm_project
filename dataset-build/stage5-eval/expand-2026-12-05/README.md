# Widening the fault space — 5 December 2026

Built to `audit/DATASET-EXPANSION-PROMPT.md`, which was itself written from
`audit/FAULT-TAXONOMY-2026-12-05.md`. Authorised by Saunak in the session of 5 December, who
asked for the dataset inside four hours and was away while it ran.

## Why

The taxonomy found that our five operators sample a narrow and badly weighted slice of the real
fault space. Two findings drove this build.

**The mix is backwards.** The only hard frequency number in the design-error literature — "wrong
signal source", 25–30 % of all design errors across three independent projects — is the category
we were thinnest in, at 14 of 258 edits. Our most-used operator, changing a number, maps to the
literature's least common category at 0.4–10 %.

**We inject slips, not mistakes.** Every one of the five is right-plan-wrong-execution. The
design-error literature puts mistakes at roughly three times slips. Of the mistake-shaped faults,
exactly one is expressible in our format: crossing wires at a hierarchy boundary.

## What was built

Three passes, all enforcing the original retention rule.

**Pass 1 — `expand.py`.** Six operators, four of them new kinds of fault:

- **port order** — transpose two positional terminals on a `.subckt` header or an internal
  subcircuit call. Terminals bind by position, not by name, so the line still parses and every
  net on it is real. Finding it needs a cross-reference to the definition or a comparison against
  a sibling call, which nothing else in the set requires.
- **reversed mirror** — tie a device's gate to its own drain, or break a reference's diode tie.
  `op_pin_swap` structurally could not reach these: it refuses a device whose two terminals are
  already the same net, so all 39 diode-connected devices were out of range.
- **wrong threshold flavour** — right polarity, right geometry, wrong device from the library.
- **wrong passive family** — same footprint, different material.
- **n/p swap for any flavour** — the original operator hard-coded the two low-threshold model
  names and so could not fire on the three circuits using the standard library.
- **named value shapes** — decade slip, unit slip, transposed digit, recorded separately because
  a decade slip announces itself and a transposed digit can only be caught by comparison.

**Pass 3 — `expand_wires.py`.** No new operators. `op_rewire`, `op_rewire_passive` and
`op_break_match` already existed; they were never enumerated. Four shapes: a gate on the wrong
signal, a source or bulk on the wrong rail, a terminal merged onto another node, and a matched
pair broken. For the LOADBench decks, which express a matched pair as two parameters holding the
same literal rather than through an alias, breaking the match means scaling one of the twins.

**Pass 2 — `expand_values.py`.** Value shapes for the three circuits whose sizing is not one
`.param` per line: fan_smc's continuation block and the two flat decks.

## The retention rule — unchanged

1. The candidate must still **simulate**.
2. It must measurably **fail at least one visible spec** at the nominal point, graded against
   that spec's own `op` and `limit`.
3. Reversing the patch must restore the reference **byte for byte**.
4. It must be **distinct** from everything already retained, here and in the frozen set.

Survivors are then re-run over the full nine-point grid.

## One deliberate difference from `generate.py`

`generate.py` re-simulates the reversed netlist to prove it passes. When the reversal is
byte-identical to the reference — which rule 3 has just established by fingerprint — that
simulation can only reproduce the reference check already run over all nine conditions at the top
of the script. It is skipped, and each record says so in its `reversal` field rather than
claiming a simulation that did not happen. A reversal that is **not** byte-identical is rejected
outright, so no instance is ever retained on an unproven reversal.

## Where the output goes

Per circuit, under `dataset-build/stage4-faults/instances/<circuit>/`:

- `expanded-instances.json` — pass 1
- `expanded-wires.json` — pass 3
- `expanded-values.json` — pass 2
- `expand/` — the working directory for every candidate, retained or rejected

Rejected candidates are kept with their reason. The rejection table is a result, not waste: it is
what tells us which parts of the fault space the circuits cannot carry.

The eval harness reads these through `task_ctx.instances(source='expanded')`. They are separate
files, for the same reason the subtle set is separate: merging them into `instances.json` would
silently change what a rerun of trial 1 means.

## Results

See `SUMMARY.md`, written by `expand_summary.py` once all three passes finished.
