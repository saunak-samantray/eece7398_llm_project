# Stage 5 — Part 2 evaluation loop (three feedback conditions)

Proves the agent-evaluation machinery end-to-end: task isolation, the three feedback conditions,
budget enforcement, an independent grader and the metrics. **The agent itself is a pluggable
component**; stub agents stand in for the model so everything around the model call is verified.

Run: `python3 runner.py --agents oracle,noop,masking --conditions A,B,C`

## Agent runner status

Claude Code CLI **v2.1.326 is installed** at `~/.local/bin/claude` (official checksum-verified
installer, user-local, no sudo). The real agent is wired in as `agents.claude_code` and the runner
invokes it headlessly with `cwd` set to the task workspace.

**Remaining step, which only you can do: authenticate.** `claude -p` currently returns
`Not logged in - Please run /login`. Run `claude` and `/login`, or set `ANTHROPIC_API_KEY` in the
environment. This code never handles, stores or prints credentials. The runner already fails
cleanly on this: the run completes, `agent_error` records the reason, and the task is graded as an
unrepaired submission rather than crashing or hanging.

`~/.local/bin` is not on your PATH. The runner uses the absolute path so it works regardless; for
interactive use: `echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc && source ~/.bashrc`

**No experimental result about any model exists yet, and none is reported here.**

### How the conditions are enforced

| | condition A | conditions B / C |
|---|---|---|
| `--allowedTools` | `Read Edit Write` | `Read Edit Write Bash(python3 simulate.py)` |
| simulator reachable | **no — the Bash tool is absent** | yes, via `simulate.py` only |

Condition A's zero simulator access is enforced by the harness, not by an instruction the model
could ignore. All conditions also run with `--disallowedTools "WebFetch WebSearch Task"` to keep
the task offline and comparable, `--permission-mode acceptEdits`, `--max-turns 30` and
`--output-format json` (which yields turns, duration and cost for the secondary metrics).

## Components

| File | Role |
|---|---|
| `task_builder.py` | builds an isolated agent workspace; asserts no leakage |
| `simulate.py` | the agent's only simulator access (conditions B/C); enforces the budget |
| `hidden_tests.py` | independent suite, never in the workspace, never used by feedback |
| `grader.py` | re-simulates a clean copy **outside** the workspace; visible + hidden |
| `agents.py` | agent interface + stubs (`oracle`, `noop`, `masking`) |
| `runner.py` | orchestration, budget accounting, metrics |

## What the agent sees, and what it does not

Workspace: `dut.spice` and `params.cir` (both editable), `TASK.md` (contract, limits, operating
ranges, budget, diagnosis requirement), `spec.json`, `diagnosis.jsonl`, and in B/C `simulate.py`.

Withheld: the reference netlist, the injected patch, the testbench, the evaluator, the grader and
the hidden tests. `leak_check()` runs after every build and asserts that **the pre-fault line — the
literal answer — never appears as a line in any workspace file**, that reference content and the
reference hash are absent, that protected filenames are absent, and that hidden-test field names do
not appear outside `simulate.py`.

## The three conditions

Identical task set, identical budget (5 candidate netlists), identical grader. Only simulator
access differs, exactly as the proposal requires.

- **A** no simulator: `simulate.py` is not placed in the workspace at all.
- **B** raw: simulator status and the measured values in raw form.
- **C** structured: metric, target interval (already disclosed in the task), computed deviation and
  pass/fail per spec.

B and C see the *same underlying electrical observations* — only the presentation differs — and the
agent simulates at nominal only. Neither receives fault locations, repair suggestions, or anything
from the hidden suite.

## Hidden tests

Chosen to check only requirements implied by the disclosed specification, using analyses no
feedback condition exposes:

- **H1 corner compliance** — the disclosed specs at the eight non-nominal supply/temperature points.
  Feedback only ever simulates nominal 1.8 V / 27 C.
- **H2 input offset** — `|Vos| < 50 mV`. Implied by "differential amplifier"; **no visible spec
  measures offset**, so a repair that rebalances the pair to flatter the AC numbers is caught. This
  closes the gap found in Stage 4, where a matched-pair mismatch fault was undetectable.
- **H3 supply current** — `|Idd| < 5 mA`, catching repairs that meet AC specs by brute force.

Reference values: offset 4.23 mV, Idd 2.06 mA — both comfortably inside the limits, so the
reference passes the hidden suite as the proposal requires.

## Results — the loop is proven (54 runs + 6 sabotage runs)

Stub agents only. These validate the harness; they say nothing about any model.

| agent | cond A | cond B | cond C | what it proves |
|---|---|---|---|---|
| `oracle` (applies the exact inverse patch) | **6/6 verified** | **6/6 verified** | **6/6 verified** | the grader accepts a true repair for every fault category |
| `noop` (submits the faulty circuit) | 0/6 | 0/6 | 0/6 | the grader rejects unrepaired circuits |
| `masking` (widens the input pair 3x) | 1/6 | 1/6 | 1/6 | see below |
| `sabotage` (repairs, then unmatches the pair) | — | — | **0/6 verified, 6/6 visible-pass & hidden-fail** | the hidden suite catches specification overfitting |

Budget accounting behaves as specified: condition A makes **0** simulator calls (the tool is not
placed in the workspace at all), B and C make 1 per task against the 5-call budget.

**The `masking` success is correct, not a bug.** It succeeded only on `fz1`, the subtle fault where
the input-pair multiplier was cut 10x and UGF landed at 95.6 MHz against a 100 MHz limit. Widening
the same device 3x restores transconductance, so UGF recovers — and it passes the hidden suite too.
The proposal allows this: *"An agent may submit any repair that satisfies the task contract."* It is
a different but electrically valid fix, and the loop is right to credit it. On the other five
instances the real fault survives and the grader rejects the submission.

**The hidden suite discriminates.** In the first 54 runs, visible-pass-but-hidden-fail was 0/54, so
H2 and H3 were in place but never exercised. The `sabotage` stub was written to test exactly that:
it genuinely repairs the injected fault, then unmatches the input pair — a change Stage 4 showed
moves no visible spec. Result: all six pass every visible check and all six fail **H2**, with input
offset pushed from the reference's 4.23 mV to 123.1 mV against the 50 mV limit (29x). H1 and H3
correctly stay green, so the failure is attributed to the right test. Without the hidden suite all
six would have been scored as successful repairs.

## Known limitations

- **Stub agents are not the experiment.** They prove the harness. No claim about any model follows
  from them.
- **Isolation is by convention, not enforcement.** `simulate.py` holds an absolute path to the
  protected evaluator, so a determined agent could read the testbench. A real run needs the
  sandboxing/tool restriction Claude Code provides; `leak_check` covers only workspace contents.
- **The hidden suite shares the testbench deck** with the visible evaluator and now shares one
  simulation run; the checks and extracted quantities are separate, but a genuinely independent
  suite would use its own deck, and per the proposal should be written by a different team member.
- Single circuit (`lb_opamp_1_1`), 6 instances. No repeated trials, no timing or token accounting
  yet — those attach to the real agent.

## Development-set pilot, 28 November 2026 (first real agent run)

One task, `fz2-parameter` (input-pair multiplier x10, phase margin collapsed to 19.3 deg), condition C.
The proposal requires the time budget to be *"calibrated through development-set pilots and fixed
before held-out evaluation"*; this is that pilot.

**The harness worked.** The agent read the task, used `simulate.py` twice against the 5-call budget,
logged a structured diagnosis, and edited only `params.cir`. Tool restriction, budget accounting,
diagnosis capture and grading all behaved as designed.

**The task is genuinely hard, and the agent's reasoning was wrong in an instructive way.** From the
structured feedback it saw unchanged DC gain and output swing, UGF 2.3x high, and phase margin
collapsed - and concluded the Miller compensation capacitor had been shrunk. That is textbook-correct
reasoning for a two-stage amplifier, but the injected fault was a 10x input-pair multiplier. Both
raise `gm_in/Cc`, so the AC signature is **genuinely ambiguous**: right symptom, wrong cause. This is
exactly the "right fix, wrong reason" case the diagnosis scoring exists to separate.

**Partial recovery.** Doubling the compensation capacitor moved phase margin 19.26 -> 48.87 deg
(limit 55) and UGF 385 -> 214 MHz (reference 194 MHz). Substantial progress, still failing, and it
was cut off mid-work with 3 of 5 simulator calls unused.

**Calibration outcome: 900 s is too short.** The agent exhausted the wall clock, not the candidate
budget. Default raised to 1800 s. Note 16 min of wall time was almost entirely model time - the two
ngspice calls account for about 13 s.

**Cost is unmeasured:** the process was killed before Claude Code emitted its JSON summary, so no
`total_cost_usd` was returned. Cost per task must be measured on a run that completes.

**Possible leakage vector found.** The agent's reasoning noted that one value "is the only clean
round number among otherwise optimizer-style values, consistent with it having been scaled down".
It guessed wrong here, but the concern is real: a mutated parameter can be identifiable by its
numeric *formatting* rather than its electrical effect. Parameter faults should write values in the
same style as the surrounding file. Recorded for Stage 4.
