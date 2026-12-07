# Orphaned condition-B attempt: lb_opamp_43_9 / rb4-struct-remove-diode-load

Preserved 2026-12-07 04:23. This directory is evidence, not a result. Nothing
here may be merged into a results file.

## What happened

The easy-tier batch on `lb_opamp_43_9` ran conditions A then B starting 01:14
on 2026-12-07. It was stopped at 01:26, before condition C, because the
remaining usage would not have covered all of C and the shortfall would have
landed entirely on one condition.

This task's condition-B attempt had already finished when the stop landed. The
agent is complete and recorded. The grading is not.

## The agent finished (agent.json)

| field | value |
|---|---|
| `subtype` | `success` |
| `exit_code` | 0 |
| `is_error` | false |
| `timed_out` | false |
| `turns` | 4 of 30 |
| `wall_s` | 190.9 of 900 |
| `sim_calls` | 0 of 5 |
| `cost_usd` | 0.684399 |
| `tokens_total` | 42364 |

`candidate-history.json` shows two candidates submitted (ids 0 and 1,
`last_accepted` 1). The agent's own summary names the fault as
`XDiodeTransistorNmos1` deleted from `dut.spice` while `params.cir` kept its
orphaned sizing. The submitted netlist pair is preserved here as
`submitted-dut.spice` and `submitted-params.cir`.

## The grading did not finish, so there is NO verdict

A complete `graded/` directory holds seven entries:

    dut.spice  electrical-grade.json  evaluator.stdout  hidden  params.cir  vis  visible.json

This attempt's held four:

    dut.spice  params.cir  vis  visible.json

`electrical-grade.json`, `evaluator.stdout` and `hidden/` were never written.
The hidden-specification evaluation is what sets `verified_repair`, so this
attempt has no pass or fail. `graded-visible.json` carries only `conditions`,
`diagnostics`, `points` and `simulation_ok` - raw simulation output.

This is why the attempt never reached
`trial2-tier-lb_opamp_43_9-easy.json.jsonl`, which holds six rows, all
condition A.

## Why it is not being recovered

The replacement batch scheduled for 04:25 re-runs all six easy-tier tasks in
conditions B and C into a fresh run root
(`/var/tmp/trial2-tier-43_9-easy-bc-runs`) and a fresh output file
(`trial2-tier-lb_opamp_43_9-easy-BC.json`). That batch therefore makes a second
paid attempt at this one cell.

`model-attempt.started` exists so a second paid attempt cannot *silently*
replace a first. This one is not silent: the first attempt is preserved here
and in `/var/tmp/trial2-tier-43_9-easy-runs-SUPERSEDED-B/`, both READMEs say so,
and because the first attempt carries no verdict there is no result for the
second to overwrite. The cost of the first attempt, $0.68, is spent either way.

The alternative was to adjudicate offline - run the evaluator on the preserved
netlist pair above to produce the missing verdict. That was not done, because
it would grade one cell of the sample by a different route than the other
eleven. If that is ever reconsidered, everything needed is in this directory.

## The other three condition-B cells

`po-hdr-simpletwostage-15`, `-24` and `-35` were in flight when the stop landed.
Their agent processes survived the driver as orphans, hung with no process
reading their output, and were terminated by PID at 04:22. They produced
nothing: zero-byte `diagnosis.jsonl`, no grade. They hold a
`model-attempt.started` marker and nothing else, and are quarantined in
`/var/tmp/trial2-tier-43_9-easy-runs-SUPERSEDED-B/`.
