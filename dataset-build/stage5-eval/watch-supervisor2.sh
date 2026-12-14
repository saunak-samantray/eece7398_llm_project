#!/bin/bash
cd /home/saunak/Coursework/EECE7398/circuit-debugging-project/dataset-build/stage5-eval || exit 9
while [ -d /proc/10249 ]; do sleep 300; done
echo "SUPERVISOR EXITED"
tail -5 supervise.log
for c in lb_opamp_1_1 lb_opamp_47_9 filter_F2_tow_thomas lb_opamp_33_7 lb_opamp_8_7 fan_smc; do
  printf '%-30s ' "$c"; python3 batch_state.py "trial2-rep-$c.json" 2>&1 | tr '\n' ' '; echo
done
