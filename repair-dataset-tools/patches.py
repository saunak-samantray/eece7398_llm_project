"""Reversible, hash-checked netlist patches. No circuit selection or simulation."""
from __future__ import annotations
import hashlib,json,re
from pathlib import Path

VERSION=1
class PatchError(ValueError): pass

def sha(data:bytes)->str:return hashlib.sha256(data).hexdigest()

def _replace_once(data:bytes, old:bytes, new:bytes)->bytes:
    if not old or old==new or data.count(old)!=1: raise PatchError('patch must change exactly one unique byte sequence')
    return data.replace(old,new,1)

def make_patch(reference:bytes, old_line:bytes, new_line:bytes, *, category:str, seed:int, target:str)->dict:
    if category not in {'parameter','connectivity','structural'}: raise PatchError('unknown category')
    for line in (old_line,new_line):
        if b'\n' in line.rstrip(b'\r\n') or not line.endswith(b'\n'): raise PatchError('one complete line required')
    changed=_replace_once(reference,old_line,new_line)
    return {'version':VERSION,'category':category,'seed':int(seed),'target':target,'old_line':old_line.decode('utf-8'),'new_line':new_line.decode('utf-8'),'reference_sha256':sha(reference),'faulty_sha256':sha(changed)}

def apply(data:bytes, patch:dict, *, reverse:bool=False)->bytes:
    if patch.get('version')!=VERSION: raise PatchError('unsupported patch version')
    before='faulty_sha256' if reverse else 'reference_sha256';after='reference_sha256' if reverse else 'faulty_sha256'
    if sha(data)!=patch[before]:raise PatchError('input hash mismatch')
    old=patch['new_line' if reverse else 'old_line'].encode();new=patch['old_line' if reverse else 'new_line'].encode();out=_replace_once(data,old,new)
    if sha(out)!=patch[after]:raise PatchError('output hash mismatch')
    return out

def scale_device_parameter(reference:bytes,instance:str,parameter:str,factor:float,seed:int)->dict:
    """Scale one literal numeric instance parameter; rejects control/testbench directives."""
    if not (0 < factor < float('inf')):raise PatchError('invalid scale')
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.$-]*',instance):raise PatchError('invalid instance')
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',parameter):raise PatchError('invalid parameter')
    candidates=[];control=False
    for line in reference.splitlines(keepends=True):
        stripped=line.strip().lower()
        if stripped.startswith(b'.control'):control=True
        if not control and line.lower().startswith(instance.lower().encode()+b' '):candidates.append(line)
        if stripped.startswith(b'.endc'):control=False
    if len(candidates)!=1:raise PatchError('instance not unique or unavailable')
    old=candidates[0]; pattern=rb'(?i)(?<![\w.])('+re.escape(parameter.encode())+rb'\s*=\s*)([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)(?![\w.])'
    matches=list(re.finditer(pattern,old))
    if len(matches)!=1:raise PatchError('parameter must have exactly one unitless numeric literal')
    m=matches[0];value=float(m.group(2))*factor
    if not (0 < value < float('inf')):raise PatchError('invalid changed value')
    new=old[:m.start(2)]+format(value,'.15g').encode()+old[m.end(2):]
    return make_patch(reference,old,new,category='parameter',seed=seed,target=instance+'.'+parameter)
