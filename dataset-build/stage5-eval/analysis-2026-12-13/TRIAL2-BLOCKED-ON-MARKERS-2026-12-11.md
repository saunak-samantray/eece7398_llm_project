# Trial 2 is blocked on the attempt-marker guard, not on a rate limit (2026-12-11)

## What stopped it

At ~03:46-03:53 UTC on 2026-12-11 the account hit its 5-hour limit mid-run. Captured
verbatim in the journal (`trial2-rep-ref_R1_bandgap.json.jsonl`, agent_meta.result):

    "You've hit your 5-hour limit · resets 11:30pm (America/New_York)"   api_error_status 429

The driver reached 99 journal rows and exited. Circuits 1-2 finished; circuits 3-4 were
cut mid-batch; circuits 5-10 never started.

## The real blocker

The limit has since cleared. `experiment.preflight` passes, and the pinned CLI answers a
trivial prompt with `--model claude-opus-5 --effort high --settings
{"alwaysThinkingEnabled":true}` (exit 0, subtype success). The experiment still refuses to
run. The actual error, from the row the runner writes on abort:

    infra_error: "FatalRunError: incomplete model attempt already recorded;
                  preserve and adjudicate offline"

Thirteen cells carry a `model-attempt.started` marker from the limit event:

  ref_R1_bandgap        fl-xmp3-1v8/A, fz2-structural/A, np-xmp1/A, np-xmp2/A, np-xmp4/A
  filter_F1_sallen_key  mr-diode-XNormalTransistorPmos8/A, rb5-param-passive-cap/A+B,
                        rb6-param-passive-res/A+B, sb1-subtle-1/A, sb2-subtle-1/A,
                        sb3-subtle-1/A

Every one of them has, in its run directory: `agent.json` tokens_total=0, cost_usd=0,
no candidate_id; `candidate-history.json` holding only the initial candidate id 0 (the
untouched starting file), `calls: []`, `events: []`. Total spend across all thirteen:
$0.0000. These are the "refused before the agent ran" case that `runner._compromised()`
(runner.py:357-385) explicitly describes as "the FIRST attempt at the task, not a second
one".

## The defect: two guards disagree

`batch_state.py` asks `runner._compromised()`, which calls these rows retryable, so
`run-rep-t2.sh` says INCOMPLETE and resumes. The runner then schedules the first such cell,
the marker guard (runner.py:141) fires, and the whole batch aborts. So the completion gate
greenlights a resume that the runner always refuses.

Worse, the abort row is written as `status=infrastructure_failure`, `agent='claude'`,
`agent_status='not_completed'`, no agent_meta, wall=None. `_compromised()` reaches its
real-agent guard (`r.get('agent') in agents.REAL_AGENTS -> return False`) and calls that row
NOT retryable. So each launch permanently locks one more cell per attempted circuit.

## Damage, stated plainly

I relaunched `run-rep-t2.sh` three times (04:33, 04:35, 04:39 UTC) before reading
`infra_error`, having wrongly inferred a lingering rate limit from older rows. Each launch
burned one cell per circuit:

  ref_R1_bandgap       27/27 -> 24/27 retryable   (np-xmp1/A, fz2-structural/A, np-xmp2/A)
  filter_F1_sallen_key 18/18 -> 15/18 retryable

No money was spent on any of them ($0.00, no markers added: still 67 markers / 67 graded
dirs throughout). The cells were already blocked by the marker guard, so the block is not
my doing - but those six rows now need repair in the journal as well as marker
adjudication, which is extra work I created.

One cell is a genuine, correctly-recorded loss from the original limit event:
`lb_opamp_43_9 / wr-rail-bulk-XNormalTransistorNmos12-sourcePmos / C` - wall 162.7 s,
sim_calls 1, candidate_id 1, usage_limited. That one really worked before being cut off and
must NOT be silently re-attempted.

## State on disk

  bias_B1_beta_multiplier    COMPLETE  27/27, all verified
  lb_opamp_43_9              COMPLETE  27 rows, 1 not gradable and NOT retryable
  ref_R1_bandgap             INCOMPLETE 24/27 retryable, blocked by 5 markers
  filter_F1_sallen_key_lp4   INCOMPLETE 15/18 retryable, blocked by 8 markers
  lb_opamp_1_1, lb_opamp_47_9, filter_F2_tow_thomas, lb_opamp_33_7, lb_opamp_8_7, fan_smc
                             ABSENT - never started, no markers, nothing blocking them

Real measurements so far: 53 (27 + 26). Remaining: 129 runs in the six untouched circuits,
plus 45 in the two blocked ones, plus the one genuine loss.

## Markers are preserved

Nothing was cleared, moved or edited. All 67 markers and 67 graded directories are intact.
Adjudicating the thirteen changes a result, so per CLAUDE.md it needs an adversarial review
that reads runner.py:141 and runner.py:357-385 rather than these notes.
