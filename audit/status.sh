#!/bin/bash
# One command, one screen: everything in flight and a measured ETA. Written because checking
# state with five ad-hoc commands per look is slow and expensive; this is the only check needed.
cd /home/saunak/Coursework/EECE7398/circuit-debugging-project
D=dataset-build/stage4-faults/instances
echo "=== $(date +%H:%M:%S)  load $(cut -d' ' -f1 /proc/loadavg) on $(nproc) cores, $(pgrep -c ngspice 2>/dev/null||echo 0) sims ==="
echo "running:"
pgrep -af "stage4-faults/(expand|regen_removals|fix_tells)|queue.sh" 2>/dev/null \
  | grep -v "grep\|bash -c" | sed 's#.*stage4-faults/#   #;s#.*scratchpad/#   #' | cut -c1-78
echo
printf 'rebuild      %s/55 verified\n' "$(find $D/*/regen -name result.json 2>/dev/null|wc -l)"
printf 'tell fix     %s/3 verified\n'  "$(find $D/*/fixtells -name result.json 2>/dev/null|wc -l)"
printf 'ref_R1 pass1 %s/%s grids\n' \
  "$(find $D/ref_R1_bandgap/expand -path '*/grid/result.json' 2>/dev/null|wc -l)" \
  "$(ls -d $D/ref_R1_bandgap/expand/c-*/grid 2>/dev/null|wc -l)"
echo
echo "cohort files written:"
for c in $(ls $D); do
  p=$([ -f "$D/$c/expanded-instances.json" ] && echo p1 || echo "--")
  w=$([ -f "$D/$c/expanded-wires.json" ] && echo wire || echo "----")
  v=$([ -f "$D/$c/expanded-values.json" ] && echo val || echo "---")
  printf '   %-28s %s %s %s\n' "$c" "$p" "$w" "$v"
done
echo
echo "last 6 log lines:"
tail -6 dataset-build/stage5-eval/expand-2026-12-05/run.log | sed 's/^/   /' | cut -c1-80
echo "regen log:"
tail -3 dataset-build/stage5-eval/expand-2026-12-05/regen.log | sed 's/^/   /' | cut -c1-80
