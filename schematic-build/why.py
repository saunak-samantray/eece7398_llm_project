#!/usr/bin/env python3
"""Compose the per-fault explanation from parts that are each checkable.

Three ingredients, none of them written for a single instance:

  * the device's ROLE in its circuit (roles.py, hand-written, checked against the netlist)
  * the KIND of edit, taken from diffing the faulty netlist against the reference
  * the MEASURED outcome, read from the frozen instance record

The sentence that joins them is a general statement about that role under that kind of
edit, so it is true of every instance that combines the two. What is specific to an
instance is only the measurement, and that was not written by anyone.
"""
import roles as R

FRAME = {
 'removed': "The device is gone from the netlist entirely, so ",
 'type':    "The device keeps its name, its connections and its size, but it is now the "
            "opposite polarity, so it no longer conducts the way the circuit needs it to: ",
 'swap':    "Two of its terminals have changed places: the device is still present and still "
            "touching the same nets, but the one that was carrying current is now setting the "
            "gate voltage, or the reverse. In effect ",
 'rewire':  "One terminal has been moved onto a different net, so ",
 'bulk':    "Only the body terminal moved. Nothing in the signal path is disconnected, which "
            "is what makes this one hard to spot by reading the netlist: the device still "
            "conducts, but its threshold now follows whatever that net does, and if the net "
            "sits at the wrong potential the body junction can forward-bias. The effect is a "
            "shift rather than a break -- ",
 'param':   "No connection changed; only a number did. ",
}

GAPS = set()                      # (circuit, device, scope) with no written role
STRICT = '--strict' in __import__('sys').argv

def gap_report():
    """Lines summarising every device whose explanation is missing, or [] when none."""
    if not GAPS: return []
    by = {}
    for cid, dev, scope in sorted(GAPS): by.setdefault(cid, []).append(dev)
    L = [f'{len(GAPS)} device(s) have no written role, so their paragraph was left out:']
    for cid in sorted(by): L.append(f'    {cid}: {", ".join(sorted(set(by[cid])))}')
    L.append('Add them to schematic-build/roles.py, or run with --strict to refuse the build.')
    return L

def _kind(m):
    k=m['kind']
    if k=='rewire' and m.get('bulk_only'): return 'bulk'
    return k

def sentence(cid,dev,mark,scope='top'):
    r=R.role(cid,dev,scope)
    if r is None:
        # One undescribed device used to kill the whole 692-page build. That bar was set
        # when the dataset was 84 faults on devices all of which had been described; the
        # later cohorts reach devices nobody has written up yet, and any NEW fault on a new
        # device re-arms it. So record the gap and leave this device's paragraph out - the
        # page still says what changed and what it measured, it just does not explain this
        # one device. GAPS is reported at the end of the build, and --strict restores the
        # old refusal for when the bar should be enforced.
        GAPS.add((cid, dev, scope))
        if STRICT:
            raise KeyError(f'{cid}: no role recorded for {dev} (scope {scope}) -- '
                           f'add it to roles.py before this page can be written')
        return None
    cls,phrase,_=r
    k=_kind(mark)
    tail = R.SHIFT[cls] if k in ('param','bulk') else R.LOSS[cls]
    note=mark.get('note')
    extra=f" The edit itself: {note}." if note and k in ('param','type','swap','rewire','bulk') else ''
    frame=FRAME[k]
    if frame.rstrip().endswith('.'): tail=tail[0].upper()+tail[1:]
    dang=mark.get('dangling') or []
    if dang:
        tail+=(' On top of that, the net it now sits on, '+
               ', '.join('`'+x+'`' for x in dang)+
               ', is touched by no other device in the faulty netlist — in SPICE that is a new '
               'node with nothing else on it, so the terminal is left dangling.')
    return f"**`{dev}`** is {phrase}.{extra} {frame}{tail}"

def measured(inst,vis):
    """What this instance actually measured. Read from the record, never composed."""
    met=inst.get('metrics_nominal') or {}
    got=[]; none=[]
    for k in inst['failing_specs']:
        v=met.get(k); s=vis.get(k,{})
        if not isinstance(v,(int,float)): none.append(k); continue
        op=s.get('op')
        if op=='>':   want=f"needs to be above {s['limit']:.6g}"
        elif op=='<': want=f"needs to be below {s['limit']:.6g}"
        elif op=='between': want=f"has to land between {s['lo']:.6g} and {s['hi']:.6g}"
        else: want='is out of band'
        got.append(f"`{k}` came out {v:.6g} where it {want}")
    bits=[]
    if got: bits.append('; '.join(got)+'.')
    if none:
        names=', '.join('`'+k+'`' for k in none)
        bits.append(('It also produced no number at all for '+names if got else
                     'The faulty circuit produced no number at all for '+names)+
                    ' — the measurement the evaluator makes does not exist on this circuit any '
                    'more, which is a harder failure than being out of band.')
    g=inst.get('grid') or {}
    if g.get('conditions_total'):
        n,t=g['conditions_failing'],g['conditions_total']
        bits.append(f"It fails at **all {t}** supply/temperature points." if n==t else
                    f"It fails at **{n} of the {t}** supply/temperature points, so a check at the "
                    f"nominal point alone would sometimes be measuring a circuit that passes.")
    return ('Measured on this instance: '+' '.join(bits)) if bits else ''

def section(cid,inst,marks,vis,scope='top',order=None):
    """-> markdown lines for the 'Why this breaks the circuit' section."""
    L=['## Why this breaks the circuit','']
    names=order or sorted(marks)
    shown=[n for n in names if n in marks]
    for n in shown:
        _s = sentence(cid,marks[n]['name'],marks[n],scope)
        if _s: L+=[_s,'']
    if len(shown)>1:
        L+=["Those two edits are applied in order, and everything measured below is of the pair "
            "together. This page does not claim which of the two is responsible for which part "
            "of the shortfall -- the dataset measured the combination, not the halves.",'']
    m=measured(inst,vis)
    if m: L+=[m,'']
    L+=['*The paragraphs above are the general consequence of that kind of edit on a device '
        'with that job, so they hold for every instance that combines the two. The numbers are '
        'this instance\'s own measurements. Nothing between the two is asserted.*','']
    return [x.replace(' -- ',' \u2014 ') for x in L]
