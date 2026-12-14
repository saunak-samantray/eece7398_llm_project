#!/bin/bash
# Trial 2, the six circuits that carry NO attempt markers and are not blocked.
#
# ref_R1_bandgap and filter_F1_sallen_key_lp4 are deliberately excluded: 13 cells there
# carry a model-attempt.started marker, runner.py:141 aborts the batch on each, and every
# attempt permanently locks one more row. They wait for offline adjudication.
#
# Every runner.py command below is extracted VERBATIM from run-rep-t2.sh at run time, so
# no flag can drift: same pins, same 900 s wall, --workers 4 --grade-workers 4.
set -u
cd /home/saunak/Coursework/EECE7398/circuit-debugging-project/dataset-build/stage5-eval || exit 9
SRC=run-rep-t2.sh
CIRCUITS="lb_opamp_1_1 lb_opamp_47_9 filter_F2_tow_thomas lb_opamp_33_7 lb_opamp_8_7 fan_smc"
stamp(){ date -u +%FT%TZ; }

# Gate: do not start if the CLI is refusing. An aborted batch costs cells.
python3 cli_probe.py > cli-gate.txt 2>&1
if ! grep -q "^PROBE PASS" cli-gate.txt; then
  echo "[$(stamp)] GATE FAIL: CLI not answering, nothing started"; exit 1
fi
echo "[$(stamp)] GATE PASS"

n=0
for circ in $CIRCUITS; do
  n=$((n+1))
  out="trial2-rep-$circ.json"
  if [ -f "$out" ]; then
    why=$(python3 batch_state.py "$out" 2>&1 >/dev/null) || true
    st=$(python3 batch_state.py "$out" 2>/dev/null) || st=ERROR
    case "$st" in
      COMPLETE) echo "[$(stamp)] step $n/6 $circ COMPLETE, skipping -- $why"; continue;;
      INCOMPLETE) echo "[$(stamp)] step $n/6 $circ resuming -- $why";;
      *) echo "[$(stamp)] step $n/6 $circ ABORT: batch_state said '$st' -- $why"; exit 6;;
    esac
  else
    echo "[$(stamp)] step $n/6 $circ starting fresh"
  fi
  cmd=$(grep -- "--circuit $circ " "$SRC" | sed 's/^ *//')
  if [ "$(printf '%s\n' "$cmd" | wc -l)" -ne 1 ]; then
    echo "[$(stamp)] ABORT: could not extract exactly one command for $circ"; exit 3
  fi
  echo "[$(stamp)] CMD: $cmd"
  eval "$cmd"
  rc=$?
  echo "[$(stamp)] step $n/6 $circ exit $rc"
  # Stop at once on the marker guard: continuing would lock a cell in every later circuit.
  if grep -q "incomplete model attempt already recorded" "$out.jsonl" 2>/dev/null; then
    echo "[$(stamp)] ABORT: marker guard fired in $circ -- preserve markers, adjudicate offline"; exit 4
  fi
done
echo "[$(stamp)] six-circuit run finished"
