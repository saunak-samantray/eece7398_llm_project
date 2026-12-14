#!/bin/bash
# Watch a number that must move: rows in the six circuits' journals. Never a pid alone.
cd /home/saunak/Coursework/EECE7398/circuit-debugging-project/dataset-build/stage5-eval || exit 9
DRIVER=8021
LOG=six-progress.log
last=0; stall=0
while true; do
  sleep 300
  n=$(cat trial2-rep-lb_opamp_1_1.json.jsonl trial2-rep-lb_opamp_47_9.json.jsonl trial2-rep-filter_F2_tow_thomas.json.jsonl trial2-rep-lb_opamp_33_7.json.jsonl trial2-rep-lb_opamp_8_7.json.jsonl trial2-rep-fan_smc.json.jsonl 2>/dev/null | wc -l)
  echo "$(date -u +%H:%M) rows=$n" >> $LOG
  if grep -q "incomplete model attempt already recorded" trial2-rep-*.json.jsonl 2>/dev/null; then
    echo "MARKER GUARD FIRED rows=$n" >> $LOG; echo "MARKER_GUARD rows=$n"; exit 4; fi
  if [ ! -d /proc/$DRIVER ]; then echo "DRIVER GONE rows=$n" >> $LOG; echo "DRIVER_EXITED rows=$n"; exit 1; fi
  if [ "$n" -ge 129 ]; then echo "DONE rows=$n" >> $LOG; echo "COMPLETE rows=$n"; exit 0; fi
  if [ "$n" -eq "$last" ]; then stall=$((stall+1)); else stall=0; last=$n; fi
  if [ "$stall" -ge 24 ]; then echo "STALL rows=$n" >> $LOG; echo "STALLED rows=$n"; exit 2; fi
done
