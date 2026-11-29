#!/bin/bash
# Wait for the circuit verification to finish, then record the 9-point grid for every
# retained instance, one circuit at a time. Slow circuits get fewer workers because
# over-parallelising ngspice is what made an earlier audit mistake contention for failure.
set -u
S4="$(cd "$(dirname "$0")/../dataset-build/stage4-faults" && pwd)"
# No wait loop: a pgrep-based wait deadlocks the moment any other shell's command line
# mentions the pattern, which is exactly what stalled this script for 90 minutes. The
# caller is responsible for starting this only once the simulator is free.
echo "=== characterizing $(date +%H:%M) ==="
for c in filter_F2_tow_thomas lb_opamp_1_1 lb_opamp_8_7 lb_opamp_33_7 lb_opamp_43_9 \
         lb_opamp_47_9 bias_B1_beta_multiplier ref_R1_bandgap fan_smc; do
  w=2; case "$c" in fan_smc|ref_R1_bandgap|bias_B1_beta_multiplier) w=2;; lb_opamp_*|filter_*) w=3;; esac
  echo "=============== $c (workers=$w) ==============="
  ( cd "$S4" && timeout 14400 python3 characterize.py "$c" --workers "$w" ) 2>&1 | tail -14
  echo "   exit=$?"
done
echo "=== CHARACTERIZE ALL DONE $(date +%H:%M) ==="
