#!/usr/bin/env python3
"""Integrity check for this dataset release. Pure Python: no ngspice, no PDK, no dependencies.

For every fault instance it re-applies the recorded patch to the reference netlist shipped in
this folder and checks both SHA-256 hashes, then reverses it and checks the reference comes back
byte-for-byte. Run:  python3 verify.py
"""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
def sha(b): return hashlib.sha256(b).hexdigest()
def apply_one(data,p,reverse=False):
    old,new=(p['new_line'],p['old_line']) if reverse else (p['old_line'],p['new_line'])
    want=p['faulty_sha256'] if not reverse else p['reference_sha256']
    src=p['reference_sha256'] if not reverse else p['faulty_sha256']
    if sha(data)!=src: raise ValueError('input hash mismatch')
    o=old.encode(); n=new.encode()
    if data.count(o)!=1: raise ValueError('target line is not unique')
    out=data.replace(o,n,1)
    if sha(out)!=want: raise ValueError('output hash mismatch')
    return out
def apply_any(data,patch,reverse=False):
    if patch.get('kind')!='chain': return apply_one(data,patch,reverse)
    ps=patch['parts'][::-1] if reverse else patch['parts']
    out=data
    for p in ps: out=apply_one(out,p,reverse)
    want=patch['reference_sha256'] if reverse else patch['faulty_sha256']
    if sha(out)!=want: raise ValueError('chain hash mismatch')
    return out
d=json.loads((HERE/'dataset.json').read_text())
ok=bad=0; problems=[]
for r in d['instances']:
    ref=HERE/'circuits'/r['circuit']/'reference'/r['target_file']
    patch=json.loads((HERE/'circuits'/r['circuit']/'faults'/r['name']/'patch.json').read_text())
    try:
        f=apply_any(ref.read_bytes(),patch)
        back=apply_any(f,patch,reverse=True)
        if back!=ref.read_bytes(): raise ValueError('reversal did not restore the reference')
        ok+=1
    except Exception as e:
        bad+=1; problems.append(f"{r['circuit']}/{r['name']}: {e}")
print(f'{ok}/{ok+bad} patches apply and reverse exactly')
for p in problems: print('  FAIL',p)
raise SystemExit(1 if bad else 0)
