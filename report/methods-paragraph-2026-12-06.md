# Methods paragraph — corrected against the code, 2026-12-06

Pratosh drafted the paragraph below. Nine points were checked against the source. Five were
right. Four described a system we do not have. The corrected version comes first; what
changed and why is underneath, each with the file that settles it.

---

## Corrected paragraph

> We ran Claude Code headless (`claude -p`) as the repair agent: model Claude Opus 5,
> effort high, extended thinking on, command-line tool 2.1.326, all four pinned in a
> configuration file the runner refuses to start without.
>
> Each task runs in a throwaway workspace created outside any checkout, holding the faulty
> netlist pair and a `TASK.md` listing the visible specifications. A single fixed prompt of
> three sentences asks the agent to read the task and submit a repaired pair together with
> its diagnosis.
>
> The agent has no shell, no file access and no web access. It acts only through tools the
> harness provides, and the conditions differ only in how many:
>
> * **A** — two tools: `read_task` and `submit_candidate`. No simulator.
> * **B** — the same two plus `simulate`, which returns the measured value of each visible
>   metric, unformatted.
> * **C** — the same two plus `simulate`, which returns each visible metric with its target
>   interval, its deviation and a pass or fail mark.
>
> B and C run the identical measurement at the identical single operating point, the nominal
> supply at 27 °C. They differ only in how the result is written out. Neither names a faulty
> component and neither reveals a hidden check.
>
> There is no edit tool in any condition. A repair is made by submitting a complete pair of
> netlists, not by editing files in place, and every submission must carry a structured
> diagnosis naming the suspected elements, the fault category and the reasoning from symptom
> to cause. Only the last accepted submission is graded.
>
> Limits per run: 900 seconds, 30 turns, at most 5 candidate submissions, and in B and C at
> most 5 simulator calls.
>
> Grading re-simulates the submitted pair in ngspice 45.2 against the SKY130 models at nine
> operating points — three supply voltages by three temperatures, typical corner. A run
> counts as a verified repair only if all three of the following hold: the submission is
> legal, every visible specification passes, and a hidden test suite the agent never sees
> also passes. The diagnosis is scored separately for whether it located the right element
> and named the right fault category.

---

## What changed, and the file that settles it

| Pratosh wrote | The code says | Where |
|---|---|---|
| "a fresh, **offline** workspace" | The workspace is not network-isolated — it cannot be, the model is reached over the network. What is true is narrower and stronger: no shell, no file tools, no web tools, a throwaway home directory, and a working directory the preflight walks upward from to prove no checkout or `.claude` folder sits above it. | `agents.py:104`, `experiment.py:57` |
| "log a JSON diagnosis **before every edit**" | The prompt is three sentences and says nothing about logging or about edits. The diagnosis is a required argument of `submit_candidate`, so it travels **with** each submission, not before an edit. | `agents.py:95`, `candidate_tools.py:15` |
| "A: **read and edit** only" | There is no edit tool in any condition. A has exactly two tools, `read_task` and `submit_candidate`. This is the error most worth fixing: it describes a file-editing agent, and ours never edits a file. | `candidate_tools.py:13` |
| "B: raw output / C: structured pass/fail" — implying different measurements | Both call the same function at the same single operating point and differ only in formatting. Saying "raw output" invites the reading that B sees more of the circuit than C. It does not. | `simulate.py:42` |
| *(absent)* | The caps were missing: 5 candidate submissions, and 5 simulator calls in B and C. Without them the conditions sound unbounded. | `TASK.md` line 23 |
| *(absent)* | Verification needs three things, not two. Pratosh listed visible specifications and hidden tests; legality is the third and is checked first. | `runner.py:217` |

**Right, and kept unchanged:** headless `claude -p`; Claude Opus 5; 900 seconds and 30 turns;
ngspice 45.2 with SKY130 at nine operating points; diagnosis scored for element and category;
52 tasks × 3 conditions = 156 runs in trial 1, paired by task.

---

## One thing the paragraph cannot be used for yet

The trial 1 numbers behind it are not usable. 23 of those 52 tasks were on circuits whose
middle supply is 1.89 V, and until 2026-12-05 the simulator returned nothing at all on those
— every metric unmeasurable, no reason given, and the call budget still spent. Conditions B
and C were therefore silently identical to condition A on 44 % of the sample, which is
exactly the comparison the experiment exists to make.

The cause and the fix are recorded in `task_ctx.py:236`. Trial 2 is the first run where the
feedback conditions actually differ on every task.
