#!/usr/bin/env python3
"""Does the netlist we hand the agent give away which line we changed?

Run:  python3 audit/tell_check.py

This is about TELLS, not secrets. task_builder._leak_check already blocks the actual answer -
the pre-fault line, the reference files, the hidden limits. This asks a different question: can
a reader spot the faulty line because the TEXT looks wrong, without doing any electrical
reasoning? If so, the instance measures proofreading rather than debugging.

Two detector bugs were fixed while writing this, and both had inflated the result. Whitespace
splitting does not find numbers: `w=8` and `param_x=133.15` are single tokens, so the set of
styles "already in the file" came out empty and every new value looked unusual. And numbers the
edit never touched were being flagged - a model-name swap leaves `w=1.41` alone, so `1.41` is
not a tell. Both are fixed; extract numbers from both sides with the same regex.

For every retained instance, old and new, compare the edited line against (a) the line it
replaced and (b) its sibling lines in the same file. A fault should be findable only by
electrical reasoning, never because the text looks different.

Seven tells, in rough order of how badly they would compromise an instance:
  COMMENT     the edit added or changed a comment - it names the fault outright
  WORDS       the edit introduced a suspicious word (removed, fault, broken, fixme, ...)
  SPACING     the edit normalised whitespace, so the line's spacing differs from its siblings
  NUMSTYLE    the new number is written in a style no other number in the file uses
  TRAILING    the edit changed trailing whitespace or the line ending
  CASE        the edit changed the case of a token it was not supposed to touch
  NODENAME    the edit put a PDK model name in a node position, so the net is named after a
              model - electrically a sound open, but it marks the edited line to any reader
"""
import json,glob,re,collections,sys
from pathlib import Path
ROOT=Path('/home/saunak/Coursework/EECE7398/circuit-debugging-project')
S4=ROOT/'dataset-build/stage4-faults'
SUSPECT=re.compile(r'(?i)\b(removed?|delet|fault|broken|bug|inject|fixme|todo|xxx|hack|was|orig|old|before)\b')
MODELISH=re.compile(r'sky130_fd_pr__|SimpleTwoStage|_01v8')

def node_positions(line):
    """Tokens of a device card that sit in a NODE position, for any card kind."""
    t=line.strip().split()
    if not t: return []
    k=t[0][0].upper()
    if k=='X':
        body=t[1:]
        cut=next((i for i,x in enumerate(body) if '=' in x),len(body))
        return body[:max(0,cut-1)]
    if k in 'RCLVI': return t[1:3]
    return []

def walk(p):
    if 'parts' in p:
        for q in p['parts']: yield from walk(q)
    else: yield p

def spacing_sig(line):
    """The run-lengths of whitespace between tokens - the line's visual fingerprint."""
    return tuple(len(w) for w in re.findall(r'\s+',line.rstrip('\n')))

SUFFIX=r'(?:meg|mil|[tgkmunpfa])?'          # SPICE engineering suffixes, case-insensitive
NUMRE=re.compile(rf'(?i)(?<![\w.])([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?){SUFFIX}(?![\w.])')

def numstyle(tok):
    """The writing style of one numeric literal, ignoring any unit suffix.

    The suffix has to be stripped rather than excluded: a deck of integer-with-suffix values
    (3Meg, 1u) would otherwise hide a decimal introduced among them, because the old lookahead
    refused to match any suffixed number at all."""
    m=re.fullmatch(rf'(?i)([-+]?[\d.eE+-]*?){SUFFIX}',tok)
    core=m.group(1) if m and m.group(1) else tok
    if re.fullmatch(r'[-+]?\d+',core): return 'int'
    m=re.fullmatch(r'[-+]?\d*\.(\d+)',core)
    if m: return f'dec{len(m.group(1))}'
    if re.fullmatch(r'[-+]?\d*\.?\d+[eE][-+]?\d+',core): return 'sci'
    return None

def check(cid,inst,fname,patch,ref_text):
    tells=[]
    old,new=patch['old_line'],patch['new_line']
    # 1. comments
    if new.lstrip().startswith('*') and not old.lstrip().startswith('*'):
        tells.append(('COMMENT',f'the device line became a comment: {new.strip()[:60]!r}'))
    elif '*' in new and '*' not in old:
        tells.append(('COMMENT',f'a comment appeared: {new.strip()[:60]!r}'))
    # 2. suspicious words introduced
    addl=set(re.findall(r'\S+',new))-set(re.findall(r'\S+',old))
    for w in addl:
        if SUSPECT.search(w): tells.append(('WORDS',f'new token {w!r} reads as an annotation'))
    # 3. spacing, against the file's other device lines
    if not new.lstrip().startswith('*'):
        so,sn=spacing_sig(old),spacing_sig(new)
        # no token-count gate: an edit that also changes the token count can still reformat the
        # line, and that reformatting is exactly as much of a tell.
        if so!=sn and len(old.split())==len(new.split()):
            tells.append(('SPACING',f'whitespace changed {so}->{sn}'))
        elif so!=sn:
            import itertools as _it
            runs=lambda t:[len(g) for ch,g in ((c,list(g)) for c,g in _it.groupby(t)) if ch==' ']
            if sorted(set(runs(old.rstrip())))!=sorted(set(runs(new.rstrip()))):
                tells.append(('SPACING','the edit changed the line\'s spacing pattern'))
        sibs=[l for l in ref_text.splitlines() if l.strip() and not l.lstrip().startswith(('*','.','+')) and l!=old.rstrip('\n')]
        if sibs:
            common=collections.Counter(spacing_sig(l) for l in sibs).most_common(1)[0][0]
            if spacing_sig(new)!=common and spacing_sig(old)==common:
                tells.append(('SPACING',"the edited line's spacing no longer matches its siblings"))
    # 4. numeric style, against every other number in the file
    on=[t for t in NUMRE.findall(old) if numstyle(t)]; nn=[t for t in NUMRE.findall(new) if numstyle(t)]
    if len(on)==len(nn):
        for a,b in zip(on,nn):
            if a!=b and numstyle(a)!=numstyle(b):
                tells.append(('NUMSTYLE',f'{a} -> {b}: style {numstyle(a)} -> {numstyle(b)}'))
    # only numbers the edit actually INTRODUCED can be a tell; untouched ones were always there
    oldnums=set(NUMRE.findall(old))
    others={numstyle(t) for t in NUMRE.findall(ref_text) if numstyle(t)}
    for m in NUMRE.finditer(new):
        tok=m.group(1)
        if tok in oldnums: continue
        st=numstyle(tok)
        if st is None: continue
        if st not in others:
            tells.append(('NUMSTYLE',f'{tok!r} is in a style no other number in the file uses'))
            break
    # 5. trailing whitespace / line ending
    tw=lambda t:t.rstrip('\n')[len(t.rstrip('\n').rstrip()):]
    if tw(old)!=tw(new):
        tells.append(('TRAILING',f'trailing whitespace changed {tw(old)!r} -> {tw(new)!r}'))
    # 6. case
    ot,nt=old.split(),new.split()
    if len(ot)==len(nt):
        for a,b in zip(ot,nt):
            if a!=b and a.lower()==b.lower():
                tells.append(('CASE',f'token case changed {a!r} -> {b!r} with no other difference'))
                break
    elif old.lower()==new.lower() and old!=new:
        tells.append(('CASE','only the letter case changed'))
    # 7. a net named after a device model. fault_ops.nets() once took a fixed [1:5] slice of
    # every X card, which on a 3-terminal resistor cell is the MODEL NAME, so model names
    # entered the pool of legal rewire targets.
    for tok in node_positions(new):
        if tok not in set(node_positions(old)) and MODELISH.search(tok):
            tells.append(('NODENAME',f'{tok!r} is a device model used as a net name'))
    return tells

def main():
    files=sorted(glob.glob(str(S4/'instances/*/*instances.json')))+ \
          sorted(glob.glob(str(S4/'instances/*/expanded-*.json')))
    seen=set(); counts=collections.Counter(); examples=collections.defaultdict(list)
    n_inst=0; n_edit=0; dirty=set()
    refs={}
    for f in files:
        if f in seen: continue
        seen.add(f)
        j=json.loads(Path(f).read_text()); cid=j['circuit_id']; cohort=Path(f).name
        if cid not in refs:
            refs[cid]=((S4/'references'/cid/'dut.spice').read_text(),
                       (S4/'references'/cid/'params.cir').read_text())
        for i in j['instances']:
            if i.get('status')!='retained': continue
            n_inst+=1
            for p in walk(i['patch']):
                n_edit+=1
                fname=i.get('target_file','dut.spice')
                ref=refs[cid][1] if fname=='params.cir' else refs[cid][0]
                for kind,msg in check(cid,i,fname,p,ref):
                    counts[(cohort.replace('-instances.json','').replace('instances.json','frozen'),kind)]+=1
                    dirty.add((cid,cohort,i['name']))
                    if len(examples[kind])<4: examples[kind].append(f'{cid}/{cohort} {i["name"]}: {msg}')
    print(f'checked {n_inst} retained instances, {n_edit} edits\n')
    if not counts: print('no tells found'); return
    print(f'{"cohort":22s} {"tell":9s} count')
    for (coh,kind),v in sorted(counts.items(),key=lambda x:-x[1]):
        print(f'  {coh:20s} {kind:9s} {v:5d}')
    print(f'\ninstances with at least one tell: {len(dirty)} of {n_inst}\n')
    for k,ex in examples.items():
        print(f'-- {k}')
        for e in ex: print(f'     {e}')
if __name__=='__main__': main()
