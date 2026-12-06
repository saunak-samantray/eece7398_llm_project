#!/usr/bin/env python3
"""DUT-scoped fault operators for the three proposal categories, built on the tested
reversible patch primitive in dataset-pipeline/patches.py (reused, not reimplemented).

Every operator returns a patch for ONE file, either dut.spice or params.cir. Testbenches,
supplies, stimuli, loads, models, the .control block and the grader are never touched:
operators refuse any line that is not a device card inside the DUT .subckt.
"""
import re,sys,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from patches import make_patch, make_deletion, apply, sha, PatchError
# match_format/render live in patches.py so scale_device_parameter can use them too;
# re-exported here because every call site in this file and its callers says F.render.
from patches import match_format, render

TERMS=['drain','gate','source','bulk']

def device_lines(dut:str):
    """Device cards inside the .subckt (never .subckt/.ends/comments/continuations)."""
    out=[]
    for ln in dut.splitlines(keepends=True):
        s=ln.strip()
        if not s or s.startswith('*') or s.startswith('+'): continue
        if s.lower().startswith('.subckt') or s.lower().startswith('.ends'): continue
        if re.match(r'^[Xx]\w+\s',ln): out.append(ln)
    return out
def ports(dut:str):
    m=re.search(r'(?im)^\.subckt\s+\S+\s+(.*)$',dut); return m.group(1).split()
def node_tokens(line:str):
    """The tokens of one X card that sit in a NODE position.

    Everything between the instance name and the model/subckt name. The model name is the last
    bare token before the first key=value token, or the final token when the card carries no
    parameters. Taking a fixed slice [1:5] instead was wrong in both directions: on a 3-terminal
    resistor cell (`XR0 sR r1 0 sky130_fd_pr__res_high_po_1p41 w=...`) it swept the MODEL NAME in
    as if it were a net, and on a 6-port opamp cell it dropped the last two real ports. A model
    name admitted as a net is how `Rkick vdd sky130_fd_pr__res_high_po_1p41 3Meg` was generated -
    electrically a valid open, but a node named after a PDK model tells any reader which line was
    edited."""
    t=line.split()
    if len(t)<3: return []
    body=t[1:]
    cut=next((i for i,tok in enumerate(body) if '=' in tok),len(body))
    return body[:max(0,cut-1)]     # drop the model/subckt name that sits just before the params

def nets(dut:str):
    s=set()
    for ln in device_lines(dut): s.update(node_tokens(ln))
    return sorted(s)
def _tokens(line:str):
    return line.split()

def op_parameter(params:str,param_name:str,factor:float,seed:int):
    """Parameter fault: scale one .param literal in params.cir."""
    # [ \t]*$ not \s*$: \s* is greedy across newlines, so the match ran past this line's own
    # newline and `$` landed on the following BLANK line. old_line then spanned two lines while
    # new_line spanned one, and applying the patch silently deleted the blank separator - a
    # spacing tell. It also made the LAST .param in a file unmatchable.
    pat=re.compile(rf'(?im)^(\.param\s+{re.escape(param_name)}\s*=\s*)([-+]?[\d.]+(?:[eE][-+]?\d+)?)[ \t]*$')
    ms=[m for m in pat.finditer(params)]
    if len(ms)!=1: raise PatchError(f'{param_name}: not a unique numeric .param')
    m=ms[0]; old=params[m.start():m.end()]+'\n'
    val=float(m.group(2))*factor
    if not (0<val<float('inf')): raise PatchError('invalid scaled value')
    new=f'{m.group(1)}{render(m.group(2),val)}\n'
    return make_patch(params.encode(),old.encode(),new.encode(),category='parameter',seed=seed,
                      target=f'{param_name} x{factor}')

def op_pin_swap(dut:str,instance:str,i:int,j:int,seed:int):
    """Connectivity fault: swap two terminals of one DUT device."""
    line=_find(dut,instance); t=_tokens(line)
    slots=node_tokens(line)
    if max(i,j)>=len(slots):
        raise PatchError(f'card has {len(slots)} nodes; cannot swap terminals {i} and {j}')
    if t[1+i]==t[1+j]: raise PatchError('terminals already identical - no electrical change')
    n=t[:]; n[1+i],n[1+j]=n[1+j],n[1+i]
    return make_patch(dut.encode(),line.encode(),(' '.join(n)+'\n').encode(),category='connectivity',
                      seed=seed,target=f'{instance}:{TERMS[i]}<->{TERMS[j]}')

def op_rewire(dut:str,instance:str,i:int,new_net:str,seed:int):
    """Connectivity fault: point one terminal at a different existing DUT net."""
    line=_find(dut,instance); t=_tokens(line)
    slots=node_tokens(line)
    if i>=len(slots): raise PatchError(f'card has {len(slots)} nodes; cannot rewire terminal {i}')
    if t[1+i]==new_net: raise PatchError('terminal already on that net')
    if new_net not in nets(dut): raise PatchError('target net not in DUT')
    n=t[:]; n[1+i]=new_net
    return make_patch(dut.encode(),line.encode(),(' '.join(n)+'\n').encode(),category='connectivity',
                      seed=seed,target=f'{instance}:{TERMS[i]}->{new_net}')

def op_remove(dut:str,instance:str,seed:int):
    """Structural fault: delete a device outright.

    This used to leave `* removed XM3` in the netlist, because reversing a deletion needs a
    unique anchor to insert back at and an empty string is not one. The marker named the fault
    outright - an agent could repair it without any electrical reasoning. make_deletion anchors
    on the neighbouring line instead, so the faulty netlist simply does not contain the device.
    """
    line=_find(dut,instance)
    return make_deletion(dut.encode(),line.encode(),seed=seed,target=f'{instance}:removed')

def op_swap_type(dut:str,instance:str,seed:int):
    """Structural fault: replace the device model with its complementary type."""
    line=_find(dut,instance)
    if 'nfet_01v8_lvt' in line: new=line.replace('nfet_01v8_lvt','pfet_01v8_lvt',1); lab='nfet->pfet'
    elif 'pfet_01v8_lvt' in line: new=line.replace('pfet_01v8_lvt','nfet_01v8_lvt',1); lab='pfet->nfet'
    else: raise PatchError('no complementary model on this line')
    return make_patch(dut.encode(),line.encode(),new.encode(),category='structural',seed=seed,
                      target=f'{instance}:{lab}')

def _find(dut:str,instance:str):
    c=[l for l in device_lines(dut) if l.split()[0].lower()==instance.lower()]
    if len(c)!=1: raise PatchError(f'{instance}: not a unique DUT device card')
    return c[0]

# ---- matched-pair handling (LOADBench shares sizing via .param aliases) ----
def param_map(params:str):
    """name -> literal float, or name -> alias target."""
    lit,ali={},{}
    for m in re.finditer(r'(?im)^\.param\s+(\w+)\s*=\s*(\S+)\s*$',params):
        k,v=m.group(1),m.group(2)
        try: lit[k]=float(v)
        except ValueError: ali[k]=v
    return lit,ali
def resolve(params:str,name:str,_d=0):
    """Follow an alias chain to the literal master that actually holds the value."""
    lit,ali=param_map(params)
    if name in lit: return name
    if name in ali and _d<10: return resolve(params,ali[name],_d+1)
    raise PatchError(f'{name}: unresolved parameter')
def affected_by(params:str,master:str):
    """Every parameter (hence device) that resolves to this master literal."""
    lit,ali=param_map(params)
    return sorted([master]+[k for k in ali if _safe_resolve(params,k)==master])
def _safe_resolve(params,k):
    try: return resolve(params,k)
    except PatchError: return None
def op_break_match(params:str,alias_param:str,factor:float,seed:int):
    """Parameter fault: break a matched pair by replacing an alias with a differing literal.
    Models a real mismatch bug (e.g. one input device sized differently from its twin)."""
    lit,ali=param_map(params)
    if alias_param not in ali: raise PatchError(f'{alias_param} is not an alias')
    master=resolve(params,alias_param); val=lit[master]*factor
    if not (0<val<float('inf')): raise PatchError('invalid value')
    old=f'.param {alias_param}={ali[alias_param]}\n'
    if params.count(old)!=1: raise PatchError('alias line not unique')
    # the replaced line is an alias, so there is no numeric original to copy: match the MASTER's
    # literal style instead, or the new literal stands out as obviously hand-written
    mm=re.search(rf'(?im)^\.param\s+{re.escape(master)}\s*=\s*(\S+)\s*$',params)
    new=f'.param {alias_param}={render(mm.group(1) if mm else "0.0",val)}\n'
    return make_patch(params.encode(),old.encode(),new.encode(),category='parameter',seed=seed,
                      target=f'{alias_param} unmatched from {master} (x{factor})')

def op_param_inline(params:str,param_name:str,factor:float,seed:int):
    """Parameter fault for continuation-block sizing (`+ NAME=VAL NAME2=VAL2`), as fan_smc uses.

    Rewrites exactly one NAME=VALUE on one continuation line, preserving the rest of the line and
    the original numeric style."""
    pat=re.compile(rf'(?<![\w.]){re.escape(param_name)}\s*=\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)(?![\w.])')
    hits=[(i,ln,m) for i,ln in enumerate(params.splitlines(keepends=True))
          for m in [pat.search(ln)] if m]
    if len(hits)!=1: raise PatchError(f'{param_name}: not a unique numeric assignment')
    i,ln,m=hits[0]
    val=float(m.group(1))*factor
    if not (0<val<float('inf')): raise PatchError('invalid scaled value')
    new_ln=ln[:m.start(1)]+render(m.group(1),val)+ln[m.end(1):]
    return make_patch(params.encode(),ln.encode(),new_ln.encode(),category='parameter',seed=seed,
                      target=f'{param_name} x{factor}')
def inline_params(params:str):
    """Every NAME=VALUE in a continuation-block sizing file."""
    return sorted(set(re.findall(r'(?<![\w.])([A-Za-z]\w*)\s*=\s*[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?',params)))

# ---- passive elements (R/C/L), which carry a filter's whole transfer function ----
def passive_lines(dut:str):
    """R/C/L cards inside the DUT, e.g. `R1a in s1a 10000.0` or `C1f s1a o1 1.72e-11`."""
    out=[]
    for ln in dut.splitlines(keepends=True):
        s=ln.strip()
        if not s or s.startswith(('*','+','.')): continue
        if re.match(r'^[RrCcLl]\w+\s+\S+\s+\S+\s+\S+',ln): out.append(ln)
    return out
def _find_passive(dut:str,name:str):
    c=[l for l in passive_lines(dut) if l.split()[0].lower()==name.lower()]
    if len(c)!=1: raise PatchError(f'{name}: not a unique passive card')
    return c[0]
def op_scale_passive(dut:str,name:str,factor:float,seed:int):
    """Parameter fault on a passive: scale its value, keeping the file's numeric style."""
    line=_find_passive(dut,name); t=line.split()
    m=re.fullmatch(r'([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)',t[3])
    if not m: raise PatchError(f'{name}: value is not a bare numeric literal')
    val=float(m.group(1))*factor
    new=line.replace(t[3],render(t[3],val),1)
    return make_patch(dut.encode(),line.encode(),new.encode(),category='parameter',seed=seed,
                      target=f'{name} value x{factor}')
def op_remove_passive(dut:str,name:str,seed:int):
    """Structural fault: delete a passive outright, anchored on its neighbour (see op_remove)."""
    line=_find_passive(dut,name)
    return make_deletion(dut.encode(),line.encode(),seed=seed,target=f'{name}:removed')
def op_rewire_passive(dut:str,name:str,term:int,new_net:str,seed:int):
    """Connectivity fault: move one terminal of a passive to another existing DUT net."""
    line=_find_passive(dut,name); t=line.split()
    if t[1+term]==new_net: raise PatchError('terminal already on that net')
    n=t[:]; n[1+term]=new_net
    return make_patch(dut.encode(),line.encode(),(' '.join(n)+'\n').encode(),category='connectivity',
                      seed=seed,target=f'{name}:terminal{term}->{new_net}')

def remake(text:str,patch:dict)->dict:
    """Rebuild an existing single patch against a DIFFERENT base text.

    Used to chain combined faults: part 2 was originally generated against the pristine
    reference, but in a chain it must apply to the netlist part 1 already changed. The edit
    itself is unchanged; only the hashes are recomputed. Raises PatchError if the line part 2
    targets no longer exists uniquely, which is exactly when the two faults overlap."""
    if patch.get('kind')=='chain': raise PatchError('cannot rechain a chain')
    blk='\n' in patch['old_line'].rstrip('\n') or '\n' in patch['new_line'].rstrip('\n')
    return make_patch(text.encode(),patch['old_line'].encode(),patch['new_line'].encode(),
                      category=patch['category'],seed=patch.get('seed',0),target=patch['target'],
                      block=blk)

# ===================================================================================
# Operators added 5 December 2026, from audit/FAULT-TAXONOMY-2026-12-05.md.
# Each one fills a part of the fault space the first five could not reach.
# ===================================================================================

MODEL_TOKEN=re.compile(r'sky130_fd_pr__\w+')

def _model_of(line:str):
    """The PDK model token on a device card, or None."""
    m=MODEL_TOKEN.search(line)
    return m.group(0) if m else None

def _swap_model(line:str,old:str,new:str):
    """Replace a whole model token, never a prefix of a longer one."""
    pat=re.compile(rf'(?<![\w]){re.escape(old)}(?![\w])')
    if len(pat.findall(line))!=1: raise PatchError(f'{old}: not a unique whole token on this line')
    return pat.sub(new,line,count=1)

# ---- 1. hierarchy: subcircuit port order -------------------------------------------
# Subcircuit terminals bind by POSITION, not by name. Transposing two of them leaves a line
# that parses, simulates, and references only real nets - so it cannot be seen by reading the
# line. Finding it needs a cross-reference to the definition, or a comparison against a sibling
# call. No other operator in this set requires that step.

def subckt_defs(dut:str):
    """subcircuit name (lowercased) -> (header line, port list)."""
    out={}
    for ln in dut.splitlines(keepends=True):
        m=re.match(r'(?i)^\.subckt\s+(\S+)\s+(.*?)\s*$',ln)
        if m and m.group(2).split(): out[m.group(1).lower()]=(ln,m.group(2).split())
    return out

def subckt_calls(dut:str):
    """Instance lines whose last token names a subcircuit defined in this same file."""
    defs=subckt_defs(dut)
    return [ln for ln in device_lines(dut)
            if len(ln.split())>2 and ln.split()[-1].lower() in defs]

def op_port_order(dut:str,target:str,i:int,j:int,seed:int):
    """Connectivity fault: transpose two positional terminals at a hierarchy boundary.

    `target` is either a subcircuit name (its .subckt header is edited, so every caller binds
    differently) or an instance name (that one call is edited, leaving any sibling calls right).
    """
    defs=subckt_defs(dut)
    key=target.lower()
    if key in defs:
        line,slots=defs[key]; base=2; what='header'
    else:
        c=[l for l in subckt_calls(dut) if l.split()[0].lower()==key]
        if len(c)!=1: raise PatchError(f'{target}: not a unique subcircuit header or call')
        line=c[0]; t=line.split(); slots=t[1:-1]; base=1; what='call'
    if not (0<=i<len(slots) and 0<=j<len(slots) and i!=j):
        raise PatchError(f'port indices {i},{j} out of range for {len(slots)} terminals')
    if slots[i]==slots[j]: raise PatchError('those two terminals already carry the same net')
    t=line.split(); n=t[:]
    n[base+i],n[base+j]=n[base+j],n[base+i]
    return make_patch(dut.encode(),line.encode(),(' '.join(n)+'\n').encode(),
                      category='connectivity',seed=seed,
                      target=f'{target}:{what} ports {i}<->{j} ({slots[i]}/{slots[j]})')

# ---- 2. reversed current mirror ----------------------------------------------------
# A mirror's reference device is diode-connected: drain tied to gate. Diode-connecting the
# OUTPUT device instead is the classic reversed-mirror error. op_pin_swap structurally cannot
# produce it - it refuses a device whose two terminals are already identical - so every
# diode-connected device in these circuits was out of reach.

def diode_connected(dut:str):
    """Instance names whose drain and gate are the same net."""
    out=[]
    for ln in device_lines(dut):
        t=ln.split()
        if len(t)>=6 and _model_of(ln) and t[1]==t[2]: out.append(t[0])
    return out

def op_mirror_reverse(dut:str,instance:str,seed:int):
    """Connectivity fault: tie a device's gate to its own drain, making it a second diode."""
    line=_find(dut,instance); t=_tokens(line)
    if len(t)<6 or not _model_of(line): raise PatchError('not a 4-terminal device card')
    if t[1]==t[2]: raise PatchError('already diode-connected')
    n=t[:]; was=n[2]; n[2]=n[1]
    return make_patch(dut.encode(),line.encode(),(' '.join(n)+'\n').encode(),
                      category='connectivity',seed=seed,
                      target=f'{instance}:gate {was}->own drain {t[1]} (diode-connected)')

def op_mirror_release(dut:str,instance:str,new_net:str,seed:int):
    """Connectivity fault: break a reference device's diode tie by moving its gate away."""
    line=_find(dut,instance); t=_tokens(line)
    if len(t)<6 or not _model_of(line): raise PatchError('not a 4-terminal device card')
    if t[1]!=t[2]: raise PatchError('not diode-connected, nothing to release')
    if new_net==t[2]: raise PatchError('gate already on that net')
    if new_net not in nets(dut): raise PatchError('target net not in DUT')
    n=t[:]; n[2]=new_net
    return make_patch(dut.encode(),line.encode(),(' '.join(n)+'\n').encode(),
                      category='connectivity',seed=seed,
                      target=f'{instance}:diode tie broken, gate->{new_net}')

# ---- 3. wrong threshold flavour ----------------------------------------------------
# Right polarity, right geometry, wrong device from the library. The agent cannot resolve it by
# arithmetic on W/L - it has to reason about what the model library contains.

FLAVOURS={
    'sky130_fd_pr__nfet_01v8'    :['sky130_fd_pr__nfet_01v8_lvt'],
    'sky130_fd_pr__nfet_01v8_lvt':['sky130_fd_pr__nfet_01v8'],
    'sky130_fd_pr__pfet_01v8'    :['sky130_fd_pr__pfet_01v8_lvt','sky130_fd_pr__pfet_01v8_hvt'],
    'sky130_fd_pr__pfet_01v8_lvt':['sky130_fd_pr__pfet_01v8','sky130_fd_pr__pfet_01v8_hvt'],
    'sky130_fd_pr__pfet_01v8_hvt':['sky130_fd_pr__pfet_01v8','sky130_fd_pr__pfet_01v8_lvt'],
}

def op_model_flavour(dut:str,instance:str,to_model:str,seed:int):
    """Structural fault: change a transistor's threshold flavour, polarity unchanged."""
    line=_find(dut,instance); cur=_model_of(line)
    if cur not in FLAVOURS: raise PatchError(f'{cur}: no flavour family')
    if to_model not in FLAVOURS[cur]: raise PatchError(f'{to_model} is not a flavour of {cur}')
    new=_swap_model(line,cur,to_model)
    return make_patch(dut.encode(),line.encode(),new.encode(),category='structural',seed=seed,
                      target=f'{instance}:{cur.split("__")[1]}->{to_model.split("__")[1]}')

# ---- 4. wrong passive family -------------------------------------------------------
# Same footprint, same drawn width, different material - so a different sheet resistance.

FAMILIES={'res_high_po':'res_xhigh_po','res_xhigh_po':'res_high_po'}

def op_device_family(dut:str,instance:str,seed:int):
    """Structural fault: swap a passive's model family, keeping its footprint suffix."""
    line=_find(dut,instance); cur=_model_of(line)
    if not cur: raise PatchError('no PDK model on this line')
    body=cur.split('__',1)[1]
    for a,b in FAMILIES.items():
        if body.startswith(a+'_') or body==a:
            new_model=cur.replace(a,b,1)
            new=_swap_model(line,cur,new_model)
            return make_patch(dut.encode(),line.encode(),new.encode(),category='structural',
                              seed=seed,target=f'{instance}:{a}->{b}')
    raise PatchError(f'{cur}: no sibling family')

# ---- 5. n/p swap, for any flavour --------------------------------------------------
# The original op_swap_type hard-coded the two low-threshold model names, so it could not fire
# on the three circuits that use the standard-threshold library.

def op_swap_polarity(dut:str,instance:str,seed:int):
    """Structural fault: replace the model with its complementary type, flavour preserved."""
    line=_find(dut,instance); cur=_model_of(line)
    if not cur: raise PatchError('no PDK model on this line')
    if '__nfet' in cur:   new_model=cur.replace('__nfet','__pfet',1); lab='nfet->pfet'
    elif '__pfet' in cur: new_model=cur.replace('__pfet','__nfet',1); lab='pfet->nfet'
    else: raise PatchError('not a MOS model')
    if new_model not in FLAVOURS: raise PatchError(f'{new_model} is not a known model')
    new=_swap_model(line,cur,new_model)
    return make_patch(dut.encode(),line.encode(),new.encode(),category='structural',seed=seed,
                      target=f'{instance}:{lab}')

# ---- 6. named value shapes ---------------------------------------------------------
# Three different human mistakes currently share one bucket. A decade slip announces itself; a
# transposed digit does not, and can only be caught by comparison against an invariant.

def value_shapes(original:str):
    """[(label, factor)] for the ways a human mis-types THIS particular number.

    A decade slip announces itself. A transposed digit does not: the only reading-level handle
    on it is that the value no longer matches an invariant it ought to satisfy."""
    try: v=float(original)
    except ValueError: return []
    if v<=0: return []
    out=[('decade_up',10.0),('decade_down',0.1)]
    m=re.fullmatch(r'([^eE]+)([eE].*)?',original)
    mant,exp=m.group(1),(m.group(2) or '')
    pos=[i for i,ch in enumerate(mant) if ch.isdigit()]
    seen={original}
    for k in range(len(pos)-1):
        a,b=pos[k],pos[k+1]
        if mant[a]==mant[b]: continue
        cand=list(mant); cand[a],cand[b]=cand[b],cand[a]; cand=''.join(cand)+exp
        if cand in seen: continue
        seen.add(cand)
        try: nv=float(cand)
        except ValueError: continue
        if nv>0: out.append((f'transpose_{k}',nv/v))
    return out
