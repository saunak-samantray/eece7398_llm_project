# Trial 1 run evidence

The per-run record for all 156 trial 1 runs: 52 held-out fault instances, each attempted
under conditions A, B and C by Claude Code. Results file: `trial1-complete-2026-12-01.json`.

One folder per run, named `<circuit>__<instance>__<condition>__claude`.

| file | what it is |
|---|---|
| `agent.json` | what the agent did: turns, tokens, cost, wall time, exit code, whether it timed out |
| `workspace/TASK.md` | the task as the agent received it |
| `workspace/spec.json` | the visible requirements it was given |
| `workspace/diagnosis.jsonl` | the agent's own diagnosis records, one per edit it made |
| `workspace/dut.spice`, `params.cir` | the netlist as the agent left it |
| `graded/dut.spice`, `params.cir` | the clean copy taken out of the workspace for grading |
| `graded/visible.json` | the measurements, all nine supply/temperature points |

## What was left out, and why

The full `runs/` directory on the build machine is **722 MB across 56,130 files**, because each
grading writes a complete ngspice working folder for every one of the nine conditions:
`testbench.cir`, `.spiceinit`, `run.log` and copies of the netlist, 4,812 `run.log` files in all.

Those are regenerable — re-grading the netlists in `graded/` reproduces them exactly — so they are
excluded here and gitignored in the repository. This bundle is 8.6 MB and carries every file that
records a decision rather than a simulator's working.

To regenerate the full output for any run:

```bash
python3 -c "
import sys; sys.path.insert(0,'dataset-build/stage5-eval')
import grader, task_ctx
print(grader.grade('<that run>/graded', '/tmp/regraded', task_ctx.Circuit('<circuit id>')))
"
```
