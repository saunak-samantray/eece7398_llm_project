#!/usr/bin/env bash
set -euo pipefail
project="$HOME/Coursework/EECE7398/circuit-debugging-project"
source_dir="$project/sganalog-original-opamp/xschem"
pdk_dir="$project/setup-2026-11-22/opensource-analog-circuits/sky130_pdk/libs.tech/xschem"
case "${1:-opamp}" in
  opamp) schematic="$source_dir/opamp_1.sch" ;;
  testbench) schematic="$source_dir/opamp_1_tb.sch" ;;
  *) echo "Usage: $0 [opamp|testbench]" >&2; exit 2 ;;
esac
cd "$source_dir"
exec xschem --rcfile /usr/share/xschem/xschemrc --tcl "set XSCHEM_LIBRARY_PATH {/usr/share/xschem/xschem_library:$source_dir:$pdk_dir}" "$schematic"
