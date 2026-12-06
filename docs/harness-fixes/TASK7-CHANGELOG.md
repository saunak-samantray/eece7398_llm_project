# Task 7 changelog — December 3, 2026

Working branch `jingshu/harness-fixes`, based on `github/main` at `d06dc5e`. The integration replay used the exact `diagnosis.py` from `github/pratosh/diagnosis-scoring` at `9ed59cc`.

## Electrical verdicts

The grader derives the supply × temperature grid from each circuit's specification. It rejects duplicate JSON keys, mismatched or empty grids, inconsistent statuses, malformed metric records and non-finite measurements. A valid simulator-reported null measurement fails the affected criterion. Evaluator protocol failures yield an unresolved verdict; a valid failed electrical requirement yields a scored failure.

H1 checks every non-nominal point. H2/H3 use the actual nominal log. Each applicable H4 worst-case probe needs a reading at every required point. The grader records non-applicable checks explicitly and requires every applicable check to pass. The clean candidate, visible measurements, available evaluator output and atomic electrical-grade JSON are retained in the per-run archive. A malformed or missing diagnosis log has its own errors. Valid records survive a damaged neighboring line.

## Candidate protocol

- The harness holds both netlist files and their length-framed SHA-256 digest in a private per-task SQLite database. Initial ID 0 is the starting circuit. A task can accept five subsequent, distinct pairs. Duplicate submissions and a sixth candidate generate rejection events. A completed agent that makes no edit can finish with an explicit initial fallback. A missing file or an unsubmitted final edit is an invalid submission.
- A has zero feedback calls. B/C can measure ID 0 once, using one of five total calls. Each candidate can reserve at most one call. A serialized transaction charges the call before work begins. A single-use ticket selects the immutable bytes for measurement. A failed or interrupted evaluation consumes its reservation. Changing the public counter has no effect on authorization.
- The model receives a narrow stdio MCP tool interface. It can read the public task, submit both netlists and a diagnosis, and request feedback when allowed. Built-in filesystem and execution tools are disabled. Only the configured task server is requested. This boundary assumes a trusted host and CLI configuration. Operator-run Python, database access and the grader are privileged components. Changing the tool interface changes the experimental apparatus and should be recorded for the next trial. The CLI distinguishes the available tool set from its permission list. [Anthropic CLI reference](https://code.claude.com/docs/en/cli-reference)
- The hard agent wall cap is 900 s. The 120,000 token threshold is monitored. The task history records each candidate hash, accepted submissions, refusals, call state, public nominal feedback and the last accepted ID. The private SQLite file retains the snapshot bytes.

## Accounting and recovery

The scheduler writes a manifest before dispatch and a journal as each attempt finishes. The latest row for each scheduled identity is authoritative. A stopped batch includes outstanding slots as unresolved. Resume validates the schedule, keeps completed measurements, preserves a torn final append separately, and retries eligible slots. The archive preserves the previous per-job attempt on retry. Separate batch locks protect the output and run directory.

The results report scheduled, evaluable, verified, unresolved and infrastructure-failure counts, plus agent failures/timeouts, grader timeouts and invalid submissions. Infrastructure failures, including grader timeouts, form part of the unresolved count. Invalid submissions are evaluable failures. An agent timeout can have a completed electrical verdict on its latest eligible pair. The results include both verified/scheduled and verified/evaluable rates. The historical `aggregate` view retains the evaluable denominator. The team should choose the primary rate for the paper.

## Validation

| Code under test | Frozen 44, pass / fail | Tasks 4–6, pass / fail | Task 7, pass / fail |
|---|---:|---:|---:|
| Current working tree | 31 / 13 | 6 / 0 | 24 / 0 |
| Same changes with Pratosh's scorer | 34 / 10 | 6 / 0 | 24 / 0 |

The ten frozen-suite failures shared by both versions have four causes:

- Six positive electrical assertions use a fixture that emits only the nominal H4 log. The complete visible JSON cannot supply the eight missing slew measurements. A separate sensitivity run supplied the same synthetic probe data at the eight missing corners. All six original assertions then passed. The table above reports the unmodified fixture.
- Two assertions expect the previous Read/Edit/Write and Bash CLI permission lists. The model now submits through the task server.
- One assertion credits the starting pair after a nonzero agent exit with no accepted submission. The runner preserves the electrical checkpoint and records the scheduled agent attempt as unresolved.
- One assertion expects `aggregate.tasks` to include infrastructure failures. The all-scheduled view is in `accounting`; both denominators are explicit.

The current branch also lacks Pratosh's three fixes for exact-repair edit consistency, multiple parameter declarations and undefined constant-label kappa. The Task 4–6 feedback error test now gives each independent payload its own task budget. Its original assertions remain in place.

The new tests include SQLite contention, ticket replay, counter tampering, a real local stdio tool-list exchange, batch interruption/resume, full synthetic grids, invalid output, corrupt diagnoses and all ten archived reference hidden suites. Neither Claude nor a fresh SPICE simulation ran. The live model adapter and native electrical behavior remain unverified in this environment. The [Oracle handoff](ORACLE-CHECK.md) supplies the real-simulator commands and acceptance checks.
