#!/usr/bin/env bash
# No-wall pilot, 9 December 2026.
#
# WHAT THIS MEASURES
#   On lb_opamp_43_9, eight of the 228 recorded runs were killed at the 900 s wall, and all
#   eight landed on the same four subtle tasks. The five blatant tasks on that circuit never
#   timed out and passed in all three conditions. So for those four we cannot tell "the agent
#   could not solve it" apart from "the agent ran out of clock".
#
#   Precisely: of their 12 recorded runs, 8 hit the wall and 3 verified a repair
#   (sb1-subtle-1/C, sb3-subtle-1/B, sb3-subtle-1/C; sb3-subtle-1/B verified WHILE timing
#   out). The other 4 finished under the wall and tell us nothing about it - they are here
#   to keep the design paired, not because they were cut short. This is not
#   "twelve timeouts rescued".
#
#   This runs those four tasks, in all three conditions, with the wall at 2700 s instead of
#   900 s and nothing else changed. 4 tasks x 3 conditions = 12 runs.
#
# WHAT IT IS NOT
#   It is NOT part of the pre-registered 228. The time budget was frozen on 29 November and
#   agents.py says not to retune it after a held-out run; this directory retunes it knowingly,
#   so its rows are a separate experiment and must never be pooled with the recorded ones.
#   stage5-eval is untouched and still carries the 900 s wall.
#
# COST
#   The four runs on this circuit that finished near 900 s cost $1.64 to $2.24 each. Those
#   runs were already at 98k-121k tokens, so at three times the clock autocompaction will
#   fire and each compaction is a full-context billed call. Expect $60-100 for the twelve,
#   with a tail toward $150.
#
#   agents.MAX_BUDGET_USD caps each run at $10 through the CLI's own --max-budget-usd, which
#   ends a run cleanly WITH its result envelope - unlike the wall, which kills the CLI and
#   destroys the accounting. That is the real ceiling; 12 x $10 = $120 worst case.
#
#   $10 and not $6 on purpose: these tasks spent $1.64-$2.24 inside 900 s, so a $6 cap would
#   bind BEFORE the 2700 s wall and quietly turn a time-limited experiment into a
#   cost-limited one. A run that does stop on cost is recorded as agent_budget_exhausted,
#   never as a failed repair - the same treatment a timeout gets.
#
# SAFETY
#   - A fresh --run-root and --live-root: nothing can touch the recorded runs or their
#     model-attempt.started markers.
#   - Refuses to start if either root already exists, so a second invocation cannot silently
#     overwrite a first attempt's evidence.
#   - Requires the literal argument "spend" to run. Without it this prints the plan and exits.
#   - stream_run.run_streaming refuses to launch at all unless NOWALL_ALLOW_PAID=1, which
#     only this script sets, so a test or a stray import cannot spend.
#
# IF THE BATCH DIES PART WAY
#   Do NOT re-run this script with a new stamp: that pays for all twelve again, because
#   model-attempt.started protects within a run-root only. Resume the SAME command by hand:
#   copy the python3 invocation below verbatim and add --resume.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CIRCUIT=lb_opamp_43_9
INSTANCES=sb1-subtle-1,sb11-subtle-2,sb2-subtle-1,sb3-subtle-1
STAMP=2026-12-09
RUN_ROOT=/var/tmp/nowall-pilot-${CIRCUIT}-${STAMP}-runs
LIVE_ROOT=/var/tmp/nowall-pilot-${CIRCUIT}-${STAMP}-live
OUT="$HERE/nowall-pilot-${CIRCUIT}.json"
PINS="$HOME/trial2-pins.json"
WALL=2700

echo "circuit     : $CIRCUIT"
echo "instances   : $INSTANCES"
echo "conditions  : A,B,C   (12 runs)"
echo "wall        : ${WALL}s   (stage5-eval uses 900)"
echo "workers     : 4 agents, 2 gradings x 6 points"
echo "run-root    : $RUN_ROOT"
echo "live-root   : $LIVE_ROOT"
echo "out         : $OUT"
echo

[ -f "$PINS" ] || { echo "FAIL: $PINS is missing - the pinned CLI version, model, effort and thinking live there"; exit 1; }
for d in "$RUN_ROOT" "$LIVE_ROOT"; do
  [ -e "$d" ] && { echo "FAIL: $d already exists. A previous attempt's evidence is there; pick a new stamp."; exit 1; }
done
[ -e "$OUT" ] && { echo "FAIL: $OUT already exists."; exit 1; }

if [ "${1:-}" != "spend" ]; then
  echo "DRY RUN. This spends real money on 12 paid agent runs."
  echo "Re-run as:  bash $(basename "${BASH_SOURCE[0]}") spend"
  exit 0
fi

cd "$HERE"
# The only place this is set. stream_run.run_streaming refuses to launch the paid CLI
# without it, so a test, an import or a stray command cannot spend by accident.
export NOWALL_ALLOW_PAID=1
exec python3 runner.py \
  --agents claude \
  --conditions A,B,C \
  --split all \
  --faults all \
  --circuit "$CIRCUIT" \
  --instances "$INSTANCES" \
  --workers 4 \
  --grade-workers 2 \
  --point-workers 6 \
  --time-budget "$WALL" \
  --experiment-config "$PINS" \
  --live-root "$LIVE_ROOT" \
  --run-root "$RUN_ROOT" \
  --out "$OUT"
