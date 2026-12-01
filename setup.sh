#!/usr/bin/env bash
# Bring a fresh machine up to the point where this benchmark runs.
#
# Audit C3: the repository holds relative paths and runs from a relocated copy, but the
# simulator and the two PDKs are ~2.2 GB and are NOT vendored. This script fetches and
# builds them, then proves the result by simulating a reference circuit.
#
#   ./setup.sh check    what is missing, and nothing else   (default)
#   ./setup.sh ngspice  build ngspice 45.2 into tools/
#   ./setup.sh verify   simulate one reference end to end
#
# The PDKs are not scripted. Neither has a stable direct download, and guessing a URL that
# later serves a different revision would silently change every measurement in this dataset.
# `check` tells you exactly what to place where; the sources are named below.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NG="$ROOT/tools/ngspice-45.2"
PDK_OPEN="$ROOT/tools/pdk-sganalog-54435919"
PDK_LB="$ROOT/dataset-build/loadbench/reduced_pdk"
ok(){ printf '  \033[32mok\033[0m    %s\n' "$1"; }
no(){ printf '  \033[31mMISSING\033[0m %s\n' "$1"; MISSING=1; }

cmd_check(){
  MISSING=0
  echo "Build tools"
  for t in gcc make git python3 unzip; do
    command -v "$t" >/dev/null && ok "$t" || no "$t"
  done
  python3 -c 'import numpy' 2>/dev/null && ok "python3 numpy" || no "python3 numpy  (pip install numpy)"

  echo
  echo "Simulator"
  if [ -x "$NG/bin/ngspice" ]; then
    v="$("$NG/bin/ngspice" --version 2>&1 | sed -n 's/.*ngspice-\([0-9.]*\).*/\1/p' | head -1)"
    [ "$v" = "45.2" ] && ok "ngspice $v at tools/ngspice-45.2" \
                      || no "ngspice is $v, this dataset was measured on 45.2"
    "$NG/bin/ngspice" --version 2>&1 | grep -q KLU \
      && ok "KLU solver present" \
      || no "built without KLU; rebuild with --enable-klu or results may differ"
  else
    no "ngspice 45.2        ->  ./setup.sh ngspice"
  fi

  echo
  echo "PDKs  (not scripted - see the note at the top of this file)"
  [ -d "$PDK_OPEN/sky130A" ] && ok "open_pdks 54435919 at tools/pdk-sganalog-54435919" \
    || no "open_pdks pinned to 54435919, installed via ciel/volare, at tools/pdk-sganalog-54435919/"
  [ -d "$PDK_LB" ] && ok "LOADBench reduced models at dataset-build/loadbench/reduced_pdk" \
    || no "LOADBench reduced_sky130_combined, from DOI 10.5281/zenodo.21759759,
            unzipped to dataset-build/loadbench/reduced_pdk/"

  echo
  echo "For Part 2 only"
  command -v claude >/dev/null && ok "claude CLI" || no "claude CLI  (Part 2 experiment only)"

  echo
  [ "$MISSING" = 0 ] && echo "Everything present. Run: ./setup.sh verify" \
                     || { echo "Install what is marked MISSING, then run this again."; exit 1; }
}

cmd_ngspice(){
  command -v gcc >/dev/null || { echo "need a C compiler"; exit 1; }
  work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
  echo "Fetching ngspice 45.2 source ..."
  curl -fSL -o "$work/ng.tar.gz" \
    https://downloads.sourceforge.net/project/ngspice/ng-spice-rework/45.2/ngspice-45.2.tar.gz
  tar xzf "$work/ng.tar.gz" -C "$work"
  cd "$work/ngspice-45.2"
  # KLU matters: the shipped banner says "Compiled with KLU Direct Linear Solver", and the
  # bandgap and the 39-device reference converge with it. --enable-xspice and --enable-osdi
  # are required by the SKY130 models.
  ./configure --prefix="$NG" --enable-klu --enable-xspice --enable-osdi \
              --enable-predictor --disable-debug --with-readline=yes
  make -j"$(nproc)"
  make install
  echo; "$NG/bin/ngspice" --version 2>&1 | head -3
}

cmd_verify(){
  cd "$ROOT"
  echo "Simulating a reference circuit over its full nine-point grid ..."
  python3 - <<'PY'
import sys,json,tempfile,subprocess
from pathlib import Path
root=Path('.').resolve()
ref=root/'dataset-build/stage4-faults/references/lb_opamp_1_1'
with tempfile.TemporaryDirectory() as td:
    out=Path(td)/'r.json'
    subprocess.run([sys.executable,str(ref/'evaluator.py'),str(ref/'dut.spice'),str(out),
                    str(Path(td)/'case'),str(ref/'params.cir')],check=False)
    if not out.exists(): print('FAILED: the evaluator produced no result'); sys.exit(1)
    d=json.loads(out.read_text())
    bad=[c for c,v in d['conditions'].items() if not v.get('ok')]
    print(f"  simulation_ok={d['simulation_ok']}  points={len(d['conditions'])}  failed={bad or 'none'}")
    sys.exit(0 if d['simulation_ok'] and not bad else 1)
PY
  echo
  echo "Now check the dataset itself:  python3 dataset-release/verify.py"
}

case "${1:-check}" in
  check) cmd_check;;
  ngspice) cmd_ngspice;;
  verify) cmd_verify;;
  *) sed -n '2,12p' "$0"; exit 1;;
esac
