#!/usr/bin/env bash
# Balance trial 1: re-attempt the five cells the API rate limiter cut off mid-run.
#
# WHY THIS IS A DELIBERATE SECOND PAID ATTEMPT, NOT AN ACCIDENT.
# All five rows carry status=infrastructure_failure, failure_stage=service,
# api_error_status=429. Four of them had already submitted a candidate when they were cut
# (candidate_id 1-2) and ALL five had already spent money (cost_usd 0.62-1.48). Because
# they spent, runner._compromised() correctly refuses to retry them under --resume, and
# their trial-1 evidence directories already hold model-attempt.started. So a fresh
# --run-root is required, and that is exactly the thing that normally signals an accident.
# Here it is intended: the first attempt produced NO grade (verified_repair is null), so
# there is no measurement to overwrite, and nothing of the first attempt is deleted.
#
# The five were lost because of WHEN they ran, not WHAT they are: the limiter hit during
# two batches. Every ungradable cell is re-attempted, none is cherry-picked, and whatever
# these five return is the result -- including if it weakens the headline comparison.
set -uo pipefail
cd /home/saunak/Coursework/EECE7398/circuit-debugging-project/dataset-build/stage5-eval || exit 1
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
LOG="$PWD/balance-t1.log"
: >> "$LOG"
exec > >(tee -a "$LOG") 2>&1

exec 9>/var/tmp/trial-replication.lock
flock -n 9 || { echo "FAIL: a replication holds the lock"; exit 1; }
[ -x "$HOME/.local/bin/claude" ] || { echo "FAIL: no claude binary"; exit 1; }
[ -f "$HOME/trial2-pins.json" ]  || { echo "FAIL: no pins file"; exit 1; }

echo "[$(date -u +%FT%TZ)] balancing trial 1: 5 cells"

# 4 runs: lb_opamp_47_9, condition B only
python3 runner.py --agents claude --conditions B --split all --faults all \
  --circuit lb_opamp_47_9 \
  --instances sb2-subtle-1,sb5-subtle-3,sb6-subtle-2,sb7-subtle-3 \
  --workers 4 --grade-workers 4 \
  --experiment-config "$HOME/trial2-pins.json" \
  --live-root /var/tmp/trial2-bal-lb_opamp_47_9-live \
  --run-root  /var/tmp/trial2-bal-lb_opamp_47_9-runs \
  --out trial2-bal-lb_opamp_47_9.json
echo "[$(date -u +%FT%TZ)] lb_opamp_47_9 exit $?"

# 1 run: lb_opamp_33_7, condition A only
python3 runner.py --agents claude --conditions A --split all --faults all \
  --circuit lb_opamp_33_7 \
  --instances wr-gate-XNormalTransistorNmos9-inputVoltage \
  --workers 1 --grade-workers 1 \
  --experiment-config "$HOME/trial2-pins.json" \
  --live-root /var/tmp/trial2-bal-lb_opamp_33_7-live \
  --run-root  /var/tmp/trial2-bal-lb_opamp_33_7-runs \
  --out trial2-bal-lb_opamp_33_7.json
echo "[$(date -u +%FT%TZ)] lb_opamp_33_7 exit $?"
echo "[$(date -u +%FT%TZ)] balance finished"
