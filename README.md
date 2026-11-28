# EECE 7398: circuit debugging benchmark

The proposal calls for verified analog reference circuits, reversible injected faults, and an evaluation of Claude Code with no, raw, and structured simulation feedback. The proposal snapshot is in `docs/proposal-reference.tex`; confirm it is the final submitted version before treating it as authoritative.

## Current laptop setup

Ubuntu 24.04, Python 3.12.3 and Git are available. ngspice 42 was extracted from Ubuntu's `42+ds-3build1` amd64 package into `.local/ngspice` without a system install. Run:

```bash
python3 smoke/check_setup.py
```

This executes a passive RC low-pass deck and checks its AC response against the analytical transfer function at 10 Hz and 1 kHz. It is a simulator smoke test, not a benchmark reference or a validated fault. The locally extracted binary reports that it cannot find `spinit` and emits an AC measurement parsing warning; the requested measurements are produced and checked. Resolve these initialization warnings before relying on more complex models. No Python packages are needed for the check. `.local` is machine-specific and should not be committed.

Claude Code, SKY130 models, and the benchmark datasets have not been installed or verified. No agent trials or practical reference validations have been run.

## Next steps

1. Reproduce a source circuit and its testbench in its documented environment, record upstream revision and license, and inspect model dependencies.
2. Define visible requirements from source documentation and verify nominal and corner behavior with margin. Independently author and freeze hidden checks as described in the proposal.
3. Implement one reversible mutation and verify baseline pass, faulty fail, and restored pass before seeded fuzzing.
4. Build isolated agent workspaces, feedback wrappers, and an independent grader; pilot on development designs before freezing the evaluation.

Candidate sources and initial screening notes are in `docs/candidate-sources.md`. Never expose reference circuits, fault patches, or hidden tests to the evaluated agent.
