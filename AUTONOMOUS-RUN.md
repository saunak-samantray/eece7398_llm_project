# Overnight run — what was authorised

Agreed with the user 30 November 2026, ~21:40, immediately before they logged off.
They cannot be reached during this run. Anything not on this page does not happen.

## Authorised

1. **Trial 1** — held-out, 52 instances x 3 conditions, 156 runs, ~$140. Already running.
2. **Trials 2 and 3** — 312 further runs, ~$280, ~5 h at 16 workers. Run them regardless
   of what trial 1 shows. The user's reasoning was accepted as mine: repeats matter *most*
   when conditions tie, so making them conditional on a separation would spend money only
   where it is least needed.
3. **Analysis** — automatic diagnosis scoring, aggregate tables by condition, difficulty
   tier, family, category and method.
4. **Report** — fill the results sections from what the runs actually show. Write the
   fuzzer-drift and fault-spread notes.

## Explicitly declined

- **No GitHub push.** The repository stays local. Not public, not private, not at all.

## Locked — not to be changed whatever the results show

The task set, the development/held-out split, the budgets (900 s / 120,000 tokens, 5
candidate edits), and every hidden-check limit. These were all frozen before the first
held-out run. Changing any of them now, having seen results, would make the numbers
worthless. If a hidden limit turns out to be too strict, that is a finding to report, not
a dial to turn.

Also not to be touched: the `fan_smc` temperature sweep. Coarsening it would lower the
50-minute floor on the slowest circuit, but it would invalidate the `vout_tempdrift_V`
limit calibrated earlier today. Not worth doing unattended.

## Failures

The proposal is explicit: missing, malformed, timed-out and failing submissions stay in
the denominator.

- An agent failure — a timeout, a bad repair, a refusal — **is a result**. Never retried.
- An infrastructure failure — a CLI crash, a disk error, a bug in the harness itself — is
  not a result. Retried, and **named in the report** with the reason.

The distinction is the whole point. Silently re-rolling a bad outcome until it looks
better is the failure mode this project exists to catch elsewhere.

## If the conditions do not separate

Report it as a null, plainly: no measured difference at this difficulty, broken out by
tier rather than pooled. Compare cost separately — in the pilot condition C reached the
same outcomes in about two-thirds the tokens and wall time, and that is a real result even
when success rates tie.

The analysis was fixed in advance, before any held-out data existed, and is already
written into `report/main.tex`. That is what makes a null a finding rather than an excuse.
