#!/bin/bash
# Supervise trial 2 to completion across usage-limit pauses.
#
# Each pass: probe the CLI, adjudicate any ZERO-SPEND markers left by a mid-flight kill,
# refuse to start if a PAID marker blocks a dispatched cell, then run the canonical
# run-rep-t2.sh (which appends --resume and skips COMPLETE circuits itself).
#
# Never clears a marker in bulk: adjudicate_markers.py renames only cells whose own
# agent.json shows a 429 with zero input, output AND cache-read tokens, zero cost,
# a sub-2 s duration, and a grade of candidate 0.
set -u
cd /home/saunak/Coursework/EECE7398/circuit-debugging-project/dataset-build/stage5-eval || exit 9
LOG="$PWD/supervise-t2.log"
stamp(){ date -u +%FT%TZ; }
say(){ echo "[$(stamp)] $*" >> "$LOG"; }

DEADLINE=$(( $(date +%s) + 72000 ))   # 20 hours
CIRCUITS="bias_B1_beta_multiplier lb_opamp_43_9 ref_R1_bandgap filter_F1_sallen_key_lp4 lb_opamp_1_1 lb_opamp_33_7 lb_opamp_47_9 lb_opamp_8_7 filter_F2_tow_thomas fan_smc"

all_complete(){
  local c st
  for c in $CIRCUITS; do
    st=$(python3 batch_state.py "trial2-rep-$c.json" 2>/dev/null) || st=ERROR
    [ "$st" = COMPLETE ] || return 1      # exact match: INCOMPLETE contains COMPLETE
  done
  return 0
}

say "supervisor starting, pid $$"
pass=0
while :; do
  if [ "$(date +%s)" -ge "$DEADLINE" ]; then say "DEADLINE reached, standing down"; exit 5; fi
  if all_complete; then say "ALL TEN CIRCUITS COMPLETE"; exit 0; fi
  pass=$((pass+1))
  say "pass $pass: probing CLI"
  if ! python3 cli_probe.py >> "$LOG" 2>&1; then
    say "pass $pass: CLI refusing (usage cap or outage); sleeping 900 s"
    sleep 900; continue
  fi
  say "pass $pass: adjudicating any zero-spend markers"
  python3 adjudicate_markers.py --apply >> "$LOG" 2>&1
  if ! python3 check_blocking.py >> "$LOG" 2>&1; then
    say "pass $pass: ABORT -- a PAID marker blocks a dispatched cell; adjudicate by hand"
    exit 4
  fi
  say "pass $pass: launching run-rep-t2.sh"
  ./run-rep-t2.sh >> "$LOG" 2>&1
  say "pass $pass: run-rep-t2.sh exit $?"
  sleep 60
done
