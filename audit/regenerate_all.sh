#!/bin/bash
# Regenerate every circuit with the CURRENT generator, so the shipped dataset is the one the
# shipped code produces, and add combined faults. Sequential on purpose: running these in
# parallel starves the DC/transient-heavy circuits and they time out.
set -u
cd "$(dirname "$0")/../dataset-build/stage4-faults"
# fast first, so failures surface early
for spec in "filter_F2_tow_thomas 7" "lb_opamp_8_7 6" "lb_opamp_1_1 6" "lb_opamp_33_7 6" \
            "lb_opamp_43_9 6" "lb_opamp_47_9 6" "bias_B1_beta_multiplier 7" \
            "ref_R1_bandgap 7" "fan_smc 6"; do
  set -- $spec
  echo "=============== $1 (fuzz=$2, combined=3) ==============="
  python3 generate.py "$1" --fuzz "$2" --combined 3 2>&1 | tail -4
  echo "   exit=$?"
done
echo "=============== ALL DONE ==============="
