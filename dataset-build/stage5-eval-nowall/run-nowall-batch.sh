#!/usr/bin/env bash
# No-wall pilot, run in two batches so neither can exhaust the account's 5-hour window.
# Written 9 December 2026, to be fired unattended by two systemd timers.
#
# WHY TWO BATCHES AND NOT ONE
#   The 9 December probe spent 28 percentage points of a 5-hour window on three paid runs,
#   which is about 9 points per run. Twelve runs in one sitting is roughly 110 points: more
#   than a whole window. The pilot therefore runs as two batches, each after its own window
#   reset, with six runs in the first and three in the second.
#
# WHY NINE RUNS AND NOT TWELVE
#   sb2-subtle-1 was already measured by the probe, in all three conditions, under exactly
#   this code with exactly this wall, these pins and this cost ceiling. Its three rows live
#   in nowall-probe-lb_opamp_43_9.json and are poolable with these. Re-running it would pay
#   twice for a measurement already in hand. So:
#
#     batch 1   sb1-subtle-1, sb11-subtle-2     6 runs
#     batch 2   sb3-subtle-1                    3 runs
#     probe     sb2-subtle-1                    3 runs   (already done)
#                                              ----
#                                              12 runs over the four subtle tasks
#
# WHAT IT COSTS
#   The probe's three runs cost $2.381021, $3.363242 and $3.674331 - a mean of $3.14, so
#   about $28 for these nine. agents.MAX_BUDGET_USD caps each run at $10 through the CLI's
#   own --max-budget-usd, so the worst case is $90. The $60-150 estimate in
#   run-nowall-pilot.sh predates the probe and assumed autocompaction would fire at three
#   times the clock. It did not: all three probe runs stopped voluntarily between 874 and
#   1340 seconds, well short of the 2700 s wall.
#
# WHAT IT IS NOT
#   NOT part of the pre-registered 228. The time budget was frozen on 29 November; this
#   directory retunes it knowingly, so these rows are a separate experiment and must never
#   be pooled with the recorded ones. stage5-eval is untouched and still carries 900 s.
#
# IF A BATCH IS REFUSED BECAUSE THE WINDOW HAD NOT RESET
#   A refusal IS SOMETIMES BILLED. agents.py:248 sets partial=bool(usage.get('tokens_total'))
#   precisely because the account limit can arrive AFTER the agent has worked and spent. An
#   earlier draft of this header claimed refusals are free; that claim was wrong, and it is
#   the same mistake CLAUDE.md records from 6 December, when three runs written off as empty
#   had in fact spent $4.79.
#
#   The runner writes each task's model-attempt.started marker before the agent is launched
#   and never removes one, but the marker is keyed by run-root, so a new NOWALL_STAMP would
#   silently bypass it. The cross-stamp guard below closes that hole: it refuses any task
#   that has ever been attempted under ANY stamp, this circuit, in /var/tmp.
#
#   So recovery is deliberately two steps, not one. First read the rows and prove no money
#   was spent - every failed row's agent_meta must show no tokens_total, no cost_usd, no
#   candidate_id. Only then:
#
#     NOWALL_STAMP=2026-12-10b NOWALL_IGNORE_MARKERS=1 bash run-nowall-batch.sh 1 spend
#
#   If any row did spend, that task holds a real partial measurement. Adjudicate it offline.
#   Do not repeat it.
set -euo pipefail

# A systemd --user unit starts with a minimal environment, so nothing here may be assumed.
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
# The arm script copies this file to a read-only path and arms the copy, so that editing the
# working tree between arming and firing cannot change what runs - and so that editing it
# while batch 1 executes cannot corrupt batch 2 through the byte-offset trap in CLAUDE.md.
# NOWALL_HOME therefore carries the real project directory; BASH_SOURCE would point at the
# copy.
HERE="${NOWALL_HOME:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"

BATCH="${1:-}"
case "$BATCH" in
  1) INSTANCES=sb1-subtle-1,sb11-subtle-2 ; NRUNS=6 ;;
  2) INSTANCES=sb3-subtle-1               ; NRUNS=3 ;;
  *) echo "usage: $(basename "${BASH_SOURCE[0]}") <1|2> [spend]" >&2 ; exit 2 ;;
esac

CIRCUIT=lb_opamp_43_9
STAMP="${NOWALL_STAMP:-2026-12-10}"
TAG="${CIRCUIT}-${STAMP}-b${BATCH}"
RUN_ROOT=/var/tmp/nowall-${TAG}-runs
LIVE_ROOT=/var/tmp/nowall-${TAG}-live
# Both of these carry the stamp. Without it, the recovery command above gets a fresh
# run-root but collides on the result file and dies before it starts.
OUT="$HERE/nowall-batch${BATCH}-${CIRCUIT}-${STAMP}.json"
LOG="$HERE/nowall-batch${BATCH}-${STAMP}.log"
PINS="$HOME/trial2-pins.json"
CLAUDE_BIN="$HOME/.local/bin/claude"     # agents.py:95 launches exactly this path
WALL=2700
LATE_LIMIT_S=5400                        # 90 minutes; see the lateness guard below

# Create the log immediately, so that "tail -f" on it works even if a guard below aborts.
: >> "$LOG"
exec > >(tee -a "$LOG") 2>&1

echo "batch       : $BATCH of 2"
echo "circuit     : $CIRCUIT"
echo "instances   : $INSTANCES"
echo "conditions  : A,B,C   ($NRUNS runs)"
echo "wall        : ${WALL}s   (stage5-eval uses 900)"
echo "cost ceiling: \$10 per run via --max-budget-usd"
echo "workers     : 3 agents, 2 gradings x 6 points"
echo "stamp       : $STAMP"
echo "run-root    : $RUN_ROOT"
echo "live-root   : $LIVE_ROOT"
echo "out         : $OUT"
echo "log         : $LOG"
echo

[ -x "$CLAUDE_BIN" ] || { echo "FAIL: $CLAUDE_BIN is missing or not executable"; exit 1; }
[ -f "$PINS" ] || { echo "FAIL: $PINS is missing - the pinned CLI version, model, effort and thinking live there"; exit 1; }
[ -f "$HOME/.claude/.credentials.json" ] || { echo "FAIL: no credentials file; a timer-fired run cannot sign in"; exit 1; }
for d in "$RUN_ROOT" "$LIVE_ROOT"; do
  if [ -e "$d" ]; then echo "FAIL: $d already exists. A previous attempt's evidence is there; set NOWALL_STAMP to a new value."; exit 1; fi
done
if [ -e "$OUT" ]; then echo "FAIL: $OUT already exists."; exit 1; fi

# Cross-stamp attempt guard. model-attempt.started protects within one run-root only, so a
# new NOWALL_STAMP would hand a already-attempted task a clean slate and pay for it twice.
# This looks in every nowall run-root on the machine, including the probe's.
if [ "${NOWALL_IGNORE_MARKERS:-}" != "1" ]; then
  for inst in ${INSTANCES//,/ }; do
    hits=$(ls -d /var/tmp/nowall-*-runs/"${CIRCUIT}__${inst}__"*__claude/model-attempt.started 2>/dev/null || true)
    if [ -n "$hits" ]; then
      echo "FAIL: $inst has already been attempted. Paying again would overwrite a measurement."
      echo "$hits" | sed 's/^/        /'
      echo "      If every one of those rows provably spent nothing, re-run with"
      echo "      NOWALL_IGNORE_MARKERS=1 and a fresh NOWALL_STAMP."
      exit 1
    fi
  done
fi

# Lateness guard. The two timers are independent: nothing couples them. If the machine
# sleeps through 05:45 UTC and wakes after 10:55 UTC, systemd fires both elapsed timers at
# once - nine paid runs in one window, two runner processes each sizing its simulator pool
# against the full core count. NOWALL_SCHED is the epoch second this batch was meant to
# start; more than LATE_LIMIT_S past it, refuse rather than pile up.
if [ -n "${NOWALL_SCHED:-}" ]; then
  late=$(( $(date +%s) - NOWALL_SCHED ))
  if [ "$late" -gt "$LATE_LIMIT_S" ]; then
    echo "FAIL: fired $((late/60)) minutes late (limit $((LATE_LIMIT_S/60)))."
    echo "      The machine was probably asleep. Re-arm by hand rather than running both batches at once."
    exit 1
  fi
  echo "fired $((late/60)) min after its scheduled time (limit $((LATE_LIMIT_S/60)) min)"
fi

# Mutual exclusion. Belt-and-braces against the same wake-up-late case, and against a human
# starting one batch while the other runs.
exec 9>/var/tmp/nowall-batch.lock
if ! flock -n 9; then
  echo "FAIL: another nowall batch holds /var/tmp/nowall-batch.lock. Not starting a second."
  exit 1
fi

# Cumulative spend brake. Batch 2 refuses if batch 1 already cost more than expected -
# nothing else couples the two, so without this a pathological batch 1 is followed by
# batch 2 regardless.
if [ "$BATCH" = "2" ]; then
  B1="$HERE/nowall-batch1-${CIRCUIT}-${STAMP}.json"
  if [ -f "$B1" ]; then
    spent=$(python3 -I -c "
import json,sys
d=json.load(open(sys.argv[1]))
print('%.2f'%sum((r.get('agent_meta') or {}).get('cost_usd') or 0 for r in d.get('rows',[])))
" "$B1")
    echo "batch 1 spent \$$spent"
    if [ "$(python3 -I -c "print(1 if float('$spent')>40 else 0)")" = "1" ]; then
      echo "FAIL: batch 1 spent \$$spent, over the \$40 brake. Not starting batch 2."
      exit 1
    fi
  else
    echo "note: $B1 is absent - batch 1 did not finish. Running batch 2 on its own."
  fi
fi

if [ "${2:-}" != "spend" ]; then
  echo "DRY RUN. This spends real money on $NRUNS paid agent runs."
  echo "Re-run as:  bash $(basename "${BASH_SOURCE[0]}") $BATCH spend"
  exit 0
fi

cd "$HERE"
echo "================================================================"
echo "batch $BATCH starting $(date -u '+%Y-%m-%dT%H:%M:%SZ')  ($(date '+%Z %H:%M'))"
echo "instances $INSTANCES   run-root $RUN_ROOT"
echo "================================================================"

# The only place this is set. stream_run.run_streaming refuses to launch the paid CLI
# without it, so a test, an import or a stray command cannot spend by accident.
export NOWALL_ALLOW_PAID=1
set +e
python3 runner.py \
  --agents claude \
  --conditions A,B,C \
  --split all \
  --faults all \
  --circuit "$CIRCUIT" \
  --instances "$INSTANCES" \
  --workers 3 \
  --grade-workers 2 \
  --point-workers 6 \
  --time-budget "$WALL" \
  --experiment-config "$PINS" \
  --live-root "$LIVE_ROOT" \
  --run-root "$RUN_ROOT" \
  --out "$OUT"
rc=$?
set -e
echo "----------------------------------------------------------------"
echo "batch $BATCH finished $(date -u '+%Y-%m-%dT%H:%M:%SZ') with exit status $rc"
exit $rc
