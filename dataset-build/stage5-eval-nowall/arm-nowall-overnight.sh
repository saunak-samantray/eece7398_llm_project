#!/usr/bin/env bash
# Arm the two no-wall pilot batches as systemd user timers, 9 December 2026.
#
# WHY TIMERS AND NOT A SLEEPING SHELL
#   A transient systemd --user timer can be listed (systemctl --user list-timers), read
#   (journalctl --user -u nowall-batch1) and cancelled (systemctl --user stop
#   nowall-batch1.timer) by anyone at the keyboard. A backgrounded shell asleep for seven
#   hours can only be found with ps and killed by guesswork.
#
# WHEN THEY FIRE, AND WHY THEN
#   The account's 5-hour usage window resets at 2026-12-10 05:39:59 UTC. Batch 1 fires at
#   05:45 UTC, five minutes later. Using the account then opens a fresh 5-hour window which
#   closes about 10:45 UTC, so batch 2 fires at 10:55 UTC, in the window after that.
#
#   In local time that is 00:45 and 05:55 on the morning of 10 December.
#
# WHY IT ARMS A COPY
#   Both timers resolve their command at fire time. Arming the working tree would mean that
#   editing run-nowall-batch.sh between now and 10:55 silently changes what runs - and that
#   editing it WHILE batch 1 executes corrupts batch 1 through the byte-offset trap in
#   CLAUDE.md and hands batch 2 the edited text. So this copies the script to a read-only
#   path under /var/tmp and arms the copy. NOWALL_HOME tells the copy where the project is.
#
# WHAT THIS CANNOT CHECK
#   A shell script has no way to ask how full the usage window is. These are clock times,
#   not measurements. If the account is used heavily between now and 05:45 UTC the window
#   may not be as empty as assumed, and batch 1 will be refused. A refusal is not reliably
#   free - see the recovery note in run-nowall-batch.sh before repeating anything.
#
#   The machine must also stay awake and the session must stay logged in. Idle suspend is
#   off on both mains and battery, but closing the lid still suspends by default, and these
#   timers live in your login session's user manager: a logout or reboot takes them with it,
#   silently. loginctl enable-linger makes them survive a logout.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$HERE/run-nowall-batch.sh"
STAMP="${NOWALL_STAMP:-2026-12-10}"
FROZEN="/var/tmp/nowall-${STAMP}-batch.sh"
WHEN1="2026-12-10 05:45:00 UTC"
WHEN2="2026-12-10 10:55:00 UTC"

[ -f "$SRC" ] || { echo "FAIL: $SRC is missing"; exit 1; }
bash -n "$SRC" || { echo "FAIL: $SRC does not parse"; exit 1; }

now=$(date +%s)
S1=$(date -d "$WHEN1" +%s)
S2=$(date -d "$WHEN2" +%s)

echo "batch 1   6 runs   sb1-subtle-1, sb11-subtle-2   fires $WHEN1   ($(date -d "$WHEN1" '+%Z %a %H:%M'))"
echo "batch 2   3 runs   sb3-subtle-1                  fires $WHEN2   ($(date -d "$WHEN2" '+%Z %a %H:%M'))"
echo "stamp     $STAMP"
echo "source    $SRC"
echo "frozen as $FROZEN"
echo

# systemd-run accepts a calendar time in the past, warns on stderr, exits 0, and never runs
# the service. Verified live on 9 December. set -e does not catch it, so check here.
for w in "$WHEN1" "$WHEN2"; do
  if [ "$(date -d "$w" +%s)" -le "$now" ]; then
    echo "FAIL: $w is in the past. systemd would accept it, print 'armed', and run nothing."
    exit 1
  fi
done
[ "$S2" -gt "$S1" ] || { echo "FAIL: batch 2 is not after batch 1"; exit 1; }

# Guard without --type, so that a still-RUNNING nowall-batch1.service is seen even after its
# timer has elapsed and been garbage-collected. list-units prefixes a failed unit with a
# bullet, which a ^-anchored match would miss, so match anywhere in the line.
if systemctl --user list-units --all --no-legend 2>/dev/null | grep -Eq 'nowall-batch[12]\.(timer|service)'; then
  echo "FAIL: a nowall batch unit is already loaded. Inspect, then clear it:"
  systemctl --user list-units --all --no-legend | grep -E 'nowall-batch[12]' | sed 's/^/    /'
  echo "    systemctl --user stop nowall-batch1.timer nowall-batch2.timer"
  exit 1
fi

for inst in sb1-subtle-1 sb11-subtle-2 sb3-subtle-1; do
  if ls -d /var/tmp/nowall-*-runs/lb_opamp_43_9__"${inst}"__*__claude/model-attempt.started >/dev/null 2>&1; then
    echo "FAIL: $inst has already been attempted somewhere under /var/tmp. Arming would pay twice."
    exit 1
  fi
done

if [ "${1:-}" != "arm" ]; then
  echo "DRY RUN. Arming these commits real money: about \$28 expected, \$90 at the per-run ceiling."
  echo "Re-run as:  bash $(basename "${BASH_SOURCE[0]}") arm"
  exit 0
fi

install -m 0555 "$SRC" "$FROZEN"
echo "froze $(wc -l < "$FROZEN") lines to $FROZEN (read-only)"

# Arm batch 2 first. If arming batch 1 then fails, batch 2 alone is harmless and visible;
# the reverse order would leave batch 1 armed and spending while the script exits non-zero.
systemd-run --user --unit=nowall-batch2 --description="no-wall pilot batch 2 (3 runs)" \
  --on-calendar="$WHEN2" --timer-property=AccuracySec=10s \
  --setenv=NOWALL_HOME="$HERE" --setenv=NOWALL_STAMP="$STAMP" --setenv=NOWALL_SCHED="$S2" \
  /bin/bash "$FROZEN" 2 spend

if ! systemd-run --user --unit=nowall-batch1 --description="no-wall pilot batch 1 (6 runs)" \
  --on-calendar="$WHEN1" --timer-property=AccuracySec=10s \
  --setenv=NOWALL_HOME="$HERE" --setenv=NOWALL_STAMP="$STAMP" --setenv=NOWALL_SCHED="$S1" \
  /bin/bash "$FROZEN" 1 spend
then
  echo "FAIL: batch 1 would not arm. Rolling batch 2 back so nothing is left half-armed."
  systemctl --user stop nowall-batch2.timer || true
  exit 1
fi

echo
echo "armed:"
systemctl --user list-timers --all --no-legend 'nowall-batch*' | sed 's/^/    /'
echo
echo "to inspect or cancel:"
echo "  systemctl --user list-timers 'nowall-batch*'"
echo "  systemctl --user stop nowall-batch1.timer nowall-batch2.timer"
echo "  journalctl --user -u nowall-batch1 -f"
echo "  tail -f $HERE/nowall-batch1-${STAMP}.log"
