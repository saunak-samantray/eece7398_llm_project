# Superseded trial-2 inputs for lb_opamp_8_7

Nothing here is deleted and nothing here is wrong. These are the inputs that
`trial2-p3-lb_opamp_8_7-final.json` was composed from. They live in a subdirectory for one
reason: they all match `merge_trial2.py`'s default glob and they all describe the same tasks,
so leaving them beside the composed file makes every merge refuse (correctly - it will not
choose between two files describing one task, because `-reconciled` sorts before `.json` and
the original would quietly win).

Read in order:

| file | what it is |
|---|---|
| `trial2-p3-lb_opamp_8_7.json` | the original run. Six cells were never measured: the account's usage limit refused the agent, so the row carries no grade. |
| `trial2-p3-lb_opamp_8_7-reconciled.json` | `reconcile_truncated.py` applied to the above. Three of the six had already submitted a candidate before being cut off; their grades were recovered from the checkpoint, with the candidate checksum verified. The other three had only candidate 0, the untouched faulty netlist, and were correctly refused. |
| `trial2-p3b-lb_opamp_8_7-redoB.json` | two of those three refused cells, re-run in a fresh run root. Both came back verified repairs. |
| `trial2-p3b-lb_opamp_8_7-redoC.json` | the third. It ran the full 900 s, made one simulator call, submitted nothing, and is a genuine condition-C failure, not a refusal: `usage_limited` is false. |

The composed file is `../trial2-p3-lb_opamp_8_7-final.json`, written by `supersede.py`, which
refuses to replace any row that already holds a measurement.

Three rows in the composed file are recovered from checkpoints and still carry
`infra_error`, `truncated` and `status: infrastructure_failure` while also carrying a real
`verified_repair` bool. That is deliberate - the grade is real and the interruption is real -
and it is why results are reported in two arms, truncated runs included and excluded.
