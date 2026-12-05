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

def make_patch(reference:bytes, old_line:bytes, new_line:bytes, *, category:str, seed:int, target:str,
               block:bool=False)->dict:
    """One reversible edit. `block` allows the two sides to span more than one line.

    The one-line rule exists so an edit cannot quietly become a rewrite. A DELETION is the one
    case it cannot express: reversing a deletion has to insert the line back, and an empty
    string is not a unique anchor to insert at. That is why op_remove used to leave
    `* removed XM3` behind - a marker that names the fault outright. With `block`, a deletion
    anchors on its neighbour instead (see make_deletion), and the faulty netlist carries no
    trace of what was taken out.
    """
    if category not in {'parameter','connectivity','structural'}: raise PatchError('unknown category')
    for line in (old_line,new_line):
        if not line.endswith(b'\n'): raise PatchError('each side must end in a newline')
        if not block and b'\n' in line.rstrip(b'\r\n'): raise PatchError('one complete line required')
    changed=_replace_once(reference,old_line,new_line)
    return {'version':VERSION,'category':category,'seed':int(seed),'target':target,'old_line':old_line.decode('utf-8'),'new_line':new_line.decode('utf-8'),'reference_sha256':sha(reference),'faulty_sha256':sha(changed)}

def make_deletion(reference:bytes, line:bytes, *, seed:int, target:str)->dict:
    """Delete a line outright, anchored on its neighbour so the reversal stays unique.

    old side = the neighbour plus the doomed line; new side = the neighbour alone. Reversing
    searches for the neighbour, which is a device card and therefore unique, and puts the line
    back. The faulty file simply does not contain the device - no comment, no blank, no tell.
    The line above is preferred; the first line of a file anchors on the line below instead.
    """
    if not line.endswith(b'\n') or b'\n' in line.rstrip(b'\n'):
        raise PatchError('deletion takes exactly one complete line')
    if reference.count(line)!=1: raise PatchError('line to delete is not unique')
    i=reference.index(line)
    if i>0:
        j=reference.rfind(b'\n',0,i-1)+1 if reference.rfind(b'\n',0,i-1)>=0 else 0
        prev=reference[j:i]
        if prev.strip():
            return make_patch(reference,prev+line,prev,category='structural',seed=seed,
                              target=target,block=True)
    k=i+len(line)
    nxt_end=reference.find(b'\n',k)
    if nxt_end<0: raise PatchError('no neighbour to anchor the deletion on')
    nxt=reference[k:nxt_end+1]
    if not nxt.strip(): raise PatchError('no non-blank neighbour to anchor the deletion on')
    return make_patch(reference,line+nxt,nxt,category='structural',seed=seed,target=target,block=True)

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

# --- combined (multi-) faults -------------------------------------------------------------
# A combined fault is an ORDERED chain of single patches on the same file. It stays reversible
# because each link is hash-checked: forward applies in order, reverse applies the inverses in
# the opposite order, and the final hash must equal the original.
def make_chain(parts:list, *, category:str='combined', target:str='')->dict:
    if len(parts)<2: raise PatchError('a combined fault needs at least two parts')
    for a,b in zip(parts,parts[1:]):
        if a['faulty_sha256']!=b['reference_sha256']:
            raise PatchError('chain parts do not line up: part N output must be part N+1 input')
    return {'version':VERSION,'category':category,'kind':'chain',
            'seed':parts[0].get('seed'),'target':target or ' + '.join(p['target'] for p in parts),
            'parts':parts,'n_faults':len(parts),
            'reference_sha256':parts[0]['reference_sha256'],
            'faulty_sha256':parts[-1]['faulty_sha256']}

def apply_any(data:bytes, patch:dict, *, reverse:bool=False)->bytes:
    """Apply a single patch or a chain. Use this instead of apply() wherever an instance's
    stored patch may be either kind."""
    if patch.get('kind')!='chain': return apply(data,patch,reverse=reverse)
    parts=patch['parts'][::-1] if reverse else patch['parts']
    out=data
    for p in parts: out=apply(out,p,reverse=reverse)
    want=patch['reference_sha256'] if reverse else patch['faulty_sha256']
    if sha(out)!=want: raise PatchError('chain output hash mismatch')
    return out
