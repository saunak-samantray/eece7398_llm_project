# Audit prompt: find every bug in the code written on 5 December 2026

Written 5 December 2026, during the build. The code below was written fast, under a deadline,
by one author with no review. Several bugs were already found by accident *after* the code had
run — a fixed array slice that swept model names in as net names, a write loop that could leave
the dataset half-rewritten, a timeout smaller than the worst case it was wrapping. Each of those
was found by luck, not by looking. This prompt is the looking.

## What the code does

The project injects reversible faults into verified analog circuits to build a debugging
benchmark. A fault is one line changed in `dut.spice` or `params.cir`, recorded as a patch that
can be applied and reversed to a byte-identical original. An instance is kept only if it still
simulates, breaks at least one visible specification at the nominal operating point, reverses
exactly, and is distinct from the others.

## Files in scope

Changed today:
- `dataset-build/stage4-faults/fault_ops.py`   — fault operators; `nets()` / `node_tokens()` new
- `dataset-build/stage4-faults/generate.py`    — `Ctx.evaluate` timeouts now derived per circuit
- `dataset-build/patches.py`                   — `make_deletion`, `make_patch(block=)`
- `audit/tell_check.py`                        — the tell audit

Written today:
- `dataset-build/stage4-faults/expand.py`        — enumeration pass 1
- `dataset-build/stage4-faults/expand_wires.py`  — enumeration pass 3 (connectivity)
- `dataset-build/stage4-faults/expand_values.py` — enumeration pass 2 (value shapes)
- `dataset-build/stage4-faults/expand_summary.py`— cohort summary
- `dataset-build/stage4-faults/regen_removals.py`— rebuilds instances that used to leave a marker
- `dataset-build/stage4-faults/fix_tells.py`     — rewrites instances whose text betrays the fault
- `dataset-build/stage4-faults/fix_model_net.py` — SUPERSEDED by fix_tells.py; say so if it is a hazard
- `dataset-build/stage4-faults/prune_expand.py`  — deletes rejected candidates' working dirs

## What counts as a bug here

Rank by what it would corrupt, not by how ugly it is.

1. **Silent dataset corruption.** A record whose stored numbers do not match the netlist beside
   it. A partial write. A field dropped on rewrite so some instances carry it and others do not.
   A patch whose reversal is not checked, or checked against the wrong base.
2. **A wrong retention decision.** An instance kept that breaks no spec, or rejected though it
   does. A distinctness check that compares the wrong thing. A screening limit that rejects a
   slow-but-valid circuit as a failure.
3. **A leak or a tell.** Anything that lets the faulty netlist betray which line was edited:
   an added comment, an invented token, a value in a style nothing else in the file uses, a net
   named after a device model, spacing that no longer matches its siblings.
4. **A crash that loses work.** An exception that escapes a worker and takes a whole run down.
   A timeout smaller than the worst case it wraps. Work that cannot resume.
5. **Ordinary wrongness.** Off-by-one, a regex that matches a prefix where it meant a whole
   token, a dict key assumed present, an iterator that can raise StopIteration.

## Things already known — do not re-report these

- `nets()` once took tokens `[1:5]` of every X card and so admitted model names. Fixed.
- `regen_removals.py` once wrote case files and JSON interleaved. Fixed; it now stages first.
- `Ctx.evaluate` once used a flat 3600 s for a grid whose worst case is 5400 s. Fixed.
- 55 frozen instances carry `* removed X`. Being rebuilt right now; that is not a finding.
- Three instances use a decimal width in an all-integer deck. Being rewritten right now.

## Specific questions worth answering

- `make_deletion` anchors a deletion on a neighbouring line. What happens when the neighbour is
  not unique, when the doomed line is first or last in the file, or when two deletions in one
  chain are adjacent?
- `remake` rebuilds a patch against a different base. Can a chain's second part silently retarget
  the wrong line after the first part changed the text?
- The screening limit in `expand.py` is calibrated from one nominal point. What does it do to a
  circuit that is fast at nominal and slow at a corner?
- `expand_summary.py` counts categories. Can one instance be counted twice, or under a category
  its parts do not share?
- Does anything write to `instances/*/expanded-*.json` from two passes at once?
- `prune_expand.py` deletes directories. Enumerate every input under which it deletes something
  it should keep.

## Required output

A numbered list, worst first. For each:
- file and line
- what is wrong, in one sentence
- the exact input or sequence that triggers it
- whether it would corrupt already-generated data, or only affect future runs
- the smallest correct fix

If a file is clean, say so in one line. Do not pad. Do not restate the code back. A finding with
no trigger is a guess — mark it as one or leave it out.
