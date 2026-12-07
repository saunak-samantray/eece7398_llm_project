# Trial 2 handoff: hard instances, three machines

Written 2026-12-06. Everything below is already in the repository on `main`.

## What trial 2 is for

Trial 1 hit a ceiling. All three feedback conditions repaired 96 to 98 percent of
tasks and localised 98 percent, so the statistical test could not tell them apart
(p = 1.0 on every pair). The only thing that separated them was cost: condition A
finished about 77 seconds and about 3,400 tokens cheaper per task than condition B.

A ceiling means the tasks were too easy, not that the conditions are the same. So
trial 2 runs only HARD tasks: the ones where the broken circuit fails exactly one
visible specification. One failing number is the least information an agent can be
given, so if the conditions differ at all, they differ here.

## The task list

There are 182 hard instances in the 780-task dataset. Running all of them under all three
conditions would be 504 agent runs, roughly 22 million tokens. That is more than we
need. The sample below is 76 tasks, at most 9 per circuit, drawn with a fixed random
seed (7) so anyone can regenerate the identical list. 76 tasks x 3 conditions = 228 runs.

Nine per circuit is the cap because the confidence intervals in the report resample
whole circuits, not individual tasks. With ten circuits, adding more tasks inside a
circuit barely narrows the interval. Breadth across circuits is what buys precision.

The exact list lives in `dataset-build/stage5-eval/trial2-hard-sample.json`.

- `bias_B1_beta_multiplier` — 9 tasks
- `fan_smc` — 1 tasks
- `filter_F1_sallen_key_lp4` — 6 tasks
- `filter_F2_tow_thomas` — 6 tasks
- `lb_opamp_1_1` — 9 tasks
- `lb_opamp_33_7` — 9 tasks
- `lb_opamp_43_9` — 9 tasks
- `lb_opamp_47_9` — 9 tasks
- `lb_opamp_8_7` — 9 tasks
- `ref_R1_bandgap` — 9 tasks

## Before you spend a single token

Three checks. If any one of them fails, your results cannot be merged with ours.

**1. The simulator must be the same build.** ngspice is NOT in the repository (it is
too large), so you have to install it yourself, and it has to be version 45.2.
Different versions give slightly different numbers, and a task that fails a
specification under one version can pass under another.

```bash
tools/ngspice-45.2/bin/ngspice -v | head -2
```

That must print `ngspice-45.2`. If the folder is missing, build it from source into
exactly that path — the scripts look for it there and nowhere else.

**2. The agent binary must be where the runner looks for it.**

```bash
ls -l ~/.local/bin/claude
```

The path is hardcoded in `agents.py`. If your install is somewhere else, make a link:
`ln -s "$(which claude)" ~/.local/bin/claude`

**3. Run one single task first and look at it.** Do not launch the whole batch blind.
The one-task command is in your section below.

## The pins file

`experiment.py` validates this strictly and supplies no defaults on purpose. It must have
these four keys and nothing else:

```json
{
  "model": "claude-opus-5",
  "cli_version": "2.1.326",
  "effort": "high",
  "thinking": true
}
```

- `model` — an explicit versioned id. A name containing `latest` is rejected, because a
  moving target makes the run unrepeatable.
- `cli_version` — three numbers. It is compared against what `claude --version` prints on
  your machine and the run refuses to start if they differ, so **all three of us need the
  same CLI build**. Saunak's is `2.1.326`.
- `effort` — one of `low`, `medium`, `high`, `xhigh`, `max`.
- `thinking` — true or false, not a string.

The preflight also records the SHA-256 of the binary it ran, so the trial can state exactly
what produced it. The values above are a FORMAT EXAMPLE, not a decision: Jingshu picks them.

## Your tasks

Every command below needs three things the runner now demands for a real-agent run:

- `--experiment-config` — the approved pins file (model, CLI version, effort, thinking).
  Jingshu sets these; put the file at `~/trial2-pins.json`.
- `--live-root` — a scratch directory the agent runs in. It **must not** sit under any
  git checkout or anywhere with a `.claude` folder above it, and the preflight walks all
  the way up to check. That rules out your home directory, because `~/.claude` exists on
  any machine running Claude Code. Use `/var/tmp`.
- `--run-root` — where per-task evidence is kept.

Make them once:

Each command below creates the directories it names, so there is nothing to make by
hand. Every command has its own pair, so no two can tread on each other even when run
on the same machine.

Credentials: either your Claude Code sign-in or an API key works, and you do not need
to buy credits. The runner builds a clean environment per task. If `ANTHROPIC_API_KEY`
is set it passes only that key; if it is not, it exposes only the directory holding your
sign-in, and nothing else of yours is reachable. Which route was used is recorded with
every run as `auth`, because which account paid for a number is part of what produced
it. (Before commit 987c410f the agent ran under `--bare`, which reads an API key and
never a sign-in; that is why this used to say a key was required.)

### Person 1 — 27 tasks, 81 agent runs

Smoke test first — one task, one condition:

```bash
cd dataset-build/stage5-eval && python3 runner.py --agents claude --conditions A --split all --faults all --circuit bias_B1_beta_multiplier --instances df-XR0 --workers 1 --experiment-config ~/trial2-pins.json --live-root /var/tmp/trial2-smoke-p1-live --run-root /var/tmp/trial2-smoke-p1-runs --out smoke-p1.json
```

Then the real run, one command per circuit. Each has its own output file, its own
archive directory and its own scratch directory, so none of them can collide. Run them
one after another anyway: they would otherwise compete for the same cores and each
would be slower than both run in sequence.

Do NOT add `--resume` to these. `--resume` means "continue THIS command", and the
runner enforces that by comparing the job list against the manifest it wrote the first
time. A second circuit resumed into the first circuit's output file is a different job
list, so it stops with `resume schedule differs from the original manifest`. The only
correct use of `--resume` is re-running one of these commands unchanged after it was
interrupted.

Do NOT merge circuits into one command either. `--instances` filters by name only,
across every circuit named in `--circuit`, and the names repeat between circuits — 9
repeats inside Person 1's three circuits, 68 inside Person 2's, 60 inside Person 3's.
Merging would silently add tasks nobody chose.

```bash
cd dataset-build/stage5-eval && python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit bias_B1_beta_multiplier --instances df-XR0,fl-XM1-lvt,mr-release-XM1-o2,mr-release-XM1-r1,mr-release-XM3-o1,rb4-struct-remove-diode-load,vs-decade_up-XM1.m,vs-decade_up-XM1.w,wr-gate-XMo2-sR --workers 4 --grade-workers 4 --experiment-config ~/trial2-pins.json --live-root /var/tmp/trial2-p1-bias_B1_beta_multiplier-live --run-root /var/tmp/trial2-p1-bias_B1_beta_multiplier-runs --out trial2-p1-bias_B1_beta_multiplier.json
```

```bash
cd dataset-build/stage5-eval && python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit lb_opamp_43_9 --instances mr-diode-XNormalTransistorNmos10,mr-diode-XNormalTransistorPmos13,mr-diode-XNormalTransistorPmos19,sb1-subtle-1,sb11-subtle-2,sb2-subtle-1,sb3-subtle-1,wr-gate-XNormalTransistorNmos8-FirstStageYs,wr-rail-bulk-XNormalTransistorNmos12-sourcePmos --workers 4 --grade-workers 4 --experiment-config ~/trial2-pins.json --live-root /var/tmp/trial2-p1-lb_opamp_43_9-live --run-root /var/tmp/trial2-p1-lb_opamp_43_9-runs --out trial2-p1-lb_opamp_43_9.json
```

```bash
cd dataset-build/stage5-eval && python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit ref_R1_bandgap --instances df-Xrb1,df-Xrb3,df-Xrb9,fl-xmp3-1v8,fz2-structural,np-xmp1,np-xmp2,np-xmp4,np-xmp6 --workers 4 --grade-workers 4 --experiment-config ~/trial2-pins.json --live-root /var/tmp/trial2-p1-ref_R1_bandgap-live --run-root /var/tmp/trial2-p1-ref_R1_bandgap-runs --out trial2-p1-ref_R1_bandgap.json
```


### Person 2 — 24 tasks, 72 agent runs

Smoke test first — one task, one condition:

```bash
cd dataset-build/stage5-eval && python3 runner.py --agents claude --conditions A --split all --faults all --circuit filter_F1_sallen_key_lp4 --instances mr-diode-XNormalTransistorPmos8 --workers 1 --experiment-config ~/trial2-pins.json --live-root /var/tmp/trial2-smoke-p2-live --run-root /var/tmp/trial2-smoke-p2-runs --out smoke-p2.json
```

Then the real run, one command per circuit. Each has its own output file, its own
archive directory and its own scratch directory, so none of them can collide. Run them
one after another anyway: they would otherwise compete for the same cores and each
would be slower than both run in sequence.

Do NOT add `--resume` to these. `--resume` means "continue THIS command", and the
runner enforces that by comparing the job list against the manifest it wrote the first
time. A second circuit resumed into the first circuit's output file is a different job
list, so it stops with `resume schedule differs from the original manifest`. The only
correct use of `--resume` is re-running one of these commands unchanged after it was
interrupted.

Do NOT merge circuits into one command either. `--instances` filters by name only,
across every circuit named in `--circuit`, and the names repeat between circuits — 9
repeats inside Person 1's three circuits, 68 inside Person 2's, 60 inside Person 3's.
Merging would silently add tasks nobody chose.

```bash
cd dataset-build/stage5-eval && python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit filter_F1_sallen_key_lp4 --instances mr-diode-XNormalTransistorPmos8,rb5-param-passive-cap,rb6-param-passive-res,sb1-subtle-1,sb2-subtle-1,sb3-subtle-1 --workers 4 --grade-workers 4 --experiment-config ~/trial2-pins.json --live-root /var/tmp/trial2-p2-filter_F1_sallen_key_lp4-live --run-root /var/tmp/trial2-p2-filter_F1_sallen_key_lp4-runs --out trial2-p2-filter_F1_sallen_key_lp4.json
```

```bash
cd dataset-build/stage5-eval && python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit lb_opamp_1_1 --instances fz1-parameter,mr-diode-XNormalTransistorPmos8,mr-release-XDiodeTransistorNmos1-in1,mr-release-XDiodeTransistorPmos2-FirstStage-0025,mr-release-XDiodeTransistorPmos2-in1,mr-release-XDiodeTransistorPmos2-in2,vs-decade_down-odeTransistorNmos1-0034,vs-decade_up-odeTransistorPmos2-0040,vs-transpose_1-malTransistorNmos3 --workers 4 --grade-workers 4 --experiment-config ~/trial2-pins.json --live-root /var/tmp/trial2-p2-lb_opamp_1_1-live --run-root /var/tmp/trial2-p2-lb_opamp_1_1-runs --out trial2-p2-lb_opamp_1_1.json
```

```bash
cd dataset-build/stage5-eval && python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit lb_opamp_47_9 --instances fz5-parameter,mr-diode-XNormalTransistorPmos23,sb2-subtle-1,sb5-subtle-3,sb6-subtle-2,sb7-subtle-3,vs-decade_up-odeTransistorNmos3,vs-transpose_0-odeTransistorNmos3,wr-gate-XNormalTransistorNmos9-inputVoltage --workers 4 --grade-workers 4 --experiment-config ~/trial2-pins.json --live-root /var/tmp/trial2-p2-lb_opamp_47_9-live --run-root /var/tmp/trial2-p2-lb_opamp_47_9-runs --out trial2-p2-lb_opamp_47_9.json
```


### Person 3 — 25 tasks, 75 agent runs

> `fan_smc` is one task but a slow one: grading re-runs the simulator over nine
> points, about 46 minutes of processor time per run. Run that circuit last.

Smoke test first — one task, one condition:

```bash
cd dataset-build/stage5-eval && python3 runner.py --agents claude --conditions A --split all --faults all --circuit filter_F2_tow_thomas --instances mr-release-XDiodeTransistorNmos1-FirstStage-0073 --workers 1 --experiment-config ~/trial2-pins.json --live-root /var/tmp/trial2-smoke-p3-live --run-root /var/tmp/trial2-smoke-p3-runs --out smoke-p3.json
```

Then the real run, one command per circuit. Each has its own output file, its own
archive directory and its own scratch directory, so none of them can collide. Run them
one after another anyway: they would otherwise compete for the same cores and each
would be slower than both run in sequence.

Do NOT add `--resume` to these. `--resume` means "continue THIS command", and the
runner enforces that by comparing the job list against the manifest it wrote the first
time. A second circuit resumed into the first circuit's output file is a different job
list, so it stops with `resume schedule differs from the original manifest`. The only
correct use of `--resume` is re-running one of these commands unchanged after it was
interrupted.

Do NOT merge circuits into one command either. `--instances` filters by name only,
across every circuit named in `--circuit`, and the names repeat between circuits — 9
repeats inside Person 1's three circuits, 68 inside Person 2's, 60 inside Person 3's.
Merging would silently add tasks nobody chose.

```bash
cd dataset-build/stage5-eval && python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit filter_F2_tow_thomas --instances mr-release-XDiodeTransistorNmos1-FirstStage-0073,sb1-subtle-1,sb5-subtle-2,sb6-subtle-2,sb7-subtle-2,sb8-subtle-3 --workers 4 --grade-workers 4 --experiment-config ~/trial2-pins.json --live-root /var/tmp/trial2-p3-filter_F2_tow_thomas-live --run-root /var/tmp/trial2-p3-filter_F2_tow_thomas-runs --out trial2-p3-filter_F2_tow_thomas.json
```

```bash
cd dataset-build/stage5-eval && python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit lb_opamp_33_7 --instances fz2-structural,fz5-connectivity,mr-diode-XNormalTransistorNmos12,mr-diode-XNormalTransistorNmos9,mr-diode-XNormalTransistorPmos16,po-hdr-simpletwostage-12,vs-transpose_0-odeTransistorNmos1-0047,wr-gate-XNormalTransistorNmos9-inputVoltage,wr-rail-bulk-XNormalTransistorNmos7-sourcePmos --workers 4 --grade-workers 4 --experiment-config ~/trial2-pins.json --live-root /var/tmp/trial2-p3-lb_opamp_33_7-live --run-root /var/tmp/trial2-p3-lb_opamp_33_7-runs --out trial2-p3-lb_opamp_33_7.json
```

```bash
cd dataset-build/stage5-eval && python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit lb_opamp_8_7 --instances bmlit-DiodeTransistorNmos1-x1.6,fz1-parameter,fz5-connectivity,sb11-subtle-2,sb3-subtle-1,sb4-subtle-1,sb5-subtle-2,vs-decade_down-odeTransistorPmos2,vs-decade_up-odeTransistorNmos1-0032 --workers 4 --grade-workers 4 --experiment-config ~/trial2-pins.json --live-root /var/tmp/trial2-p3-lb_opamp_8_7-live --run-root /var/tmp/trial2-p3-lb_opamp_8_7-runs --out trial2-p3-lb_opamp_8_7.json
```

```bash
cd dataset-build/stage5-eval && python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit fan_smc --instances fz1-structural --workers 4 --grade-workers 4 --experiment-config ~/trial2-pins.json --live-root /var/tmp/trial2-p3-fan_smc-live --run-root /var/tmp/trial2-p3-fan_smc-runs --out trial2-p3-fan_smc.json
```


## What every flag is doing, in plain words

- `--agents claude` — run the real agent. The other agent names in the code
  (`oracle`, `noop`, `masking`) are stubs used to test the harness; they never
  produce experimental results.
- `--conditions A,B,C` — all three feedback conditions on the same task, which is
  what makes the comparison paired.
- `--split all` — the dataset used to be divided into a development half and a
  held-out half. That split is gone; it is one dataset now. Without this flag the
  runner silently uses only the old development half and you will miss tasks.
- `--faults all` — read all six task files per circuit, not just the original one.
  The default is `blatant`, which is only the 84 tasks trial 1 used.
- `--workers 4` — four agents at once. An agent spends nearly all of its time waiting
  on the network rather than on your processor, so this costs far less than it looks;
  on a 24-core machine 10 is comfortable. It does not affect any result.
- `--grade-workers 4` — how many results may re-simulate at once. Grading is the
  slow part: the simulator runs on one core, and one full grading of the `fan_smc`
  circuit is about 46 minutes of processor time.
- `--point-workers` — how many of a grading's nine operating points run at once. The
  nine are independent, so this changes speed only. Left alone, the runner picks a
  number that keeps `grade-workers x point-workers` inside your core count and prints
  it before starting. Oversubscribing pushes slow points into the evaluator's own
  600-second limit, which the runner then records as a grader timeout — an
  infrastructure failure that never actually happened.
- `--resume` — continue THIS command after it was interrupted: keep the rows already
  finished and run only what is missing. A finished run is never repeated, because
  repeating it would be the same measurement at double the cost. It is not a way to
  add a second circuit to an existing file; the runner compares the job list against
  the manifest it wrote the first time and refuses when they differ.
- `--out trial2-pN-<circuit>.json` — one results file per circuit per person, so
  nothing overwrites anything. Merge them at the end; the `.jsonl` journal beside each
  one holds the individual rows.

## If you hit a usage limit

Stop, wait for the limit to reset, and re-run the exact same command with `--resume`
added. `--resume` means "continue THIS command" and nothing else, so the command must
otherwise be identical, character for character.

What `--resume` will and will not redo, checked against `runner.py:352`:

- A task the limit refused outright - the service said no before the agent did
  anything, so the row has no turns, no tokens and no candidate - **is re-run.** There
  is no measurement to lose, so running it again is the first real attempt.
- A task where the agent worked, used turns or submitted a candidate, and only then
  hit the limit, **is kept as it stands and not re-run.** This is deliberate. An
  account limit can arrive after real work: `agents.py:197` records `partial` for
  exactly that case, and on 2026-12-06 three runs we had written off as empty turned
  out to have spent $4.79 across 18 turns. Re-running one would pay a second time and
  overwrite a real measurement.

So after a limit, expect a few rows to stay marked as infrastructure failures. That is
the guard working, not a bug. Report the count when you send results back; those tasks
are excluded from the rates rather than counted as failed repairs.

## Sending results back

Each run writes two files next to the runner: `trial2-pN.json` (the summary) and
`trial2-pN.json.jsonl` (one line per run — this is the real data). Commit both on
your own branch and push:

```bash
git add dataset-build/stage5-eval/trial2-p*.json* && git commit -m 'trial 2 results' && git push
```

Merging is just concatenating the `.jsonl` files — every row carries its circuit,
instance, condition and trial number, so nothing depends on the order or on who ran it.

## Regenerating the sample

The list is reproducible from the seed, but DO NOT regenerate it. The `fan_smc` circuit
finished building on 2026-12-06 and added 88 tasks, so the dataset is now 780 tasks and
182 of them are hard, up from 168 when the sample was drawn. Re-running the sampler with
seed 7 against the bigger dataset gives a DIFFERENT list. The 76 names in
`trial2-hard-sample.json` are the ones we report, and the audit refuses to package a
dataset that has lost any of them.
