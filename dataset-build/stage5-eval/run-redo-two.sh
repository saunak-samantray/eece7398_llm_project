#!/bin/bash
# SECOND PAID ATTEMPT on two cells that already hold a first.
#
# AUTHORISATION: the user decided this explicitly on 2026-12-13 ("Yes, pay twice"), after
# being told both cells carry partial=True (agents.py:197 sets
# partial=bool(usage.get('tokens_total'))), i.e. an agent ran and spent on each before the
# account limit cut it off. runner._compromised (runner.py:378-382) and
# adjudicate_markers.py:135 both refuse these cells by design; a fresh --run-root is how
# that refusal is bypassed, and it is bypassed deliberately, not silently.
#
#   filter_F2_tow_thomas / sb8-subtle-3                     / A   first attempt ~$1.69, 3 turns
#   lb_opamp_33_7        / mr-diode-XNormalTransistorNmos12 / C   first attempt ~$0.18, 3 turns
#
# The first attempts' evidence stays in /var/tmp/trial2-rep-t2-*-runs with its
# model-attempt.started marker intact. Nothing about them is deleted or rewritten.
# NOTE: supersede.py:70-73 does not carry cost_usd/tokens_total into the supersedes stanza,
# so the ~$1.87 those first attempts cost drops out of any row-level cost sum. Count it
# separately when reporting spend.
#
# --circuit is REQUIRED: sb8-subtle-3 exists in 3 circuits and
# mr-diode-XNormalTransistorNmos12 in 2, so --instances alone filters by name across all
# ten (runner.py:495-498). --trial-start 2 --trials 2 gives trial 2 only (runner.py:528).
set -u
cd /home/saunak/Coursework/EECE7398/circuit-debugging-project/dataset-build/stage5-eval || exit 9
LOG="$PWD/redo-two.log"
stamp(){ date -u +%FT%TZ; }
echo "[$(stamp)] second-attempt redo starting, pid $$" >> "$LOG"

python3 cli_probe.py >> "$LOG" 2>&1 || { echo "[$(stamp)] GATE FAIL: CLI refusing, nothing started" >> "$LOG"; exit 1; }
echo "[$(stamp)] GATE PASS" >> "$LOG"

python3 runner.py --agents claude --conditions A --split all --faults all \
  --circuit filter_F2_tow_thomas \
  --instances sb8-subtle-3 \
  --workers 4 --grade-workers 4 --trial-start 2 --trials 2 \
  --experiment-config "$HOME/trial2-pins.json" \
  --live-root /var/tmp/trial2-redo2-filter_F2_tow_thomas-live \
  --run-root  /var/tmp/trial2-redo2-filter_F2_tow_thomas-runs \
  --out trial2-redo2-filter_F2_tow_thomas.json >> "$LOG" 2>&1
echo "[$(stamp)] filter_F2 exit $?" >> "$LOG"

python3 runner.py --agents claude --conditions C --split all --faults all \
  --circuit lb_opamp_33_7 \
  --instances mr-diode-XNormalTransistorNmos12 \
  --workers 4 --grade-workers 4 --trial-start 2 --trials 2 \
  --experiment-config "$HOME/trial2-pins.json" \
  --live-root /var/tmp/trial2-redo2-lb_opamp_33_7-live \
  --run-root  /var/tmp/trial2-redo2-lb_opamp_33_7-runs \
  --out trial2-redo2-lb_opamp_33_7.json >> "$LOG" 2>&1
echo "[$(stamp)] lb_opamp_33_7 exit $?" >> "$LOG"

echo "[$(stamp)] second-attempt redo finished" >> "$LOG"
