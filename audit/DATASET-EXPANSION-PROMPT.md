# Build prompt: widen the fault space

Written 5 December 2026, after `FAULT-TAXONOMY-2026-12-05.md`. Deadline: four hours.
Authorised by Saunak in the session of 5 December.

## What this asks for

The taxonomy found that our five operators sample a narrow and badly weighted slice of the real
fault space. This builds the missing parts and produces a new dataset cohort from them.

Not a redesign. The existing 153 instances stay exactly as they are; this is additive.

## The faults to build

Six operators. Every one was verified by hand on a real circuit before this prompt was written —
the measurements are in section 5 of the taxonomy.

| # | Operator | What it does | Verified on |
|---|---|---|---|
| 1 | `op_port_order` | transpose two positional terminals on a `.subckt` header or an internal subcircuit call | `lb_opamp_43_9` header, `filter_F2` call |
| 2 | `op_mirror_reverse` | point a device's gate at its own drain, or move a diode's gate off its drain | `lb_opamp_43_9` |
| 3 | `op_model_flavour` | change a transistor's threshold flavour, polarity unchanged | `bias_B1` both directions |
| 4 | `op_device_family` | change a passive's model family, footprint unchanged | `bias_B1` |
| 5 | `op_swap_type`, generalised | stop hard-coding the low-threshold model names | — |
| 6 | `op_parameter` value shapes | label the factor as a decade slip, a unit slip or a transposed digit | — |

And one thing that is not an operator: **raise the share of edits that move a wire.** The only
hard frequency number in the field puts wire errors at a quarter to a third of all real design
mistakes; we are at 5.4 %.

## Constraints — unchanged, and not negotiable

1. One line, appearing exactly once in the file.
2. Reversible to a byte-identical reference, checked by fingerprint both ways.
3. Inside the circuit only — never the testbench, supplies, stimulus, control block, model library
   or grader.
4. It must still simulate. A candidate that stops ngspice converging is rejected and recorded,
   not kept.
5. It must measurably break at least one visible specification, graded against that spec's own
   `op` and `limit`.
6. No new file and no new line — a device can only be altered, never inserted.

## How to decide what is in

Enumerate, do not fuzz. Walk every site each operator can reach in all ten circuits, then screen:

1. **Screen** at the nominal grid point only (1.8 V, 27 °C). Keep a candidate if it simulates and
   fails at least one visible spec. Record the rejects and their reason — the rejection table is
   part of the result, not waste.
2. **De-duplicate** by the fingerprint of the faulty file. Two operators can land on the same byte.
3. **Confirm** survivors over the full nine-point grid, three supplies by three temperatures.
4. **Reverse** every survivor: apply the inverse patch, check the file is byte-identical to the
   reference and that the circuit passes again. A candidate that fails this is a bug in the
   operator, not a fault — fix it or drop it.

## What the result must contain

- The new operators in `fault_ops.py`, each with a guard for the way it can go wrong.
- A cohort file per circuit, in the same shape as the existing `instances.json`, so the eval
  harness needs no changes.
- A rejection table: how many candidates each operator produced, how many simulated, how many
  broke a spec, how many survived de-duplication.
- An honest statement of what was not finished inside four hours.

## How to judge it

By the shape of the resulting mix, not the count. A hundred more value edits would be a worse
result than twenty port-order faults. The point of the exercise is the parts of the space we were
not in.
