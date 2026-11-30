import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent/'release-build'))
import netlist as NL, draw, layouts, check
REL=HERE.parent/'dataset-release'/'circuits'
ok=True
for cid in sorted(layouts.LAY):
    base=REL/cid/'reference'
    devs,nets,ports=NL.parse((base/'dut.spice').read_text())
    params=draw.load_params(base/'params.cir')
    try:
        svg,rep=draw.render(devs,layouts.LAY[cid],cid,'',params=params)
    except Exception as e:
        print(f'{cid:28} RENDER FAILED  {type(e).__name__}: {e}'); ok=False; continue
    (HERE/'_preview'/f'{cid}.svg').write_text(svg)
    fails=check.check(devs,rep)
    print(f'{cid:28} {len(devs):3} devices  {len(svg)//1024:3} kB  '+('OK' if not fails else f'{len(fails)} PROBLEM(S)'))
    for f in fails[:6]: print('      -',f); ok=False
print('\nall clean' if ok else '\nproblems above')
