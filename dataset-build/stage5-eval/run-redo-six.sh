#!/bin/bash
# Re-run the 6 zero-spend abort-locked cells (all condition A) in FRESH run roots.
#
# Excluded deliberately: filter_F2_tow_thomas/sb8-subtle-3/A and
# lb_opamp_33_7/mr-diode-XNormalTransistorNmos12/C. Both carry partial=True
# (agents.py:197 sets partial=bool(usage.get('tokens_total'))), i.e. the agent ran and
# spent before the limit cut it off. Re-running those is a SECOND PAID ATTEMPT on a cell
# that already holds a first -- what model-attempt.started exists to prevent. They need an
# explicit human decision, not a fresh --run-root.
#
# --circuit is REQUIRED on both commands. Without it, --split all selects all ten circuits
# and --instances filters by NAME ACROSS ALL OF THEM (runner.py:495-498): fz2-structural
# exists in 8 circuits and sb3-subtle-1 in 5, so this would dispatch ~19 paid runs instead
# of 6. This is the trap named in CLAUDE.md.
#
# --trial-start 2 --trials 2 gives range(2,3) = trial 2 only (runner.py:528). Dropping
# --trial-start would run trials 1 AND 2.
set -u
cd /home/saunak/Coursework/EECE7398/circuit-debugging-project/dataset-build/stage5-eval || exit 9
LOG="$PWD/redo-six.log"
stamp(){ date -u +%FT%TZ; }
echo "[$(stamp)] redo starting, pid $$" >> "$LOG"

python3 cli_probe.py >> "$LOG" 2>&1 || { echo "[$(stamp)] GATE FAIL: CLI refusing, nothing started" >> "$LOG"; exit 1; }
echo "[$(stamp)] GATE PASS" >> "$LOG"

python3 runner.py --agents claude --conditions A --split all --faults all \
  --circuit filter_F1_sallen_key_lp4 \
  --instances rb5-param-passive-cap,rb6-param-passive-res,sb3-subtle-1 \
  --workers 4 --grade-workers 4 --trial-start 2 --trials 2 \
  --experiment-config "$HOME/trial2-pins.json" \
  --live-root /var/tmp/trial2-redo-filter_F1_sallen_key_lp4-live \
  --run-root  /var/tmp/trial2-redo-filter_F1_sallen_key_lp4-runs \
  --out trial2-redo-filter_F1_sallen_key_lp4.json >> "$LOG" 2>&1
echo "[$(stamp)] filter_F1 exit $?" >> "$LOG"

python3 runner.py --agents claude --conditions A --split all --faults all \
  --circuit ref_R1_bandgap \
  --instances fz2-structural,np-xmp1,np-xmp2 \
  --workers 4 --grade-workers 4 --trial-start 2 --trials 2 \
  --experiment-config "$HOME/trial2-pins.json" \
  --live-root /var/tmp/trial2-redo-ref_R1_bandgap-live \
  --run-root  /var/tmp/trial2-redo-ref_R1_bandgap-runs \
  --out trial2-redo-ref_R1_bandgap.json >> "$LOG" 2>&1
echo "[$(stamp)] ref_R1 exit $?" >> "$LOG"

echo "[$(stamp)] redo finished" >> "$LOG"
