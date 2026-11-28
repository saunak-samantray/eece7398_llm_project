#!/usr/bin/env python3 -I
"""Probe the Sizing Suite sky130_bgr operating point under ngspice 45.2 + pinned SKY130.
Prints every node voltage and the branch currents so the real bias point can be compared
with the textbook equations. Read-only: the upstream deck is copied, never edited in place."""
import re,subprocess
from pathlib import Path
R=next(d for d in Path(__file__).resolve().parents if (d/'dataset-build').is_dir())
SRC=R/'dataset-build/stage1-screen/circuits/sky130_bgr/circuit.sp'
NG=R/'tools/ngspice-45.2/bin/ngspice'
LIB=R/'tools/pdk-sganalog-54435919/sky130A/libs.tech/ngspice/sky130.lib.spice'
d=Path(__file__).resolve().parent/'probe'; d.mkdir(exist_ok=True)
t=SRC.read_text()
t=re.sub(r'(?im)^\.lib\s+\S*sky130\.lib\.spice[^\n]*$',f'.lib "{LIB}" tt',t)
t=re.sub(r'(?im)^\.dc\s+temp[^\n]*$','',t)
t=re.sub(r'(?im)^\.print[^\n]*$','',t)
t=re.sub(r'(?im)^\.meas[^\n]*$','',t)
t=t.replace('.end','')
t+='''
.control
op
print all
print i(vid1) i(vid2) i(vid3) i(vid4) i(vid5) i(vsup)
.endc
.end
'''
(d/'probe.cir').write_text(t)
(d/'.spiceinit').write_text('set ngbehavior=hsa\nset skywaterpdk\noption sparse\n')
p=subprocess.run([str(NG),'-b','probe.cir'],cwd=d,text=True,capture_output=True,timeout=600)
(d/'probe.log').write_text(p.stdout+p.stderr)
print(p.stdout[-3000:])
