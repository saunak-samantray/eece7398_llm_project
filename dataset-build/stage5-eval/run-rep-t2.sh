#!/usr/bin/env bash
# Trial 2: a full replication of the 76-task hard sample under all three conditions.
# Generated from TRIAL2-HANDOFF.md; instance lists are verbatim from there.
# Identical protocol to trial 1: same pins, same 900 s wall, --workers 4 --grade-workers 4.
# Trial 2 jobs write directories suffixed __t2 (runner.py:131), so no trial-1
# evidence directory and no trial-1 model-attempt.started marker is touched.
set -uo pipefail
cd /home/saunak/Coursework/EECE7398/circuit-debugging-project/dataset-build/stage5-eval || exit 1
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
LOG="$PWD/rep-t2.log"
: >> "$LOG"
exec > >(tee -a "$LOG") 2>&1

exec 9>/var/tmp/trial-replication.lock
flock -n 9 || { echo "FAIL: another replication holds the lock"; exit 1; }

[ -x "$HOME/.local/bin/claude" ] || { echo "FAIL: no claude at ~/.local/bin/claude"; exit 1; }
[ -f "$HOME/trial2-pins.json" ]  || { echo "FAIL: no pins at ~/trial2-pins.json"; exit 1; }
"$HOME/.local/bin/claude" --version | grep -q "$(python3 -c "import json;print(json.load(open('$HOME/trial2-pins.json'))['cli_version'])")" \
  || { echo "FAIL: claude --version does not match the pinned cli_version"; exit 1; }

FAILED=0; CONSEC=0
step() {
  local n="$1" circ="$2"; shift 2
  local out="trial2-rep-$circ.json"
  # NOT `test -e "$out"`. runner.py:613 writes <out> unconditionally and raises SystemExit
  # only afterwards at :650, so <out> exists after a usage-limit abort, a Ctrl-C or a
  # FatalRunError, full of stub rows for jobs that never ran. Gating on the file would mark
  # a half-finished circuit done and abandon up to 27 paid runs while reporting success.
  # batch_state.py asks runner._compromised() whether --resume still has work.
  local st why
  why=$(python3 batch_state.py "$out" 2>&1 >/dev/null) || true
  st=$(python3 batch_state.py "$out" 2>/dev/null) || st=ERROR
  local extra=()
  case "$st" in
    COMPLETE)
      echo "[$(date -u +%FT%TZ)] step $n/10 $circ COMPLETE, skipping -- $why"; return 0 ;;
    ABSENT)
      : ;;
    INCOMPLETE)
      # --resume means "continue THIS command" and runner.py:478-481 skips the fresh-batch
      # check entirely when it is set, so the identical command plus --resume is correct
      # whether or not <out> exists. If a job was killed mid-flight its
      # model-attempt.started marker (runner.py:160) has no journal row, and runner.py:141
      # will abort the resume: that must be adjudicated by hand, never cleared in bulk.
      echo "[$(date -u +%FT%TZ)] step $n/10 $circ INCOMPLETE -- $why; resuming"
      extra=(--resume) ;;
    *)
      echo "[$(date -u +%FT%TZ)] step $n/10 $circ: CANNOT READ STATE ($why); skipping to be safe"
      FAILED=$((FAILED+1)); CONSEC=$((CONSEC+1)); return 0 ;;
  esac
  if [ $CONSEC -ge 2 ]; then
    echo "[$(date -u +%FT%TZ)] step $n/10 $circ SKIPPED: two circuits failed in a row, standing down"
    FAILED=$((FAILED+1)); return 0
  fi
  echo "[$(date -u +%FT%TZ)] step $n/10 $circ starting"
  "$@" "${extra[@]}"
  local rc=$?
  echo "[$(date -u +%FT%TZ)] step $n/10 $circ exit $rc"
  if [ $rc -ne 0 ]; then FAILED=$((FAILED+1)); CONSEC=$((CONSEC+1)); else CONSEC=0; fi
  return 0
}

echo "[$(date -u +%FT%TZ)] trial 2 replication starting: 10 circuits, 76 tasks, 228 runs"

step 1 bias_B1_beta_multiplier \
  python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit bias_B1_beta_multiplier --instances df-XR0,fl-XM1-lvt,mr-release-XM1-o2,mr-release-XM1-r1,mr-release-XM3-o1,rb4-struct-remove-diode-load,vs-decade_up-XM1.m,vs-decade_up-XM1.w,wr-gate-XMo2-sR --workers 4 --grade-workers 4 --trial-start 2 --trials 2 --experiment-config "$HOME/trial2-pins.json" --live-root /var/tmp/trial2-rep-t2-bias_B1_beta_multiplier-live --run-root /var/tmp/trial2-rep-t2-bias_B1_beta_multiplier-runs --out trial2-rep-bias_B1_beta_multiplier.json

step 2 lb_opamp_43_9 \
  python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit lb_opamp_43_9 --instances mr-diode-XNormalTransistorNmos10,mr-diode-XNormalTransistorPmos13,mr-diode-XNormalTransistorPmos19,sb1-subtle-1,sb11-subtle-2,sb2-subtle-1,sb3-subtle-1,wr-gate-XNormalTransistorNmos8-FirstStageYs,wr-rail-bulk-XNormalTransistorNmos12-sourcePmos --workers 4 --grade-workers 4 --trial-start 2 --trials 2 --experiment-config "$HOME/trial2-pins.json" --live-root /var/tmp/trial2-rep-t2-lb_opamp_43_9-live --run-root /var/tmp/trial2-rep-t2-lb_opamp_43_9-runs --out trial2-rep-lb_opamp_43_9.json

step 3 ref_R1_bandgap \
  python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit ref_R1_bandgap --instances df-Xrb1,df-Xrb3,df-Xrb9,fl-xmp3-1v8,fz2-structural,np-xmp1,np-xmp2,np-xmp4,np-xmp6 --workers 4 --grade-workers 4 --trial-start 2 --trials 2 --experiment-config "$HOME/trial2-pins.json" --live-root /var/tmp/trial2-rep-t2-ref_R1_bandgap-live --run-root /var/tmp/trial2-rep-t2-ref_R1_bandgap-runs --out trial2-rep-ref_R1_bandgap.json

step 4 filter_F1_sallen_key_lp4 \
  python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit filter_F1_sallen_key_lp4 --instances mr-diode-XNormalTransistorPmos8,rb5-param-passive-cap,rb6-param-passive-res,sb1-subtle-1,sb2-subtle-1,sb3-subtle-1 --workers 4 --grade-workers 4 --trial-start 2 --trials 2 --experiment-config "$HOME/trial2-pins.json" --live-root /var/tmp/trial2-rep-t2-filter_F1_sallen_key_lp4-live --run-root /var/tmp/trial2-rep-t2-filter_F1_sallen_key_lp4-runs --out trial2-rep-filter_F1_sallen_key_lp4.json

step 5 lb_opamp_1_1 \
  python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit lb_opamp_1_1 --instances fz1-parameter,mr-diode-XNormalTransistorPmos8,mr-release-XDiodeTransistorNmos1-in1,mr-release-XDiodeTransistorPmos2-FirstStage-0025,mr-release-XDiodeTransistorPmos2-in1,mr-release-XDiodeTransistorPmos2-in2,vs-decade_down-odeTransistorNmos1-0034,vs-decade_up-odeTransistorPmos2-0040,vs-transpose_1-malTransistorNmos3 --workers 4 --grade-workers 4 --trial-start 2 --trials 2 --experiment-config "$HOME/trial2-pins.json" --live-root /var/tmp/trial2-rep-t2-lb_opamp_1_1-live --run-root /var/tmp/trial2-rep-t2-lb_opamp_1_1-runs --out trial2-rep-lb_opamp_1_1.json

step 6 lb_opamp_47_9 \
  python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit lb_opamp_47_9 --instances fz5-parameter,mr-diode-XNormalTransistorPmos23,sb2-subtle-1,sb5-subtle-3,sb6-subtle-2,sb7-subtle-3,vs-decade_up-odeTransistorNmos3,vs-transpose_0-odeTransistorNmos3,wr-gate-XNormalTransistorNmos9-inputVoltage --workers 4 --grade-workers 4 --trial-start 2 --trials 2 --experiment-config "$HOME/trial2-pins.json" --live-root /var/tmp/trial2-rep-t2-lb_opamp_47_9-live --run-root /var/tmp/trial2-rep-t2-lb_opamp_47_9-runs --out trial2-rep-lb_opamp_47_9.json

step 7 filter_F2_tow_thomas \
  python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit filter_F2_tow_thomas --instances mr-release-XDiodeTransistorNmos1-FirstStage-0073,sb1-subtle-1,sb5-subtle-2,sb6-subtle-2,sb7-subtle-2,sb8-subtle-3 --workers 4 --grade-workers 4 --trial-start 2 --trials 2 --experiment-config "$HOME/trial2-pins.json" --live-root /var/tmp/trial2-rep-t2-filter_F2_tow_thomas-live --run-root /var/tmp/trial2-rep-t2-filter_F2_tow_thomas-runs --out trial2-rep-filter_F2_tow_thomas.json

step 8 lb_opamp_33_7 \
  python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit lb_opamp_33_7 --instances fz2-structural,fz5-connectivity,mr-diode-XNormalTransistorNmos12,mr-diode-XNormalTransistorNmos9,mr-diode-XNormalTransistorPmos16,po-hdr-simpletwostage-12,vs-transpose_0-odeTransistorNmos1-0047,wr-gate-XNormalTransistorNmos9-inputVoltage,wr-rail-bulk-XNormalTransistorNmos7-sourcePmos --workers 4 --grade-workers 4 --trial-start 2 --trials 2 --experiment-config "$HOME/trial2-pins.json" --live-root /var/tmp/trial2-rep-t2-lb_opamp_33_7-live --run-root /var/tmp/trial2-rep-t2-lb_opamp_33_7-runs --out trial2-rep-lb_opamp_33_7.json

step 9 lb_opamp_8_7 \
  python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit lb_opamp_8_7 --instances bmlit-DiodeTransistorNmos1-x1.6,fz1-parameter,fz5-connectivity,sb11-subtle-2,sb3-subtle-1,sb4-subtle-1,sb5-subtle-2,vs-decade_down-odeTransistorPmos2,vs-decade_up-odeTransistorNmos1-0032 --workers 4 --grade-workers 4 --trial-start 2 --trials 2 --experiment-config "$HOME/trial2-pins.json" --live-root /var/tmp/trial2-rep-t2-lb_opamp_8_7-live --run-root /var/tmp/trial2-rep-t2-lb_opamp_8_7-runs --out trial2-rep-lb_opamp_8_7.json

step 10 fan_smc \
  python3 runner.py --agents claude --conditions A,B,C --split all --faults all --circuit fan_smc --instances fz1-structural --workers 4 --grade-workers 4 --trial-start 2 --trials 2 --experiment-config "$HOME/trial2-pins.json" --live-root /var/tmp/trial2-rep-t2-fan_smc-live --run-root /var/tmp/trial2-rep-t2-fan_smc-runs --out trial2-rep-fan_smc.json

echo "[$(date -u +%FT%TZ)] trial 2 replication finished; $FAILED circuit(s) exited non-zero"
exit $FAILED

