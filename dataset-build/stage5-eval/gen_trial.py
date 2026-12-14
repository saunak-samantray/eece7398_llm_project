#!/usr/bin/env python3
"""Generate a trial-N replication script from TRIAL2-HANDOFF.md.

The instance lists are NOT retyped: they are lifted verbatim from the handoff file that
audit/check_handoff.py already validates. Only the trial number and the three path flags
are rewritten, so trial N is the same protocol as trial 1 in every other respect.
"""
import re, sys, shlex
from pathlib import Path

HERE = Path('/home/saunak/Coursework/EECE7398/circuit-debugging-project/dataset-build/stage5-eval')
TRIAL = int(sys.argv[1])
assert TRIAL >= 2, 'trial 1 already exists; this only adds trials 2 and up'

text = (HERE / 'TRIAL2-HANDOFF.md').read_text()
cmds = re.findall(r'^cd dataset-build/stage5-eval && python3 runner\.py .*$', text, re.M)
real = [c for c in cmds if '--conditions A,B,C' in c]
print(f'# {len(cmds)} commands in handoff, {len(real)} real A,B,C runs', file=sys.stderr)

ORDER = ['--agents','--conditions','--split','--faults','--circuit','--instances',
         '--workers','--grade-workers','--trial-start','--trials',
         '--experiment-config','--live-root','--run-root','--out']
steps, circuits = [], []
for c in real:
    toks = shlex.split(c.split('&& ', 1)[1])
    d, i = {}, 0
    while i < len(toks):
        if toks[i].startswith('--'):
            d[toks[i]] = toks[i+1]; i += 2
        else:
            i += 1
    circ = d['--circuit']; circuits.append(circ)
    assert d['--split'] == 'all', f'{circ}: --split is not all'
    # The --out prefix MUST start with "trial2-": .gitignore:49 ignores
    # dataset-build/stage5-eval/*.json.jsonl and un-ignores only trial2-*.json.jsonl, and
    # that rule's comment says any trial-2 journal is the record and must be committed.
    d['--live-root'] = f'/var/tmp/trial2-rep-t{TRIAL}-{circ}-live'
    d['--run-root']  = f'/var/tmp/trial2-rep-t{TRIAL}-{circ}-runs'
    d['--out']       = f'trial2-rep-{circ}.json'
    d['--trial-start'] = str(TRIAL)
    d['--trials']      = str(TRIAL)
    assert set(d) == set(ORDER), f'{circ}: flag mismatch {set(d) ^ set(ORDER)}'
    # tilde must NOT be quoted or the shell cannot expand it; emit $HOME instead
    parts = []
    for k in ORDER:
        v = d[k]
        if k == '--experiment-config':
            assert v == '~/trial2-pins.json', f'unexpected pins path {v}'
            parts.append(f'{k} "$HOME/trial2-pins.json"')
        else:
            parts.append(f'{k} {shlex.quote(v)}')
    steps.append((circ, 'python3 runner.py ' + ' '.join(parts)))

assert len(set(circuits)) == len(circuits) == 10, f'expected 10 distinct circuits, got {circuits}'
assert circuits[-1] == 'fan_smc', 'fan_smc must run last (46 min CPU per grading)'

body = '\n\n'.join(f'step {n} {circ} \\\n  {cmd}' for n, (circ, cmd) in enumerate(steps, 1))

print(f'''#!/usr/bin/env bash
# Trial {TRIAL}: a full replication of the 76-task hard sample under all three conditions.
# Generated from TRIAL2-HANDOFF.md; instance lists are verbatim from there.
# Identical protocol to trial 1: same pins, same 900 s wall, --workers 4 --grade-workers 4.
# Trial {TRIAL} jobs write directories suffixed __t{TRIAL} (runner.py:131), so no trial-1
# evidence directory and no trial-1 model-attempt.started marker is touched.
set -uo pipefail
cd /home/saunak/Coursework/EECE7398/circuit-debugging-project/dataset-build/stage5-eval || exit 1
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
LOG="$PWD/rep-t{TRIAL}.log"
: >> "$LOG"
exec > >(tee -a "$LOG") 2>&1

exec 9>/var/tmp/trial-replication.lock
flock -n 9 || {{ echo "FAIL: another replication holds the lock"; exit 1; }}

[ -x "$HOME/.local/bin/claude" ] || {{ echo "FAIL: no claude at ~/.local/bin/claude"; exit 1; }}
[ -f "$HOME/trial2-pins.json" ]  || {{ echo "FAIL: no pins at ~/trial2-pins.json"; exit 1; }}
"$HOME/.local/bin/claude" --version | grep -q "$(python3 -c "import json;print(json.load(open('$HOME/trial2-pins.json'))['cli_version'])")" \\
  || {{ echo "FAIL: claude --version does not match the pinned cli_version"; exit 1; }}

FAILED=0; CONSEC=0
step() {{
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
  "$@" "${{extra[@]}}"
  local rc=$?
  echo "[$(date -u +%FT%TZ)] step $n/10 $circ exit $rc"
  if [ $rc -ne 0 ]; then FAILED=$((FAILED+1)); CONSEC=$((CONSEC+1)); else CONSEC=0; fi
  return 0
}}

echo "[$(date -u +%FT%TZ)] trial {TRIAL} replication starting: 10 circuits, 76 tasks, 228 runs"

{body}

echo "[$(date -u +%FT%TZ)] trial {TRIAL} replication finished; $FAILED circuit(s) exited non-zero"
exit $FAILED
''')
