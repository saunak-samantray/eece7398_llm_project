#!/usr/bin/env python3 -I
import re,subprocess,json,sys,itertools
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R=next(d for d in Path(__file__).resolve().parents if (d/'dataset-build').is_dir())
SRC=(R/'sganalog-upstream/circuits/AsalGolmanesh__tt08-bgr__xschem__BGRwOpamp/BGRwOpamp.spice').read_text()
NG=R/'tools/ngspice-45.2/bin/ngspice'; LIB=R/'tools/pdk-sganalog-54435919/sky130A/libs.tech/ngspice/sky130.lib.spice'
OUT=Path(__file__).resolve().parent/'runs'
def job(a):
    vdd,=a; d=OUT/f'v{vdd}'; d.mkdir(parents=True,exist_ok=True)
    t=re.sub(r'(?im)^\.lib\s+\S+\s+tt','',SRC); t=t.replace('V1 VDD GND 1.8',f'V1 VDD GND {vdd}'); assert f'GND {vdd}' in t
    t=t.replace('.end\n','',1) if t.rstrip().endswith('.end') else t
    t=t.rstrip()[:-4] if t.rstrip().lower().endswith('.end') else t
    t+=f'''
.lib "{LIB}" tt
.control
dc temp -40 125 5
meas dc vbgr_m40 FIND v(vbgr) AT=-40
meas dc vbgr_27 FIND v(vbgr) AT=27
meas dc vbgr_125 FIND v(vbgr) AT=125
meas dc vbgr_max MAX v(vbgr)
meas dc vbgr_min MIN v(vbgr)
meas dc idd_27 FIND i(v1) AT=27
print v(vbgr)
.endc
.end
'''
    (d/'deck.cir').write_text(t); (d/'.spiceinit').write_text('set ngbehavior=hsa\nset skywaterpdk\noption sparse\n')
    p=subprocess.run([str(NG),'-b','deck.cir'],cwd=d,text=True,capture_output=True,timeout=900); log=p.stdout+p.stderr; (d/'run.log').write_text(log)
    m={k:float(v) for k,v in re.findall(r'^(vbgr_\w+|idd_27)\s*=\s*([+-]?[\d.eE+-]+)',log,re.M)}
    diag=[l for l in log.splitlines() if re.search(r'\b(warning|error|fatal|singular)\b',l,re.I)]
    return dict(vdd=vdd,exit=p.returncode,metrics=m,diag=diag[:6])
res=[job((v,)) for v in (1.62,1.8,1.98)]
(Path(__file__).resolve().parent/'results.json').write_text(json.dumps(res,indent=1))
for r in res: print(r)
