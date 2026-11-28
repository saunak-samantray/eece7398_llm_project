#!/usr/bin/env python3
"""Stage-1 screen: run each suite circuit's checked-in default in a disposable copy
(this dir), with system ngspice, using the suite's own regex parser and spec limits.
Records exit code, metrics, spec pass, diagnostics, elapsed time, source SHA-256.
NOT an electrical qualification. Re-running overwrites logs/results."""
import json,re,subprocess,sys,time,math,hashlib,shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R=Path(__file__).resolve().parent
SUITE=next(d for d in Path(__file__).resolve().parents if (d/'dataset-build').is_dir())/'setup-2026-11-22/opensource-analog-circuits'
sys.path.insert(0,str(SUITE))
from benchmark.ngspice_benchmark import NgspiceBenchmark
def run(name):
    d=R/'circuits'/name; cfg=json.loads((d/'config.json').read_text())
    f=d/Path(cfg['circuit_file']).name
    row={'name':name,'source_sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
    try:
        b=NgspiceBenchmark.from_config(str(d/'config.json'))
        t=time.monotonic()
        p=subprocess.run(['/usr/bin/ngspice','-b',f.name],cwd=d,text=True,capture_output=True,timeout=240)
        log=p.stdout+'\n'+p.stderr; (d/'screen.log').write_text(log)
        row.update(exit=p.returncode,elapsed_s=round(time.monotonic()-t,1))
        m=b.metrics_parser(log); row['metrics']=m; chk={}
        for k,(op,tg) in cfg.get('specs',{}).items():
            v=m.get(k); ok=isinstance(v,(int,float)) and math.isfinite(v) and (v>tg if op=='>' else v<tg)
            chk[k]={'value':v,'op':op,'target':tg,'pass':bool(ok)}
        row['checks']=chk
        row['diagnostics']=[l for l in log.splitlines() if re.search(r'\b(warning|error|fatal|failed)\b',l,re.I)][:10]
        row['specs_pass']=bool(chk) and all(c['pass'] for c in chk.values())
    except subprocess.TimeoutExpired: row['exit']='timeout'
    except Exception as e: row['exit']='exception: %s'%e
    print(name,row.get('exit'),row.get('specs_pass'),flush=True); return row
names=sorted(p.name for p in (R/'circuits').iterdir())
with ThreadPoolExecutor(4) as ex: res=list(ex.map(run,names))
(R/'screen-results.json').write_text(json.dumps({'simulator':'/usr/bin/ngspice 42','scope':'default design points, suite parser/limits, disposable copies; not qualification','results':res},indent=1))
