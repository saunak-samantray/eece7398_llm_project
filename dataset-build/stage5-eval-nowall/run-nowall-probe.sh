#!/usr/bin/env bash
# No-wall PROBE, 9 December 2026. One task, three conditions, three paid runs.
#
# WHY A PROBE AND NOT THE PILOT
#   The twelve-run pilot needs roughly 4-5 million tokens; the 5-hour usage window is 46 %
#   spent and resets in about three hours. Three runs fit; twelve do not, and a batch cut by
#   a usage limit costs the money already spent and leaves two attempts at one task to
#   adjudicate.
#
# WHAT IT MEASURES
#   sb2-subtle-1 on lb_opamp_43_9 failed in A, B and C, and timed out at the 900 s wall in A
#   and C. It is the cleanest single test of whether the wall caused the failure, and the
#   least informative task to lose if something goes wrong.
#
#   Two numbers come out of this that the pilot currently only estimates:
#     - what a run actually costs with the wall at 2700 s instead of 900 s,
#     - whether lifting the wall changes the verdict at all.
#
# NOT the pre-registered experiment. See run-nowall-pilot.sh for why these rows stand apart.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CIRCUIT=lb_opamp_43_9
INSTANCES=sb2-subtle-1
STAMP=2026-12-09-probe
RUN_ROOT=/var/tmp/nowall-${CIRCUIT}-${STAMP}-runs
LIVE_ROOT=/var/tmp/nowall-${CIRCUIT}-${STAMP}-live
OUT="$HERE/nowall-probe-${CIRCUIT}.json"
PINS="$HOME/trial2-pins.json"
WALL=2700

echo "circuit     : $CIRCUIT"
echo "instance    : $INSTANCES   (recorded: A fail+timeout, B fail, C fail+timeout)"
echo "conditions  : A,B,C   (3 runs)"
echo "wall        : ${WALL}s   (stage5-eval uses 900)"
echo "cost ceiling: \$10 per run via --max-budget-usd"
echo "workers     : 3 agents, 2 gradings x 6 points"
echo "run-root    : $RUN_ROOT"
echo "out         : $OUT"
echo

[ -f "$PINS" ] || { echo "FAIL: $PINS is missing"; exit 1; }
for d in "$RUN_ROOT" "$LIVE_ROOT"; do
  [ -e "$d" ] && { echo "FAIL: $d already exists; pick a new stamp."; exit 1; }
done
[ -e "$OUT" ] && { echo "FAIL: $OUT already exists."; exit 1; }

if [ "${1:-}" != "spend" ]; then
  echo "DRY RUN. This spends real money on 3 paid agent runs."
  echo "Re-run as:  bash $(basename "${BASH_SOURCE[0]}") spend"
  exit 0
fi

cd "$HERE"
export NOWALL_ALLOW_PAID=1
exec python3 runner.py \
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
