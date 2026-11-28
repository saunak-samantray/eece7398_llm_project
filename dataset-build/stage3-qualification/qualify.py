#!/usr/bin/env python3 -I
"""Stage-3 qualification sweep (ngspice 45.2, pinned SKY130 open_pdks 54435919).
For each candidate: copy source into a fresh run dir, retarget the PDK path, set supply and
temperature, run, parse the circuit's own .meas output. Writes runs/<circuit>/<point>/ and results.json.
Not a pass/fail verdict by itself; limits are applied in judge.py."""
import re,sys,json,subprocess,hashlib,shutil,itertools
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=next(d for d in Path(__file__).resolve().parents if (d/'dataset-build').is_dir())
SRC=ROOT/'dataset-build/stage1-screen/circuits'
OUT=Path(__file__).resolve().parent/'runs'
NG=ROOT/'tools/ngspice-45.2/bin/ngspice'
PDKLIB=ROOT/'tools/pdk-sganalog-54435919/sky130A/libs.tech/ngspice/sky130.lib.spice'
SUPPLY=[1.62,1.8,1.98]; TEMP=[-40,27,125]
CIRCUITS={'fan_smc':'circuit.cir','song_dacfc':'circuit.cir','qu2017_azc':'circuit.cir',
          'sky130_lp_opamp':'circuit.cir','sky130_bgr':'circuit.sp'}
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def build(name,fn,vdd,T):
    t=(SRC/name/fn).read_text()
    t=re.sub(r'\.lib\s+"?[^"\n]*sky130\.lib\.spice"?\s*(tt)?"?',f'.lib "{PDKLIB}" tt',t)
    if name=='sky130_bgr':
        t=re.sub(r'(?im)^vsup\s+vdd\s+gnd\s+dc\s+[\d.]+',f'vsup vdd gnd dc {vdd}',t)
        t=re.sub(r'(?im)^\.meas dc vref FIND V\(vref\) AT=27',
          '.meas dc vref_m40 FIND V(vref) AT=-40\n.meas dc vref FIND V(vref) AT=27\n.meas dc vref_125 FIND V(vref) AT=125\n.meas dc vref_max MAX V(vref)\n.meas dc vref_min MIN V(vref)',t)
    elif name=='sky130_lp_opamp':
        # dual +/-V supplies as shipped; scale both
        t=re.sub(r'(?im)^v1 vdd gnd dc 1\.8',f'v1 vdd gnd dc {vdd}',t)
        t=re.sub(r'(?im)^v2 vss gnd dc -1\.8',f'v2 vss gnd dc -{vdd}',t)
        t=t.replace('.ac dec',f'.temp {T}\n.ac dec')
    else:
        t=re.sub(r'(?im)^\.PARAM supply_voltage = 1\.8',f'.PARAM supply_voltage = {vdd}',t)
        t=t.replace('.PARAM supply_voltage',f'.temp {T}\n.PARAM supply_voltage',1)
    return t
def parse(log):
    m={}
    for l in log.splitlines():
        r=re.match(r'^\s*([A-Za-z0-9_]+)\s*=\s*([+-]?\d+\.?\d*(?:[eE][+-]?\d+)?)\b',l)
        if r: m.setdefault(r.group(1).lower(),float(r.group(2)))
    return m
def job(a):
    name,vdd,T=a; fn=CIRCUITS[name]
    d=OUT/name/f'v{vdd}_T{T}'
    if d.exists(): shutil.rmtree(d)
    d.mkdir(parents=True)
    # copy auxiliary testbench-dir files not needed; deck is self-contained
    deck=d/fn; deck.write_text(build(name,fn,vdd,T))
    try:
        p=subprocess.run([str(NG),'-b',fn],cwd=d,text=True,capture_output=True,timeout=600)
        log=p.stdout+'\n'+p.stderr; rc=p.returncode
    except subprocess.TimeoutExpired: log='TIMEOUT'; rc='timeout'
    (d/'run.log').write_text(log)
    diag=[l for l in log.splitlines() if re.search(r'\b(warning|error|fatal|failed|singular|no convergence)\b',l,re.I)]
    for f in d.iterdir():
        if f.name not in (fn,'run.log') : f.unlink() if f.is_file() else None
    return dict(circuit=name,vdd=vdd,temp=T,exit=rc,metrics=parse(log),diag_count=len(diag),diag=diag[:8],deck_sha256=sha(deck))
if __name__=='__main__':
    names=sys.argv[1:] or list(CIRCUITS)
    jobs=[(n,v,T) for n in names for v,T in itertools.product(SUPPLY,TEMP)]
    with ThreadPoolExecutor(4) as ex: res=list(ex.map(job,jobs))
    (OUT.parent/'results.json').write_text(json.dumps(dict(simulator=str(NG),pdk=str(PDKLIB),results=res),indent=1))
    for r in res: print(r['circuit'],r['vdd'],r['temp'],r['exit'],r['diag_count'],{k:round(v,3) for k,v in r['metrics'].items() if k in('dcgain','gain_bandwidth_product','phase_in_deg','phase_margin','gain','ugf','pm','vref','vref_m40','vref_125')})
