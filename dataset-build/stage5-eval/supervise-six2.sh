#!/bin/bash
# Keep the six-circuit trial-2 run going across usage-limit resets, unattended.
#
# What this CAN do reliably: notice the CLI is refusing, learn the reset time from the
# refusal itself, wait it out, and resume. run-rep-t2-six.sh skips circuits batch_state
# calls COMPLETE, so resuming is just re-running it.
#
# What this CANNOT do: predict how much window is left before a cap. The CLI exposes no
# usage command; headroom is only knowable once a 429 has already happened. KNOWN_RESET
# below is seeded from the desktop app's usage card and is a hint, not a guarantee.
#
# It never kills a running batch: a cap that lands mid-circuit still loses those in-flight
# runs. Preventing that needs a change in runner.py, not here.
set -u
cd /home/saunak/Coursework/EECE7398/circuit-debugging-project/dataset-build/stage5-eval || exit 9
LOG=supervise.log
CIRCUITS="lb_opamp_1_1 lb_opamp_47_9 filter_F2_tow_thomas lb_opamp_33_7 lb_opamp_8_7 fan_smc"
DEADLINE=$(( $(date -u +%s) + 22*3600 ))
say(){ echo "[$(date -u +%FT%TZ)] $*" >> $LOG; }

# Do not start a second copy while the current driver lives.
if [ "${1:-}" != "" ] && [ -d /proc/${1} ]; then
  say "waiting for running driver pid $1 to exit"
  while [ -d /proc/${1} ]; do sleep 60; done
  say "driver pid $1 exited"
fi

all_complete(){
  for c in $CIRCUITS; do
    [ -f "trial2-rep-$c.json" ] || return 1
    [ "$(python3 batch_state.py "trial2-rep-$c.json" 2>/dev/null)" = COMPLETE ] || return 1
  done
  return 0
}

while :; do
  if all_complete; then say "ALL SIX COMPLETE"; echo "ALL_SIX_COMPLETE"; exit 0; fi
  SIX_JOURNALS=""; for c in $CIRCUITS; do [ -f "trial2-rep-$c.json.jsonl" ] && SIX_JOURNALS="$SIX_JOURNALS trial2-rep-$c.json.jsonl"; done
  if [ -n "$SIX_JOURNALS" ] && grep -q "incomplete model attempt already recorded" $SIX_JOURNALS 2>/dev/null; then
    say "marker guard fired - stopping, preserve markers and adjudicate offline"
    echo "MARKER_GUARD"; exit 4
  fi
  if [ "$(date -u +%s)" -ge "$DEADLINE" ]; then say "22h deadline reached"; echo "DEADLINE"; exit 5; fi

  if python3 cli_probe.py > cli-gate.txt 2>&1; then
    say "probe PASS - launching run-rep-t2-six.sh"
    ./run-rep-t2-six.sh >> six-driver.log 2>&1
    say "run-rep-t2-six.sh exited $?"
  else
    reset=$(sed -n 's/.*resets \([0-9:apm ]*\)(\([^)]*\)).*/\1|\2/p' cli-gate.txt | head -1)
    if [ -n "$reset" ]; then
      when=${reset%|*}; tz=${reset#*|}
      target=$(TZ="$tz" date -d "$when" +%s 2>/dev/null)
      now=$(date -u +%s)
      if [ -n "$target" ]; then
        # A 5-hour window never resets more than ~5h out. `date` resolves a bare clock
        # time against today, which can land a day away; pull it back until it is both
        # in the future and inside one window, else fall through to a plain backoff.
        wait=$(( target - now + 120 ))
        while [ "$wait" -gt 18900 ]; do wait=$(( wait - 86400 )); done
        if [ "$wait" -ge 60 ]; then
          say "probe FAIL - limit resets $when $tz; sleeping ${wait}s"
          sleep "$wait"; continue
        fi
        say "probe FAIL - reset time '$when $tz' did not resolve to a sane wait (${wait}s)"
      fi
    fi
    say "probe FAIL - no parseable reset time; backing off 900s. $(head -1 cli-gate.txt)"
    sleep 900
  fi
done
