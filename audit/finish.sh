#!/bin/bash
# Wait for regeneration, then run the whole downstream pipeline in one go.
set -u
A="$(cd "$(dirname "$0")" && pwd)"
S4="$A/../dataset-build/stage4-faults"
# wait for the driver to finish, however it ends
while pgrep -f "regenerate_all.sh" >/dev/null 2>&1 || pgrep -f "generate.py" >/dev/null 2>&1; do
  sleep 20
done
echo "=== regeneration ended ==="
grep -E "^=====|yield:|ABORT" "$A/regenerate.log" | tail -30
echo
echo "=== freeze ==="
( cd "$S4" && python3 freeze.py ) 2>&1 | tail -14
echo
echo "=== independent verification ==="
python3 "$A/verify_dataset.py" 2>&1 | tail -30
echo
echo "=== audit report ==="
python3 "$A/report.py" 2>&1 | tail -14
echo
echo "=== document drift (stale docs expected here) ==="
python3 "$A/check_docs.py" 2>&1 | tail -20
echo "=== FINISH SCRIPT DONE ==="
