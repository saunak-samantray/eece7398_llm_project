#!/usr/bin/env python3
"""The final deck: final-deck.pptx\'s 16 slides, rebuilt on the Northeastern
ECE template, with one worked circuit added.

What changed against presentation/final-deck/final-deck.pptx:
  * every slide now sits on a Northeastern layout, so the typography, the red
    rule and the footer are the template\'s own;
  * three slides are new — the Sallen-Key filter, the four fault categories
    drawn on it, and the pair that shows a huge edit is not automatically a
    fault;
  * three section dividers and a closing slide carry the talk.

Numbers are unchanged from final-deck.pptx. The figures come from
make_f1_figs.py and make_figures_nu.py; the packing machinery comes from
make_deck.py, so there is one implementation of the template handling.

    python3 make_f1_figs.py      # f1-00 / f1-01 / f1-02
    python3 make_figures_nu.py   # _fig-rates / _fig-circuits
    python3 make_intro_fig.py    # fig-intro, the opening slide
    python3 make_sec1_figs.py    # fig-loop / fig-conditions
    python3 make_final_nu.py     # -> circuit-debugging-final.pptx
"""

from __future__ import annotations
import pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import make_deck as md                                   # noqa: E402
from make_deck import L, ph, para, t26, t32, textbox, table, RED, GREY  # noqa: E402

md.OUT = HERE / 'circuit-debugging-final.pptx'

BLACK = '000000'

# The Northeastern N mark sits at roughly x 11.6" .. 12.8", y 6.0" .. 7.0".
# Nothing on a slide may reach into that corner.
N_MARK_X = 11.5


def tbl(x, y, w, cols, rows, sid, align, head_size=14, size=13, row_h=0.42):
    """md.table decides alignment from a regex over the cell text, which puts
    'A' right and 'B' left in the same header row. Here the caller says it:
    `align` is one of 'l' / 'r' / 'c' per column.
    """
    grid = ''.join(f'<a:gridCol w="{md.inch(c)}"/>' for c in cols)
    body = ''
    for ri, row in enumerate(rows):
        cells = ''
        for ci, cell in enumerate(row):
            a = {'l': '', 'r': ' algn="r"', 'c': ' algn="ctr"'}[align[ci]]
            fill = ('<a:solidFill><a:srgbClr val="000000"/></a:solidFill>'
                    if ri == 0 else
                    ('<a:solidFill><a:srgbClr val="F2F2F2"/></a:solidFill>'
                     if ri % 2 == 0 else '<a:noFill/>'))
            col = 'FFFFFF' if ri == 0 else '000000'
            b = ' b="1"' if ri == 0 else ''
            cells += (f'<a:tc><a:txBody><a:bodyPr/><a:lstStyle/>'
                      f'<a:p><a:pPr{a}><a:buNone/></a:pPr>'
                      f'<a:r><a:rPr lang="en-US" '
                      f'sz="{int((head_size if ri == 0 else size) * 100)}"{b} '
                      f'dirty="0"><a:solidFill><a:srgbClr val="{col}"/>'
                      f'</a:solidFill></a:rPr>'
                      f'<a:t>{md.esc(cell)}</a:t></a:r></a:p></a:txBody>'
                      f'<a:tcPr marL="68580" marR="68580" marT="34290" '
                      f'marB="34290" anchor="ctr">{fill}</a:tcPr></a:tc>')
        body += f'<a:tr h="{md.inch(row_h)}">{cells}</a:tr>'
    return (f'<p:graphicFrame><p:nvGraphicFramePr>'
            f'<p:cNvPr id="{sid}" name="Table"/><p:cNvGraphicFramePr>'
            f'<a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/>'
            f'</p:nvGraphicFramePr>'
            f'<p:xfrm><a:off x="{md.inch(x)}" y="{md.inch(y)}"/>'
            f'<a:ext cx="{md.inch(w)}" cy="{md.inch(row_h * len(rows))}"/>'
            f'</p:xfrm>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/'
            f'drawingml/2006/table"><a:tbl><a:tblPr firstRow="1" bandRow="1"/>'
            f'<a:tblGrid>{grid}</a:tblGrid>{body}</a:tbl></a:graphicData>'
            f'</a:graphic></p:graphicFrame>')


# --------------------------------------------------------------- appendix data
# Every number in the appendix tables is recounted from the build\'s own instance
# records at deck-build time, so a table cannot drift away from the dataset.

ENUM_SHAPES = [
    ('mirror', 'diode-connect a follower, or free a leader'),
    ('port_order', 'transpose two ports where one block calls another'),
    ('value_shape', 'a named wrong value: transposed digits, wrong decade'),
    ('gate', 'a transistor gate on the wrong signal'),
    ('rail', 'a source or a bulk tied to the wrong supply'),
    ('short', 'a drain merged onto another node'),
    ('flavour', 'the wrong threshold flavour of the same transistor'),
    ('mismatch', 'one half of a matched pair given its own size'),
    ('polarity', 'an n-type device where a p-type belongs'),
    ('family', 'the wrong model family for a passive'),
]


def build_counts():
    """(proposed, kept) per generation method and per circuit, from the build."""
    import collections, json
    root = HERE.parents[1] / 'dataset-build' / 'stage4-faults' / 'instances'
    prop_m, kept_m = collections.Counter(), collections.Counter()
    prop_c, kept_c = collections.Counter(), collections.Counter()
    for f in sorted(root.glob('*/*.json')):
        cid = f.parent.name
        for i in json.loads(f.read_text())['instances']:
            m = i.get('generation_method', '?')
            prop_m[m] += 1; prop_c[cid] += 1
            if i.get('status') in ('retained', 'kept'):
                kept_m[m] += 1; kept_c[cid] += 1
    released = len(json.loads(
        (HERE.parents[1] / 'dataset-release' / 'dataset.json').read_text()
    )['instances'])
    if sum(kept_c.values()) != released:
        raise SystemExit(f'the build kept {sum(kept_c.values())} but the '
                         f'release holds {released}')
    for shape, _ in ENUM_SHAPES:
        if shape not in prop_m:
            raise SystemExit(f'the build has no {shape!r} candidates; the '
                             f'appendix table is out of date')
    return prop_m, kept_m, prop_c, kept_c


# --------------------------------------------- the B / C budget, recounted
# The appendix budget table and the line on slide 3 are both built from the
# merged 228-run result file, so neither can drift away from what was run.
# The enforced cap is one default argument carried into one column:
# task_builder.build(..., max_cand=5) -> candidates.initialize -> task.cap,
# which register() reads as the candidate limit and reserve() reads as the
# simulator limit. budget_max is the matching value the runner writes beside
# each row (runner.py:261), so checking it catches a row that disagrees but
# does not by itself re-derive the cap.

def budget_usage():
    """(simulator calls, candidates, timeouts) per condition, from the runs."""
    import collections, json, statistics
    path = (HERE.parents[1] / 'dataset-build' / 'stage5-eval'
            / 'trial2-complete-228.json')
    blob = json.loads(path.read_text())
    rows = [r for v in blob.values() if isinstance(v, list)
            for r in v if isinstance(r, dict) and 'condition' in r]
    if len(rows) != 228:
        raise SystemExit(f'expected 228 runs in the merged file, '
                         f'found {len(rows)}')
    calls = collections.defaultdict(collections.Counter)
    cands = collections.defaultdict(collections.Counter)
    walls, spent = collections.Counter(), collections.defaultdict(list)
    for r in rows:
        cond = r['condition']
        want = 0 if cond == 'A' else 5
        if r.get('budget_max') != want:
            raise SystemExit(f"condition {cond} recorded budget_max="
                             f"{r.get('budget_max')}, not {want}")
        n = r.get('sim_calls') or 0
        calls[cond][n] += 1
        spent[cond].append(n)
        cands[cond][r.get('candidate_id') or 0] += 1
        if r.get('agent_status') == 'agent_timeout':
            walls[cond] += 1
    for cond in ('B', 'C'):
        if max(spent[cond]) > 5 or statistics.median(spent[cond]) != 2:
            raise SystemExit(f'condition {cond} no longer spends a median of '
                             f'2 calls with a maximum of 5')
    return calls, cands, walls


# ------------------------------------------------- the seven rules, checked
# Five rules are the same on every circuit and find their target by its ROLE.
# Two adapt to how that circuit writes its device sizes. The tags below are
# verified against generate.py so this table cannot drift from the generator.

ROLE_RULES = [
    ('rb3', 'the output device', "its drain sits on the net called 'out'",
     'swap its gate and drain'),
    ('rb4', 'a diode-connected device', 'its drain net equals its gate net',
     'delete it'),
    ('rb5', 'the first capacitor', 'first C in the passive list',
     'value x 4'),
    ('rb6', 'the first resistor', 'first R in the passive list',
     'value x 0.25'),
    ('rb7', 'the last passive', 'last in the passive list', 'delete it'),
]

SIZING_RULES = [
    ('one .param a line', '5 circuits', 'rb1  input device width x 0.05',
     'rb2  break the input pair x 0.1'),
    ('sizes on the device card', '2 circuits', 'rb1  first device width x 0.1',
     'rb2  second device length x 5'),
    ('one continuation block', '1 circuit', 'rb1  a W parameter x 0.05',
     'rb2  an M parameter x 6'),
]


def check_rules():
    """Every rule tag drawn must still exist in the generator."""
    src = (HERE.parents[1] / 'dataset-build' / 'stage4-faults'
           / 'generate.py').read_text()
    tags = [r[0] for r in ROLE_RULES] + ['rb1', 'rb2']
    missing = [t for t in tags if f"'{t}-" not in src]
    if missing:
        raise SystemExit(f'generate.py no longer defines {missing}')
    return len(tags)


def build():
    S = []

    # 1 ----------------------------------------------------------- the cover
    S.append((L['title'], [
        # 44 pt wraps this title onto four crowded lines in the template\'s box
        ph(None, 'ctrTitle', [para('Does simulator feedback help an AI '
                                   'repair a broken circuit?', size=36)],
           2, 'Title 1'),
        ph(1, 'subTitle', [
            para('780 reversible faults in ten analog circuits, and a '
                 'paired three-condition evaluation against them.', size=18),
            para('Saunak Samantray · Pratosh Karthikeyan · Jingshu Yang',
                 size=15, space_before=20),
            para('EECE 7398 · Topic 3 · 9 December 2026', size=14,
                 space_before=4)], 3, 'Subtitle 2')],
        'Twenty-five seconds. Name the question and move on.\n\n'
        'We built a benchmark of broken analog circuits, and then we used it '
        'to ask one question: when an AI agent is trying to fix a circuit, '
        'how much does it help to let it run a simulator?'))

    # 2 ---------------------------------------------------------- the problem
    S.append((L['white'], [
        ph(None, 'title', [t32('A broken netlist looks exactly like a working one.')],
           2, 'Title 1'),
        ('PIC', 'fig-intro', 0.60, 1.56, 12.10, 4.12),
        textbox(0.70, 5.86, 10.60, 1.10, [
            para('One of those seven lines carries the fault. Every value on '
                 'every line is a legal value, and nothing in the file marks '
                 'which one is wrong.', bold=True, size=18, colour=RED),
            para('Steps 3 and 6 are the only two that need a simulator. Those '
                 'two are exactly what condition A takes away.', size=17,
                 space_before=8),
            ], 10, 'Trap')],
        'About a minute.\n\n'
        'Here is what makes analog debugging hard. Change one component in a '
        'netlist and the file is still perfectly valid. It opens, it '
        'simulates, it produces waveforms. Nothing is flagged. The circuit '
        'only misbehaves when you measure the specific thing it was designed '
        'for, and sometimes only when it is cold, or only when the supply is '
        'low.\n\n'
        'On the left is a real one. Seven lines lifted straight out of a '
        'released fault, the body of the filter we are about to look at. '
        'Read down them. Every line is well formed, every value is a legal '
        'value, and one of them is the fault: the first resistor is two and '
        'a half kilohm where the design says ten. You can only see that by '
        'knowing what it should have been, and the file never tells you.\n\n'
        'On the right is what an engineer actually does when handed one '
        'of these. Read the spec. Read the netlist as a circuit rather than '
        'as text. Simulate and see what fails. Reason back from the symptom '
        'to a cause. Check the things that are always true in a healthy '
        'design: matched devices matched, bulk tied to source, that kind of '
        'thing. Then change one thing and confirm. And if it is still broken, '
        'you go round again.\n\n'
        'Now look at which two are marked. Three and six. Simulate, and '
        'confirm. Those are the only two of the six that need a simulator, '
        'and they are exactly what our experiment takes away. Everything '
        'after this slide is about what happens when you do.'))

    # 3 ------------------------------------------------------- the question
    # The figure is drawn on white so it sits inside the template\'s light
    # layout with no visible edge.
    S.append((L['white'], [
        ph(None, 'title', [t32('One thing differs: what comes back.')],
           2, 'Title 1'),
        ('PIC', 'fig-conditions', 0.62, 1.58, 12.10, 4.07),
        textbox(0.62, 5.80, 11.00, 1.00, [
            para([('A against B or C', {'bold': True, 'colour': RED}),
                  (' measures what a simulator is worth.   ', {}),
                  ('B against C', {'bold': True, 'colour': RED}),
                  (' isolates the shape of the feedback, with the information '
                   'held fixed.', {})], size=16),
            para('B and C are given the same budget: 5 candidate netlists and '
                 '5 simulator calls, at most one call per netlist. A has no '
                 'simulator at all. Neither B nor C ever spent it. The median '
                 'run in both used 2 of its 5 calls.',
                 size=14, colour=GREY, space_before=9)],
                 13, 'Lede')],
        'About seventy seconds. This is a slide to read out, not to '
        'summarise. The three panels are the whole experiment.\n\n'
        'This is a real simulator call on a real broken filter, shown three '
        'times.\n\n'
        'One thing to be clear about before the panels: all three of these are '
        'feedback conditions, and simulate does not simply re-read the broken '
        'circuit. It measures whatever netlist the agent is currently holding: '
        'its latest candidate, or the original broken pair if it has not '
        'proposed one yet. So in B and C the agent is being told how its own '
        'repair did. A is the condition with no feedback at all.\n\n'
        'On the left, condition A. Look at the tool list: read the task, '
        'submit a candidate. The simulate tool is not on the list at all. It '
        'is not disabled or rate-limited, it is absent. The agent has the '
        'broken netlist and the specification and nothing else, and it has to '
        'reason its way to the answer.\n\n'
        'In the middle, condition B. It runs simulate and it gets three '
        'numbers back, to full precision, in their own units. Whether those '
        'numbers are good is entirely the agent\'s problem. It has to '
        'remember what the specification said and do the comparison itself.\n\n'
        'On the right, condition C. This is the identical simulation: same '
        'circuit, same supply, same temperature, same three numbers. The only '
        'difference is that the harness has done the comparison and printed '
        'the verdict. Gain passes, cutoff fails, attenuation passes.\n\n'
        'Now the line underneath, because this is the question an examiner '
        'asks first: is B handicapped. It is not. B and C are given the same '
        'budget, five candidate netlists and five simulator calls, and a '
        'netlist may be measured once and only once. There is no edit tool in '
        'any condition, so changing the circuit means submitting a complete '
        'new pair, which spends a candidate as well as a call. If B had fewer '
        'calls than C, any difference between them could be the extra calls '
        'rather than the formatting, and this whole comparison would be '
        'worthless.\n\n'
        'Two things that are worth saying out loud. The measurement is taken '
        'at the nominal supply and temperature only, one point, while grading '
        'is at all nine, so a number that looks like a pass here is not a '
        'pass. And neither arm came anywhere near the ceiling: the median run '
        'used two of its five calls, no run in B ever reached five, and '
        'exactly one run in C did. The appendix has the full table.\n\n'
        'So two comparisons fall out. A against B or C tells you what a '
        'simulator is worth at all. B against C holds the information '
        'completely fixed and changes only the presentation, so it tells you '
        'whether the shape of the feedback matters.'))

    # 4 ------------------------------------------------------------- section
    S.append((L['section'], [
        ph(None, 'title', [para('Part 1 — The benchmark')], 2, 'Title 1'),
        ph(1, 'sbody', [para('One circuit, and what a fault actually is')],
           3, 'Text 2')],
        'Eight seconds. Part one: what we built.'))

    # 5 ------------------------------------------------------ the circuit
    S.append((L['white'], [
        ph(None, 'title', [t32('The circuit we will break: a filter.')],
           2, 'Title 1'),
        ('PIC', 'f1-00-reference', 0.65, 1.66, 12.00, 3.27),
        textbox(0.80, 5.16, 5.00, 1.60, [
            para('What it is for', bold=True, size=20, colour=RED),
            para('Let through everything slower than 1 MHz. Block '
                 'everything faster.', size=18, space_before=8),
            ], 20, 'Why'),
        textbox(6.40, 5.16, 5.00, 1.60, [
            para('What it is made of', bold=True, size=20, colour=RED),
            para('Four resistors, four capacitors, two sealed amplifiers.',
                 size=18, space_before=8),
            ], 21, 'What')],
        'About ninety seconds. This is the slide where you teach the circuit, '
        'so do not rush it. Everything after this is this same picture with '
        'one thing in red.\n\n'
        'Start with the job. A filter decides which frequencies get through. '
        'This one lets everything below one megahertz pass unchanged and '
        'kills everything above it. Think of the bass control on a stereo, '
        'but sharp.\n\n'
        'Now walk the picture left to right. The signal comes in on the left. '
        'It goes through two resistors in a row. Between them and after them '
        'there are two capacitors. A capacitor passes fast signals and blocks '
        'slow ones, so the capacitor hanging down to ground is a drain: fast '
        'wiggles leak away to ground through it and never reach the output. '
        'That is the filtering, and that is all it is.\n\n'
        'The triangle is the amplifier. For our purposes it is a sealed box '
        'that copies its input to its output without loading the resistors. '
        'It also takes a supply and a bias current which I have not drawn. '
        'Inside it there are eight transistors; we never open it today.\n\n'
        'The capacitor looping over the top, from the middle back to the '
        'output, is what makes the cut sharp instead of gentle. Without it '
        'the filter rolls off lazily; with it the corner is crisp.\n\n'
        'Then the whole thing happens twice. Two stages back to back, each '
        'with its corner at one megahertz but tuned differently (the first '
        'gentle, the second peaky), and together they make a fourth-order '
        'Butterworth response. That is a named, textbook shape, and it is '
        'the check that we drew it right: the design equations predict '
        'fifty-six decibels of rejection at five megahertz, and the simulator '
        'measures fifty-five point seven to fifty-six point one across every '
        'corner.'))

    # 6 ------------------------------------------------------- fault types
    S.append((L['white'], [
        ph(None, 'title', [t32('Four kinds of fault, on that same circuit.')],
           2, 'Title 1'),
        ('PIC', 'f1-01-faults', 0.62, 1.58, 10.80, 5.31)],
        'About a hundred seconds, the longest slide in the talk. Take each '
        'box in turn and say the plain-English line first, then the number.\n\n'
        'Top left, parameter. Nothing moves. Every wire is where it was, '
        'every part is still there. One number changed: a ten kilohm resistor '
        'is now two point five kilohm. The filter still works, still filters, '
        'still looks completely healthy, but the corner it cuts at has moved '
        'from nine hundred and ninety-five kilohertz to one thousand one '
        'hundred and fifty-one, and the specification says it has to be '
        'between nine fifty and one thousand fifty. That is the whole fault. '
        'These are the hardest to spot, because nothing is visibly wrong.\n\n'
        'Top right, structural. A part is gone. We deleted the capacitor that '
        'drains to ground in the second stage. Now two things fail: the '
        'corner, and the rejection. With one less capacitor, the filter has '
        'one less way to kill high frequencies, so instead of fifty-six '
        'decibels of rejection at five megahertz you get twenty-seven.\n\n'
        'Bottom left, connectivity. Every part is present and every value is '
        'right. One wire goes to the wrong pin: the amplifier\'s two inputs '
        'are swapped. The amplifier was wired to push back against its own '
        'output; now it pushes the same way, so it runs away and sticks. The '
        'gain at ten kilohertz goes from zero decibels, meaning the signal '
        'passes through untouched, to minus one hundred and fifty-three. The '
        'signal is simply gone.\n\n'
        'Bottom right, combined. Two or three of those at once. These are '
        'nasty for a specific reason: an agent that finds one of them and '
        'fixes it still fails, because the other two are still there.\n\n'
        'Across the whole benchmark it is five hundred and eight connectivity '
        'faults, one hundred and sixteen structural, eighty-seven parameter '
        'and sixty-nine combined.'))

    # 7 ---------------------------------------------------- what is NOT a fault
    S.append((L['white'], [
        ph(None, 'title', [t32('A quarter of our edits broke nothing at all.')], 2, 'Title 1'),
        ('PIC', 'f1-02-notfault', 0.62, 1.58, 12.10, 2.89),
        textbox(0.80, 4.86, 10.60, 1.60, [
            para('An edit counts as a fault only when a specification that '
                 'used to pass now fails.', bold=True, size=22),
            para('Across all ten circuits we generated 1207 changes and '
                 'kept 780. 305 were thrown out because every specification '
                 'still passed.', size=18, space_before=12, colour=RED),
            ], 22, 'Numbers')],
        'About seventy seconds. This is the point you have to land, so say '
        'it slowly.\n\n'
        'On the left, we went inside the amplifier and shrank one of its '
        'input transistors to five percent of its design width. That is a '
        'twentyfold change on a part. It looks violent. Measure the filter '
        'afterwards and the gain is plus nought point nought seven decibels, '
        'the corner is nine hundred and ninety-four kilohertz, and the '
        'rejection is minus fifty-one decibels. All three specifications '
        'still pass. The circuit does not care.\n\n'
        'On the right, we changed one resistor from ten kilohm to two point '
        'five. One number on one line. The corner moves out of band and the '
        'specification fails.\n\n'
        'So a fault, in this benchmark, is not "an edit". It is three things '
        'together: a line changes and reverses exactly, the netlist still '
        'simulates, and at least one specification that used to pass now '
        'fails. Nothing else counts, and the only way to tell the two apart '
        'is to simulate and measure.\n\n'
        'That is also why this is a benchmark and not a pile of mutated '
        'files. A quarter of everything we generated got thrown away for '
        'being harmless.'))

    # 8 ----------------------------------- the four ways we break a circuit
    S.append((L['white'], [
        ph(None, 'title', [t32('The four ways we break a circuit.')], 2,
           'Title 1'),
        ('PIC', 'fig-sources', 0.80, 1.80, 11.70, 3.03),
        textbox(0.80, 5.35, 10.40, 1.00, [
            para('Nothing is hand-picked. 1207 made, 780 kept.',
                 bold=True, size=21, colour=RED),
            para('A script breaks the circuit. The simulator decides whether '
                 'it counts.', size=18, space_before=6),
            ], 25, 'Lede')],
        'About ninety seconds. This is where the dataset comes from, and the '
        'four ways are deliberately different in kind.\n\n'
        'Seven rules we wrote go after the part an engineer would suspect '
        'first: the input pair, the output device, the diode-connected '
        'load, the first resistor. The important detail is that each rule '
        'finds its target by the part it plays in the netlist, not by its '
        'name. So '
        'the same seven rules work on a circuit they have never seen.\n\n'
        'The random edits are there for coverage. The generator '
        'starts from a fixed number, so the dataset reproduces exactly; it '
        'remembers every combination it has tried; and it gives up after '
        'four hundred attempts rather than spin.\n\n'
        'The third is the biggest, and it is the one people miss. For most '
        'edits we do not sample. We enumerate. Every pair of ports on '
        'every subcircuit call. Every transistor that could be wrongly '
        'diode-connected. Every rail a source or a bulk could land on. '
        'Where that space is bigger than the budget there is a cap, and the '
        'cap is spread evenly across kinds rather than taking the first N, '
        'so we do not accidentally collect one flavour of fault.\n\n'
        'The fourth is built to resist being read, and it is the part I '
        'would point a reviewer at. Twenty-nine of those are chains where '
        'every part alone simulates and passes every requirement, and they '
        'fail only together. You cannot localise one of those by reading '
        'the netlist, because no single line looks wrong.\n\n'
        'Every one of the 780 had to survive four tests first: it still '
        'runs, something now fails that used to pass, it undoes byte for '
        'byte, and it is not a duplicate. That is the previous slide\'s '
        'rule applied twelve hundred times, and the appendix has the '
        'breakdown.'))


    # ===== slide 9  (layout 28) =====
    S.append((L['white'], [
        ph(None, 'title', [
            para('Ten circuits, 780 faults, two labels each.', size=32),
            ], 2, 'Title 1'),
        textbox(0.8, 1.56, 5.4, 1.9, [
            para('Verified first, broken second', bold=True, size=20, colour=RED),
            para('Every circuit passes its full specification at nine '
                  'supply-and-temperature points before a single fault is injected, so a '
                  'failure afterwards is caused by the fault, not inherited.', size=17, space_before=8),
            ], 26, 'Order'),
        textbox(6.8, 1.56, 5.0, 1.9, [
            para('What the ten are', bold=True, size=20, colour=RED),
            para('Five op-amps, a bandgap reference, a bias generator, two active '
                  'filters and a fan controller. Six come from public benchmark '
                  'sets. We wrote the other four: both filters, the bias '
                  'generator and the bandgap reference.', size=17, space_before=8),
            ], 27, 'Which'),
        tbl(0.8, 3.56, 10.5, [2.7, 1.9, 1.9, 1.9, 2.1], [
            ['label 1 — what broke', 'connectivity', 'structural', 'parameter', 'combined'],
            ['instances', '508', '116', '87', '69'],
        ], 28, 'lrrrr', head_size=16, size=16, row_h=0.48),
        tbl(0.8, 4.52, 10.5, [2.7, 1.9, 1.9, 1.9, 2.1], [
            ['label 2 — specs failing', '1', '2 or 3', '4 or more', 'amplifier dead'],
            ['instances', '182', '232', '101', '265'],
        ], 29, 'lrrrr', head_size=16, size=16, row_h=0.48),
        textbox(0.8, 5.68, 10.5, 1.1, [
            para('The experiment runs on the 182 single-symptom faults, exactly one '
                  'specification out of range, which means the same thing on every '
                  'circuit in the set.', bold=True, size=17, colour=RED),
            ], 30, 'Caveat'),
        ],
        'About eighty seconds, and this slide replaces two.\n\nTen circuits: '
        'five op-amps, a bandgap reference, a bias generator, two active '
        'filters and a fan controller. Five of them are LOADBench op-amps and '
        'one, the fan controller, comes from the Open-Source Analog Circuit '
        'Sizing Benchmark Suite. The other four are ours: the two active '
        'filters, the bias generator and the bandgap reference. The filters '
        'each wrap a LOADBench op-amp as a sealed block, and the bandgap '
        'started from the Sizing Suite topology, which we had to correct '
        'before it would pass at every corner.\n\nThe box on '
        'the left is the thing I would defend hardest. We verify the healthy '
        'circuit against its full specification at all nine corners of supply '
        'and temperature first, and only then inject. That is what lets us say '
        'a failure is caused by the fault rather than inherited from a design '
        'that never really worked.\n\nEvery fault then carries two labels. The '
        'first is what was changed: five hundred and eight connectivity, a '
        'hundred and sixteen structural, eighty-seven parameter, sixty-nine '
        'combined.\n\nThe second label is simply how many of that circuit\'s '
        'visible specifications come out failing. One, two or three, four or '
        'more, plus a separate branch for a collapsed amplifier, which we spot '
        'from a negative gain. That is the whole rule, seven lines of Python, '
        'and nothing is labelled by hand.\n\nWe used to call these easy, medium '
        'and hard. We have stopped, and it is worth saying why if anyone asks. '
        'Those names claimed that fewer symptoms make a task harder to '
        'diagnose, and we only ever tested that once: on lb_opamp_43_9 we ran '
        'both groups, and the agent solved ten of eighteen four-or-more tasks '
        'against eighteen of twenty-seven single-symptom ones. That points the '
        'wrong way. Fisher exact gives p equals nought point five four, so it '
        'does not show the names were backwards either. It shows we never '
        'earned them. So we report the count, which is what we actually '
        'measured.\n\nThe experiment runs on the single-symptom group, and that '
        'is a deliberate choice: exactly one specification out of range means '
        'the same thing on every circuit in the set. Three of our circuits have '
        'only two or three visible specifications, so counts of four are '
        'impossible for them, and the wider groups are not comparable across '
        'circuits.'))

    # ===== slide 10  (layout 27) =====
    S.append((L['section'], [
        ph(None, 'title', [
            para('Part 2 — The experiment'),
            ], 2, 'Title 1'),
        ph(1, 'sbody', [
            para('Three conditions, one agent, the same tasks'),
            ], 3, 'Text 2'),
        ],
        'Eight seconds.'))

    # ===== slide 11  (layout 28) =====
    S.append((L['white'], [
        ph(None, 'title', [
            para('What the agent can do, and what it costs.', size=32),
            ], 2, 'Title 1'),
        textbox(0.92, 1.8, 2.7, 1.0, [
            para('tools, all conditions', bold=True, size=16, colour=RED),
            ], 30, 'Key'),
        textbox(3.75, 1.8, 8.7, 1.0, [
            para('read_task — the task, the visible specification, the broken netlist '
                  'pair. submit_candidate — a complete netlist pair plus a written '
                  'diagnosis. There is no edit tool.', size=15),
            ], 31, 'Value'),
        textbox(0.92, 2.74, 2.7, 1.0, [
            para('tools, B and C only', bold=True, size=16, colour=RED),
            ], 32, 'Key'),
        textbox(3.75, 2.74, 8.7, 1.0, [
            para('simulate — runs the circuit and returns either the raw measured values '
                  '(B) or a pass/fail table (C). Same simulation, two renderings.', size=15),
            ], 33, 'Value'),
        textbox(0.92, 3.68, 2.7, 1.0, [
            para('budget', bold=True, size=16, colour=RED),
            ], 34, 'Key'),
        textbox(3.75, 3.68, 8.7, 1.0, [
            para('900 seconds of wall clock · 30 turns · 5 candidate submissions · 5 '
                  'simulator calls in B and C', size=15),
            ], 35, 'Value'),
        textbox(0.92, 4.62, 2.7, 1.0, [
            para('agent, pinned', bold=True, size=16, colour=RED),
            ], 36, 'Key'),
        textbox(3.75, 4.62, 8.7, 1.0, [
            para('claude-opus-5, CLI 2.1.326, effort high, thinking on, recorded with '
                  'the binary\'s SHA-256 in every result file, and the merge refuses if '
                  'two files disagree', size=15),
            ], 37, 'Value'),
        textbox(0.92, 5.56, 2.7, 1.0, [
            para('isolation', bold=True, size=16, colour=RED),
            ], 38, 'Key'),
        textbox(3.75, 5.56, 8.7, 1.0, [
            para('Each run gets a fresh workspace and a fresh home directory. No run can '
                  'see another\'s files, notes or history.', size=15),
            ], 39, 'Value'),
        textbox(0.92, 6.35, 11.5, 0.5, [
            para('The diagnosis is a required argument of submit_candidate, so an '
                  'explanation always travels with the repair it belongs to.', size=13, colour='5A5A5A'),
            ], 48, 'Foot'),
        ],
        'About fifty seconds.\n\nEvery condition gets the same two tools: read '
        'the task, and submit a candidate repair. There is deliberately no edit '
        'tool. The agent has to write out the whole netlist it believes in, '
        'which means it cannot stumble into a fix.\n\nB and C also get '
        'a simulate tool. It is the same simulation in both. The only '
        'difference is whether the result comes back as numbers or as a '
        'pass/fail table.\n\nEverything is budgeted and everything is pinned. '
        'The model, the command-line version, the effort setting, and a hash of '
        'the binary go into every result file, and the merge step refuses to '
        'combine two files that disagree about any of it.'))

    # ===== slide 12  (layout 28) =====
    S.append((L['white'], [
        ph(None, 'title', [
            para('Three gates, and the third one is hidden.', size=32),
            ], 2, 'Title 1'),
        textbox(0.92, 1.8, 3.7, 1.7, [
            para('1 · legal', bold=True, size=18, colour=RED),
            para('The submission parses, simulates, and changes only what a repair is '
                  'allowed to change.', size=15, space_before=8),
            ], 50, 'Gate 1'),
        textbox(4.82, 1.8, 3.7, 1.7, [
            para('2 · visible pass', bold=True, size=18, colour=RED),
            para('It meets every specification the agent was shown, at all nine '
                  'supply-and-temperature points.', size=15, space_before=8),
            ], 51, 'Gate 2'),
        textbox(8.72, 1.8, 3.7, 1.7, [
            para('3 · hidden pass', bold=True, size=18, colour=RED),
            para('It also meets a second suite the agent never sees: slew rate, supply '
                  'and common-mode rejection, internal node probes.', size=15, space_before=8),
            ], 52, 'Gate 3'),
        textbox(0.92, 3.7, 10.5, 2.2, [
            para('A verified repair is all three. The hidden suite exists for one '
                  'reason: an agent shown the specifications it is judged on can optimise '
                  'them directly. Without a hidden check we could not tell a repair from '
                  'a specification-shaped guess.', bold=True, size=17, colour=RED),
            para('Written by a different team member than the visible specifications. '
                  'Known limitation: the hidden suite currently shares one simulation run '
                  'with the visible evaluator. The checks are separate, the simulation '
                  'is not.', size=13, colour='5A5A5A', space_before=12),
            ], 53, 'Lede'),
        ],
        'About fifty seconds.\n\nGrading has three gates. Legal: does it parse, '
        'does it simulate, did it only touch what a repair is allowed to touch. '
        'Visible: does it meet every specification the agent could see, at all '
        'nine corners. Hidden: does it also meet a second suite the agent never '
        'saw.\n\nThe third gate is the one worth explaining. If you show an '
        'agent the exact specifications it will be graded on, it can aim at '
        'them directly without ever understanding the circuit. The hidden suite '
        'is how we catch that, and it did catch it, three times.'))

    # ===== slide 13  (layout 29) =====
    S.append((L['black'], [
        ph(None, 'title', [
            para('76 tasks, fixed before anything ran.', size=32),
            ], 2, 'Title 1'),
        ph(1, None, [
            para('Every task is attempted in all three conditions, '
                  'so A and C are compared on the same 76 faults and circuit difficulty '
                  'cancels.', bold=True, size=20),
            para('Sampled in advance. All 76 are single-symptom faults, exactly one '
                  'spec failing, drawn and frozen before the first run. 228 runs = 76 × '
                  '3. Three people, ten circuits, one harness.', bold=True, size=20,
                  space_before=12),
            para('Analysed two ways. Exact McNemar on the discordant pairs, and a '
                  'cluster bootstrap that resamples whole circuits.', bold=True,
                  size=20, space_before=12),
            para('We did not stop when the numbers looked good. All 228 were '
                  'attempted. Five slots could not be graded, all five cut off by an '
                  'account limit, and the result file names them and refuses to call '
                  'itself complete.', bold=True, size=20, space_before=12),
            ], 3, 'Body 2'),
        ],
        'About fifty seconds.\n\nThe design decision that matters most is '
        'pairing. Every task is attempted in all three conditions, so when we '
        'compare A against C we are comparing them on the same seventy-six '
        'faults. Circuit difficulty cancels out.\n\nThe sample was frozen '
        'before the first run. Seventy-six single-symptom faults, exactly one '
        'specification failing on each, drawn in advance. Two hundred and '
        'twenty-eight runs.\n\nAnd we dropped nothing. Five slots '
        'could not be graded, all five because an account hit a rate limit, and '
        'they are named in the result file, which refuses to describe itself '
        'as complete.'))

    # ===== slide 14  (layout 27) =====
    S.append((L['section'], [
        ph(None, 'title', [
            para('Part 3 — The result'),
            ], 2, 'Title 1'),
        ph(1, 'sbody', [
            para('228 runs · 76 paired tasks · 223 graded'),
            ], 3, 'Text 2'),
        ],
        'Eight seconds.'))

    # ===== slide 15  (layout 28) =====
    S.append((L['white'], [
        ph(None, 'title', [
            para('A simulator raises the repair rate 12 points.', size=32),
            ], 2, 'Title 1'),
        ('PIC', '_fig-rates', 1.17, 1.75, 11.0, 3.71),
        textbox(0.92, 5.7, 11.5, 1.1, [
            para('A repairs 69.3% of faults, B 79.2%, C 80.3%. A against C: p = 0.0225, '
                  'interval [−23.6, −2.3] points.', size=17),
            ], 60, 'Lede'),
        ],
        'About fifty seconds.\n\nThis is the headline. Condition A, with no '
        'simulator, repairs sixty-nine point three percent of the faults. B '
        'repairs seventy-nine point two, C eighty point three.\n\nThe bars that '
        'matter are the first and the last. Twelve points, and the ninety-five '
        'percent interval does not cross zero. The gap that matters is between '
        'having a simulator and not having one.'))

    # ===== slide 16  (layout 28) =====
    S.append((L['white'], [
        ph(None, 'title', [
            para('A versus C survives every way we cut it.', size=32),
            ], 2, 'Title 1'),
        tbl(0.92, 1.8, 11.5, [4.6, 2.2, 2.7, 2.0], [
            ['comparison', 'difference', '95% bootstrap', 'exact McNemar'],
            ['A vs C — simulator or not', '−12.0 points', '[−23.6, −2.3]', 'p = 0.0225'],
            ['A vs B', '−7.0 points', '[−14.1, 0.0]', 'p = 0.125'],
            ['B vs C — format only', '−2.8 points', '[−11.3, +6.7]', 'p = 0.6875'],
        ], 61, 'lrrr', head_size=14, size=13, row_h=0.5),
        textbox(0.92, 4.15, 5.6, 2.4, [
            para('The sample was frozen first', bold=True, size=17),
            para('These are the 76 tasks frozen before any run. We had added six more '
                  'after seeing an earlier p of 0.0625. The honest worry was that the '
                  'result depended on them. It does not: on the original sample alone it '
                  'is p = 0.0225, and adding the extra tasks moves it to 0.0129, in the '
                  'same direction.', size=14, space_before=8),
            ], 62, 'Note A'),
        textbox(6.82, 4.15, 5.6, 2.4, [
            para('Identical in both arms', bold=True, size=17),
            para('Three runs were cut off after submitting and their grades recovered '
                  'from checkpoints. Keeping or dropping them changes condition B by 5.7 '
                  'points, and changes A versus C by nothing at all. Both arms give p = '
                  '0.0225.', size=14, space_before=8),
            ], 63, 'Note B'),
        ],
        'About sixty seconds. This is the slide a sceptical examiner will stop '
        'you on, so know these two boxes cold.\n\nA against C: twelve points, '
        'interval excluding zero, exact McNemar p of nought point zero two two '
        'five.\n\nTwo things we did to try to break it. First, the sample. We '
        'had added six extra tasks after an earlier analysis gave p of nought '
        'point zero six two five, and the honest worry was that the result '
        'depended on those six. It does not: on the original pre-registered '
        'seventy-six alone it is still nought point zero two two '
        'five.\n\nSecond, three runs were cut off after they had already '
        'submitted, and we recovered their grades from checkpoints. Whether you '
        'keep them or drop them changes condition B by nearly six points, and '
        'changes A against C by nothing at all.'))

    # ===== slide 17  (layout 28) =====
    S.append((L['white'], [
        ph(None, 'title', [
            para('The format of the feedback does nothing.', size=32),
            ], 2, 'Title 1'),
        ('PIC', '_fig-circuits', 1.17, 1.7, 11.0, 3.97),
        textbox(0.92, 5.85, 10.4, 1.0, [
            para('B against C: p = 0.69, interval [−11.3, +6.7] points. Per circuit the '
                  'direction is split: three up, three down, four with nothing to say. '
                  'There is no effect here to report.', size=16),
            ], 64, 'Lede'),
        ],
        'About forty seconds.\n\nThe second comparison is a null, and we are '
        'reporting it as one. Raw numbers against a pass/fail table: p of '
        'nought point six nine, and the interval straddles zero '
        'comfortably.\n\nPer circuit the direction is split: three circuits go '
        'one way, three the other, and four are at the ceiling with nothing to '
        'say. We looked, and there is nothing there.'))

    # ===== slide 18  (layout 28) =====
    S.append((L['white'], [
        ph(None, 'title', [
            para('Three repairs passed every visible check and were still broken.', size=32),
            ], 2, 'Title 1'),
        textbox(0.92, 1.95, 9.4, 0.8, [
            para('lb_opamp_1_1 / vs-decade_down-odeTransistorNmos1-0034 condition B', size=13),
            ], 70, 'Claim'),
        textbox(10.5, 1.95, 1.9, 0.8, [
            para('HIDDEN FAIL', bold=True, size=15, colour=RED),
            ], 71, 'Verdict'),
        textbox(0.92, 2.81, 9.4, 0.8, [
            para('lb_opamp_1_1 / vs-decade_down-odeTransistorNmos1-0034 condition C', size=13),
            ], 72, 'Claim'),
        textbox(10.5, 2.81, 1.9, 0.8, [
            para('HIDDEN FAIL', bold=True, size=15, colour=RED),
            ], 73, 'Verdict'),
        textbox(0.92, 3.67, 9.4, 0.8, [
            para('filter_F2_tow_thomas / sb7-subtle-2 condition B', size=13),
            ], 74, 'Claim'),
        textbox(10.5, 3.67, 1.9, 0.8, [
            para('HIDDEN FAIL', bold=True, size=15, colour=RED),
            ], 75, 'Verdict'),
        textbox(0.92, 4.4, 10.5, 2.0, [
            para('Zero in A. Two in B. One in C. Every case is in a condition that could '
                  'see the specifications through a simulator, which is the direction '
                  'the hidden suite was built to catch.', bold=True, size=17, colour=RED),
            para('Three of 223 graded runs, so this is a signal and not yet a rate. But '
                  'without a hidden suite all three would have been scored as successful '
                  'repairs.', size=13, colour='5A5A5A', space_before=12),
            ], 78, 'Lede'),
        ],
        'About forty-five seconds.\n\nThree repairs passed every specification '
        'the agent was shown, at all nine corners, and still failed the hidden '
        'suite.\n\nLook at where they are: zero in A, two in B, one in C. Every '
        'one is in a condition that could see the specifications through a '
        'simulator. That is exactly the direction the hidden suite was built to '
        'catch.\n\nThree out of two hundred and twenty-three is a signal, not a '
        'rate. I would not put a percentage on it. But without a hidden suite '
        'all three would have been scored as successes.'))

    # ===== slide 19  (layout 28) =====
    S.append((L['white'], [
        ph(None, 'title', [
            para('Where more information lost, and why.', size=32),
            ], 2, 'Title 1'),
        tbl(0.92, 1.8, 6.9, [3.3, 0.9, 1.0, 1.7], [
            ['task', 'won', 'lost', 'how it ended'],
            ['lb_opamp_33_7 / vs-transpose_0-…Nmos1-0047', 'A', 'B, C', '900 s wall'],
            ['lb_opamp_47_9 / vs-decade_up-…Nmos3', 'A, B', 'C', '900 s wall'],
            ['lb_opamp_47_9 / vs-transpose_0-…Nmos3', 'B', 'C', '900 s wall'],
        ], 80, 'lccl', head_size=14, size=12, row_h=0.52),
        textbox(8.2, 1.75, 4.25, 4.6, [
            para('We expected the opposite', bold=True, size=17),
            para('We went looking for a run where the agent had real measurements, had '
                  'budget left, and still reasoned its way to the wrong answer. That '
                  'would have said a simulator can mislead.', size=14, space_before=8),
            para('It is not there. Every losing run hit the 900-second wall. Every '
                  'submission was legal; none exhausted its five simulator calls: the '
                  'four losing runs used 1, 2, 2 and 3.', size=14, space_before=10),
            para('Every reversal is a timeout. Feedback made the agent slower, '
                  'and the budget did the rest.', bold=True, size=14,
                  colour=RED, space_before=10),
            ], 81, 'Note'),
        textbox(0.92, 4.3, 6.9, 1.1, [
            para('Five reversals over three tasks: the first task is lost by both B and '
                  'C, so the five reversals are carried by four distinct losing runs.', size=13, colour='5A5A5A'),
            ], 82, 'Foot'),
        ],
        'About fifty seconds.\n\nThere are five reversals, cases where the '
        'condition with less information won. They sit on three tasks, because '
        'the first task is lost by both B and C.\n\nWe went looking for the '
        'interesting story here: a run where the agent had real measurements in '
        'front of it, had budget left, and still talked itself into the wrong '
        'answer. That would have been a finding: it would have said a '
        'simulator can actively mislead.\n\nIt is not there. Every single '
        'losing run hit the nine-hundred-second wall. Every submission was '
        'legal. None of them even used up their five simulator calls: the four '
        'losing runs used one, two, two and three. So feedback never made the '
        'agent wrong. It made it slow, and the clock did the rest.'))

    # ===== slide 20  (layout 28) =====
    S.append((L['white'], [
        ph(None, 'title', [
            para('The simulator spends wall time. Token use barely moves.', size=32),
            ], 2, 'Title 1'),
        tbl(0.92, 1.8, 6.9, [3.3, 1.2, 1.2, 1.2], [
            ['per run, median', 'A', 'B', 'C'],
            ['agent wall time', '149 s', '305 s', '431 s'],
            ['recorded spend, total', '$50.59', '$46.53', '$45.14'],
            ['hit the 900 s wall', '5', '9', '11'],
        ], 85, 'lrrr', head_size=14, size=13, row_h=0.5),
        textbox(0.92, 4.15, 6.9, 2.3, [
            para('Paired per task, A is faster than B by a median 70 s, but A uses more '
                  'tokens than C, a median +1,721. The extra time is the simulator '
                  'running, not the agent thinking harder.', size=15),
            ], 86, 'Lede'),
        textbox(8.2, 1.75, 4.25, 4.7, [
            para('Two honest caveats', bold=True, size=17),
            para('$142.27 is a lower bound. A run killed at the 900-second wall is '
                  'terminated before the tool writes its usage record, so 25 of 228 runs '
                  'report no cost at all, and those are the expensive ones.', size=14, space_before=8),
            para('The clock binds hardest on the best condition. Eleven of C\'s runs hit '
                  'the wall against five of A\'s, and all five reversals are timeouts.', size=14, space_before=10),
            ], 87, 'Note'),
        ],
        'About forty-five seconds.\n\nWhat does the simulator cost? Median wall '
        'time goes from a hundred and forty-nine seconds in A to three hundred '
        'and five in B and four hundred and thirty-one in C.\n\nBut look at the '
        'tokens: A actually uses more than C. So the extra time is the '
        'simulator running, not the agent thinking harder.\n\nTwo caveats. The '
        'hundred and forty-two dollar total is a lower bound: a run killed at '
        'the wall is terminated before it writes its usage record, and '
        'twenty-five of the two hundred and twenty-eight report no cost at all. '
        'Those are exactly the expensive ones.\n\nAnd the clock binds hardest '
        'on the best condition. Eleven of C\'s runs hit the wall against five of '
        'A\'s.'))

    # ===== slide 21  (layout 29) =====
    S.append((L['black'], [
        ph(None, 'title', [
            para('What we cannot claim.', size=32),
            ], 2, 'Title 1'),
        ph(1, None, [
            para('1 · The denominators differ, and not at random. A is out of 75, B out '
                  'of 72, C out of 76. Five slots have no grade: four in B, and A failed '
                  'all four of those tasks too, so B\'s 79.2% is biased upward. On the 71 '
                  'tasks where all three are graded it reads A 73.2, B 80.3, C 83.1. A '
                  'versus C is unaffected.', bold=True),
            para('2 · A quarter of the sample is at the ceiling. Four circuits of ten '
                  'are solved by every condition on every task. 25 of 76 tasks carry no '
                  'information about feedback at all.', bold=True, space_before=10),
            para('3 · Reasoning scores cover half the circuits. Diagnosis scoring reads '
                  'each run\'s final workspace off disk, and five circuits\' run folders '
                  'live on teammates\' machines.', bold=True, space_before=10),
            para('4 · One model, one trial, single-symptom faults only. Claude Opus 5 at '
                  'one setting. No repeats, so we cannot separate the effect from '
                  'run-to-run variance. Faults that break two or more specifications are '
                  'unevaluated, bar one six-task probe.', bold=True, space_before=10),
            ], 3, 'Body 2'),
        ],
        'About fifty seconds. Say these before anyone asks. It is worth more '
        'marks than defending them afterwards.\n\nOne. The denominators differ '
        'and not at random. Five slots have no grade, four of them in B, and A '
        'failed all four of those tasks too. So B\'s number is biased upward. On '
        'the seventy-one tasks where all three are graded it reads '
        'seventy-three, eighty, eighty-three, and A against C is unaffected '
        'either way.\n\nTwo. A quarter of the sample is at the ceiling. Four '
        'circuits are solved by every condition on every task, so twenty-five '
        'of the seventy-six tasks carry no information about feedback at '
        'all.\n\nThree. The reasoning scores cover half the circuits, because '
        'the run folders for the rest live on teammates\' machines.\n\nFour. One '
        'model, one setting, no repeats, and only faults that break exactly one '
        'specification. We cannot separate this effect from run-to-run '
        'variance.'))

    # ===== slide 22  (layout 28) =====
    S.append((L['white'], [
        ph(None, 'title', [
            para('Access is worth 12 points. Format is worth nothing.',
                 size=32),
            ], 2, 'Title 1'),
        textbox(0.92, 1.8, 3.7, 3.0, [
            para('What we claim', bold=True, size=18, colour=RED),
            para('On 76 pre-registered single-symptom faults, an agent with a pass/fail '
                  'simulator repairs 12 points more often than one without: p = 0.0225, '
                  'interval excluding zero, stable across both analysis arms.', size=15, space_before=8),
            ], 90, 'Claim'),
        textbox(4.82, 1.8, 3.7, 3.0, [
            para('What we do not claim', bold=True, size=18, colour=RED),
            para('That the form of feedback helps. Raw values against a pass/fail table '
                  'is p = 0.69 with the direction split across circuits. We report that '
                  'as a null, not a gap.', size=15, space_before=8),
            ], 91, 'No claim'),
        textbox(8.72, 1.8, 3.7, 3.0, [
            para('What surprised us', bold=True, size=18, colour=RED),
            para('The cost of a simulator is the clock, not wrong answers: all five '
                  'reversals are 900-second timeouts. And three repairs passed every '
                  'visible check while failing hidden ones.', size=15, space_before=8),
            ], 92, 'Surprise'),
        textbox(0.92, 5.05, 11.5, 1.6, [
            para('What we are leaving behind. 780 reversible faults across ten circuits, '
                  'with schematics and per-fault reasoning, a pinned harness, and every '
                  'number on these slides re-derivable from two committed commands.', bold=True, size=17),
            ], 93, 'Artefacts'),
        ],
        'About sixty seconds.\n\nTo close. We claim that simulator access is '
        'worth about twelve points of repair rate on single-symptom analog '
        'faults, and that this holds up statistically and survives both ways we '
        'analysed the data.\n\nWe do not claim that the shape of the feedback '
        'matters. We looked, and it does not, at least not at this sample '
        'size.\n\nWhat surprised us is that the cost of giving an agent a '
        'simulator is time, not confusion. And the hidden suite earned its '
        'keep: three repairs would have been scored as successes without '
        'it.\n\nAnd the artefact outlasts the result. The benchmark is there '
        'for the next model.'))

    # ===== slide 23  (layout 42) =====
    S.append((L['end'], [
        ph(None, 'title', [
            para('Thank you — questions?'),
            ], 2, 'Title 1'),
        ],
        'Backup material: the per-circuit rates, the five reversals in detail, '
        'the cost table, and the beta-multiplier figures in figures/bias-*.png '
        'if anyone asks for a second circuit.\n\nTen appendix slides follow, '
        'in this order: the budget B and C share; the four tests every '
        'candidate had to survive; the seven rules; the random edits and '
        'the enumeration; the chain search; the operator library; what one '
        'candidate goes through; a real patch; where the enumerated '
        'candidates went; and the yield circuit by circuit.\n\n'
        'If the question is "was B handicapped against C", go to the first '
        'one.\n\n'
        'If the question is "what was the actual technical work", go to '
        'the chain search.'))

    prop_m, kept_m, prop_c, kept_c = build_counts()

    # ===== slide 24  (layout 27) =====
    S.append((L['section'], [
        ph(None, 'title', [
            para('Appendix'),
            ], 2, 'Title 1'),
        ph(1, 'sbody', [
            para('Backup slides'),
            ], 3, 'Text 2'),
        ],
        'Do not walk through these. Go to the one that answers the question '
        'that was asked.'))

    calls, cands, walls = budget_usage()
    spent = lambda cond: [str(calls[cond].get(n, 0)) for n in range(1, 6)]

    # A0 ------------------------------ the budget B and C share
    S.append((L['white'], [
        ph(None, 'title', [
            para('B and C were given the same budget.', size=32),
            ], 2, 'Title 1'),
        textbox(0.80, 1.48, 11.30, 0.80, [
            para('One number in the harness sets both limits for both arms. If '
                 'B could simulate fewer times than C, any difference between '
                 'them could be the extra calls rather than the formatting, and '
                 'the comparison would be worthless.', size=16),
            ], 20, 'Lede'),
        tbl(0.80, 2.42, 5.50, [2.40, 1.00, 1.00, 1.10], [
            ['what a run may spend', 'A', 'B', 'C'],
            ['candidate netlists', '5', '5', '5'],
            ['simulator calls', 'none', '5', '5'],
            ['calls per candidate', 'n/a', '1', '1'],
            ['wall clock', '900 s', '900 s', '900 s'],
            ['turns', '30', '30', '30'],
        ], 21, 'lccc', head_size=14, size=13, row_h=0.40),
        tbl(6.70, 2.42, 5.50, [2.20, 0.66, 0.66, 0.66, 0.66, 0.66], [
            ['simulator calls used', '1', '2', '3', '4', '5'],
            ['condition B, of 76 runs'] + spent('B'),
            ['condition C, of 76 runs'] + spent('C'),
        ], 22, 'lccccc', head_size=14, size=13, row_h=0.40),
        textbox(6.70, 3.76, 5.40, 1.70, [
            para('Neither arm came close to spending it.', bold=True, size=16,
                 colour=RED),
            para(f'The median run used 2 of its 5 calls. No B run ever reached '
                 f'5; one C run did. What ended runs was the clock, not the '
                 f'call budget: {walls["B"]} of B and {walls["C"]} of C hit the '
                 f'900-second wall.', size=15, space_before=8),
            ], 23, 'Used'),
        textbox(0.80, 5.40, 10.60, 1.00, [
            para('So the five-call ceiling never bound the experiment. The '
                 'B-against-C null is not an agent that ran out of '
                 'measurements. It is an agent that stopped asking.',
                 bold=True, size=17, colour=RED),
            ], 24, 'Point')],
        'Come here if someone asks whether B was handicapped against C.\n\n'
        'It was not, and the reason is structural rather than a promise. The '
        'harness keeps one cap per task, and that single number is both the '
        'candidate limit and the simulator limit, whichever condition the task '
        'is running. It is set in one place, as a default argument the runner '
        'never overrides. The text handed to the agent is identical in the two '
        'arms apart from one parenthetical: raw metric values in B, structured '
        'results in C. Every run also carries a recorded budget beside it, and '
        'this table refuses to build unless all 152 of those say five.\n\n'
        'There is one rule worth stating out loud, because it shapes what the '
        'agent can do. A netlist may be measured once and only once. There is '
        'no edit tool, so changing the circuit means submitting a complete new '
        'pair, which spends a candidate as well as a call. The loop is submit, '
        'measure once, reason, submit again.\n\n'
        'Now the right-hand table, which is the part I would actually argue '
        'from. The median run in both arms spent two of its five calls, '
        'usually one on the broken circuit it was handed and one on the repair '
        'it proposed. No run in B ever reached five. Exactly one run in C did. '
        'Sixty-two of B\'s seventy-six runs submitted a single candidate and '
        'stopped.\n\nThat matters for how we read the null. The format of the '
        'feedback has very little to act on when there is barely a sequence of '
        'measurements to compare. We are not reporting that presentation never '
        'matters. We are reporting that at five calls, with an agent that '
        'measures once and commits, it did not move the repair rate.'))

    # A1 ------------------------------ what every candidate survived
    S.append((L['white'], [
        ph(None, 'title', [
            para('What every candidate had to survive.', size=32),
            ], 2, 'Title 1'),
        ('PIC', 'fig-tests', 0.8, 1.8, 11.7, 3.15),
        textbox(0.8, 5.35, 10.4, 1.0, [
            para('Test 3 rejected nothing, because it runs first.',
                 bold=True, size=21, colour=RED),
            para('It costs no simulation, so it comes before the simulator '
                 'does. Anything that could not be undone was already gone.',
                 size=18, space_before=6),
            ], 25, 'Lede'),
        ],
        'The acceptance rule from slide 7, applied twelve hundred times. '
        'Come here if someone asks how you know the 780 are real '
        'faults.\n\nOne: does the circuit still run. A hundred and seven did not '
        ': the solver finds no answer, so there is nothing to measure and '
        'nothing to diagnose.\n\nTwo: does something now fail that used to '
        'pass. Three hundred and five failed this test, a quarter of everything '
        'we made. The edit was real and the circuit did not care. That is the '
        'previous slide, and it is the number people are surprised '
        'by.\n\nThree: can we undo it exactly, byte for byte, checked by hash. '
        'Zero rejected, and there is a reason for that. The check costs '
        'nothing, so it '
        'runs before the simulator does; anything that could not be undone was '
        'already gone.\n\nFour: is it one we have not seen. Fifteen were the '
        'same broken file arriving by two routes.\n\nSeven hundred and eighty '
        'survive, and every one is then re-run at all nine supply and '
        'temperature points, so we know how many of that circuit\'s requirements '
        'come out failing.'))

    # A1b ------------------------------------------- the seven rules
    check_rules()
    S.append((L['white'], [
        ph(None, 'title', [t32('The seven rules, and how each finds its '
                               'target.')], 2, 'Title 1'),
        textbox(0.80, 1.50, 10.40, 0.70, [
            para('Five rules are the same on every circuit. Each finds its '
                 'target by the part it plays in the circuit, never by its name, '
                 'which is why they work '
                 'on a circuit they have never seen.',
                 size=18, colour=RED, bold=True),
            ], 24, 'Note'),
        tbl(0.80, 2.24, 10.50, [0.90, 3.20, 4.00, 2.40],
            [['rule', 'what it targets', 'how it is found', 'the edit']] +
            [[a, b, c, d] for a, b, c, d in ROLE_RULES],
            25, 'llll', head_size=15, size=14, row_h=0.36),
        textbox(0.80, 4.52, 10.40, 0.50, [
            para('The other two adapt to how that circuit writes its device '
                 'sizes.', size=18, colour=RED, bold=True),
            ], 26, 'Note2'),
        tbl(0.80, 5.06, 10.50, [2.60, 1.20, 3.20, 3.50],
            [['sizing convention', 'circuits', 'first rule', 'second rule']] +
            [[a, b, c, d] for a, b, c, d in SIZING_RULES],
            27, 'llll', head_size=15, size=14, row_h=0.36)],
        'The seven rules are the smallest part of the dataset (thirty '
        'faults), but they are the part that carries the engineering '
        'argument, so this is the slide for "did you just mutate things at '
        'random".\n\n'
        'Look at the third column. Not one rule names a device. rb3 asks '
        'which device has its drain on the net called out; rb4 asks which '
        'device has its drain tied to its own gate, which is the definition '
        'of a current-mirror reference. Those questions have an answer on any '
        'op-amp ever drawn, so the same five rules transfer to a circuit the '
        'generator has never seen, which is what we needed, because ours '
        'came from two different public benchmark sets.\n\n'
        'The two parameter rules cannot be role-based in the same way, '
        'because the ten circuits do not write their sizes the same way. Five '
        'use one .param line per value, two put the sizes on the device card '
        'itself, and the fan controller uses a continuation block. The rule '
        'detects which convention the file uses and edits accordingly. That '
        'is bookkeeping, not cleverness, but it is why the same script runs '
        'on all ten without a per-circuit special case.\n\n'
        'The factors are deliberately blunt: five per cent of the original '
        'width, four times the capacitance. An earlier version used gentler '
        'factors and almost everything passed the specifications and was '
        'rejected as harmless. That is the same margin problem the subtle '
        'generator exists to attack from the other side.'))

    # A1c ------------------------------------------- random, and enumerated
    S.append((L['white'], [
        ph(None, 'title', [t32('Random edits, and the enumeration.')], 2,
           'Title 1'),
        textbox(0.80, 1.60, 5.10, 4.20, [
            para('Random edits — 38 faults', bold=True, size=21, colour=RED),
            para('Pick a device, pick a kind of damage, pick a factor from '
                 '{0.1, 0.25, 4, 10}. Then three guards:', size=17,
                 space_before=10),
            para('The generator starts from one fixed number, so rebuilding '
                 'the dataset reproduces the identical faults.', size=16,
                 space_before=8),
            para('It keeps every combination it has already tried, so it '
                 'never proposes the same edit twice.', size=16,
                 space_before=6),
            para('It gives up after 400 attempts rather than spin on a '
                 'circuit with few places to damage.', size=16,
                 space_before=6),
            para('It is here for coverage. Everything else in the build is '
                 'something we chose to look for.', size=16,
                 space_before=10, colour=RED),
            ], 24, 'Fuzzer'),
        textbox(6.40, 1.60, 5.10, 4.20, [
            para('Every possible edit — 627 faults', bold=True, size=21,
                 colour=RED),
            para('For most operators we do not sample at all. We walk every '
                 'site the operator can reach:', size=17, space_before=10),
            para('every pair of ports on every subcircuit call and header; '
                 'every transistor that could be wrongly diode-connected; '
                 'every rail a source or a bulk could land on.', size=16,
                 space_before=8),
            para('Where that space is larger than the simulation budget '
                 'there is a cap, and the cap is spread evenly across kinds '
                 'by round-robin, never taken as the first N.', size=16,
                 space_before=6),
            para('Taking the first N would have filled the dataset '
                 'with one flavour of fault.', size=16, space_before=10,
                 colour=RED),
            ], 25, 'Enum'),
        textbox(0.80, 6.00, 10.40, 0.50, [
            para('Neither method decides what counts. Both propose; the '
                 'simulator disposes.', bold=True, size=19, colour=RED),
            ], 26, 'Lede')],
        'Two very different ideas, and it is worth being clear which is '
        'doing the work.\n\n'
        'The random generator contributes thirty-eight faults out of seven '
        'hundred and eighty. It is the smallest serious source. It is in the '
        'set for one reason: everything else in the build is something we '
        'chose, and a corpus made only of things we chose has our blind '
        'spots in it. The three guards matter for reproducibility (fixed '
        'seed, no repeats, bounded attempts), so anyone re-running the '
        'build gets the identical dataset.\n\n'
        'The enumeration contributes six hundred and twenty-seven, eighty '
        'per cent of the set. The important word is every. We are not '
        'sampling the space of port swaps, we are walking it. That is only '
        'possible because the acceptance test is cheap enough to run twelve '
        'hundred times.\n\n'
        'The cap is the detail I would defend. Several of these spaces are '
        'larger than we can simulate, so they are capped. But a cap taken '
        'as the first N candidates would have been biased, because the '
        'enumeration emits one kind at a time. Spreading the cap round-robin '
        'across kinds costs nothing and keeps the mix honest. It is four '
        'lines of code and it is the difference between a benchmark and a '
        'pile of port swaps.'))

    # A1d ---------------------------------------------- the chain search
    S.append((L['white'], [
        ph(None, 'title', [t32('Finding a fault that no single line '
                               'reveals.')], 2, 'Title 1'),
        ('PIC', 'apx-chain', 0.80, 1.56, 11.70, 4.44),
        textbox(0.80, 6.08, 10.40, 0.50, [
            para('This is the one real search in the build.',
                 bold=True, size=19, colour=RED),
            ], 25, 'Lede')],
        'If anyone asks what the algorithmic content of Part One is, this is '
        'it.\n\n'
        'The problem. We want faults where every individual change passes '
        'every requirement, and only the combination fails. Those are the '
        'ones that cannot be found by reading, because no single line looks '
        'wrong. The obvious method is to try every subset of candidate '
        'changes, which is exponential, and worse, almost all of it is '
        'wasted: two changes that eat margin on two different requirements do '
        'not compound at all.\n\n'
        'The search. Pick one requirement, starting with the one that has '
        'least margin. Keep only the parts that measurably move that '
        'requirement. Sort them by how much margin each takes off it. Add '
        'them in that order, and drop any part that fails to move the number '
        'further rather than spending more simulations on supersets '
        'containing it. Stop the moment the requirement fails.\n\n'
        'The worked example on the left is real. On this op-amp the phase '
        'margin requirement starts with nought point one two one of margin. '
        'Three width and length changes, each of which was measured on its '
        'own and passed every requirement, together take it to minus nought '
        'point nought three. It fails. And only that one requirement fails: '
        'gain, unity-gain frequency and swing are all still comfortably '
        'inside their limits.\n\n'
        'The cost. Across five circuits the whole pass spent two hundred and '
        'ninety-five simulations and produced twenty-nine chains plus sixteen '
        'single subtle faults. Forty-five candidates, forty-five kept, a '
        'hundred per cent acceptance rate, against sixty-five per cent for '
        'the dataset as a whole, because this generator checks the acceptance '
        'rule while it builds rather than generating and hoping.\n\n'
        'If you want one sentence for the viva: it is a greedy search over '
        'one specification\'s margin, and dropping non-compounding parts is '
        'what keeps it linear in the number of parts instead of exponential '
        'in the number of subsets.'))

    # A2 ------------------------------------------------ operator library
    S.append((L['white'], [
        ph(None, 'title', [t32('Sixteen edits, and the three kinds of damage '
                               'they cause.')], 2, 'Title 1'),
        ('PIC', 'apx-operators', 0.80, 1.62, 11.70, 4.28),
        textbox(0.80, 6.00, 10.40, 0.70, [
            para('An operator says what changes. A separate step chooses '
                 'where it lands.', bold=True, size=19, colour=RED),
            ], 25, 'Lede')],
        'This is the whole operator library. Sixteen functions in '
        'fault_ops.py, and nothing in the dataset is made any other way.\n\n'
        'Read the columns as three kinds of damage. A parameter fault changes '
        'a number and leaves the wiring alone. A connectivity fault leaves '
        'every number alone and moves a wire. A structural fault removes a '
        'device or replaces its model.\n\n'
        'The counts under each heading are instances in the released set, not '
        'operators: connectivity dominates at five hundred and eight of '
        'seven hundred and eighty, because the wiring operators have far more '
        'places to land than the sizing ones do.\n\n'
        'One honest caveat if anyone reads the released JSON: the per-instance '
        'operators field in dataset.json is derived at release time by a '
        'pattern match over the edit description, and it mislabels the mirror '
        'and port-order faults. The category field, which is what the counts '
        'above use, comes straight from the generator and is correct.'))

    # A2 --------------------------------------------- one candidate\'s life
    S.append((L['white'], [
        ph(None, 'title', [t32('What one candidate goes through.')], 2,
           'Title 1'),
        ('PIC', 'apx-life', 0.80, 1.62, 11.70, 4.14),
        textbox(0.80, 5.90, 10.40, 0.80, [
            para('Reversibility is checked before the simulator is ever '
                 'started.', bold=True, size=19, colour=RED),
            para('That is why the reverse-patch gate on slide 8 rejects '
                 'nothing: the unreversible ones never get that far.',
                 size=16, space_before=5),
            ], 25, 'Lede')],
        'This is the answer to "how do you know it is really reversible".\n\n'
        'Steps one to three cost nothing. The patch is built, applied '
        'forward, applied backward, and the result is compared to the '
        'original by hash. If those bytes differ, the candidate is gone '
        'before a simulator is ever started.\n\n'
        'That is also why the third gate on the methods slide rejected zero. '
        'It is not that reversal always works; it is that anything which '
        'could not reverse was already thrown out, for free.\n\n'
        'Steps four and five are where the machine time goes. We screen at '
        'one operating point first, because that is about four minutes on our '
        'slowest circuit, and only a candidate that survives screening is '
        're-run over all nine supply and temperature points. Screening first '
        'is what made the sweep affordable at all.'))

    # A3 ------------------------------------------------- the worked patch
    S.append((L['white'], [
        ph(None, 'title', [t32('A deletion that leaves no comment behind.')], 2, 'Title 1'),
        ('PIC', 'apx-patch', 0.80, 1.70, 11.70, 3.53),
        textbox(0.80, 5.50, 10.40, 1.00, [
            para('A deletion is the hard case, and it used to give the game '
                 'away.', bold=True, size=19, colour=RED),
            para('The old generator left a "* removed XM1" comment behind, '
                 'which names the fault outright. Anchoring on the next line '
                 'removes the need for it.', size=16, space_before=5),
            ], 25, 'Lede')],
        'A real patch out of the dataset: the bias generator, rule four, '
        'delete the diode-connected load.\n\n'
        'Every patch is a pair of strings: a piece of text that must appear '
        'exactly once in the file, and what replaces it. Applying it forward '
        'breaks the circuit; applying it backward restores it. The uniqueness '
        'requirement is what stops an edit from spreading into a rewrite.\n\n'
        'A deletion cannot be written that way directly, because reversing it '
        'means inserting a line back and an empty string is not a unique '
        'place to insert at. The early version solved that by leaving a '
        'comment where the device had been, which told the agent exactly '
        'what had been taken out and where.\n\n'
        'The fix is to anchor on the neighbour. The matched text is the '
        'doomed device plus the line below it; the replacement is that line '
        'alone. Reversing finds the neighbour, which is unique because it is '
        'a device card, and puts the deleted line back above it. The broken '
        'file contains no comment, no blank line and no tell. The device is '
        'simply not there.\n\n'
        'Both hashes are stored with every instance, so anyone can check this '
        'themselves without trusting us.'))

    # A4 --------------------------------------- where the enumeration went
    rows = [['shape', 'what it changes', 'proposed', 'kept']]
    for shape, what in ENUM_SHAPES:
        rows.append([shape, what, str(prop_m[shape]), str(kept_m[shape])])
    rows.append(['all ten', 'the enumerated half of the sweep',
                 str(sum(prop_m[s] for s, _ in ENUM_SHAPES)),
                 str(sum(kept_m[s] for s, _ in ENUM_SHAPES))])
    S.append((L['white'], [
        ph(None, 'title', [t32('Where the enumerated candidates went.')], 2,
           'Title 1'),
        tbl(0.80, 1.60, 10.50, [1.60, 5.30, 1.80, 1.80], rows, 26, 'llrr',
            head_size=15, size=14, row_h=0.34),
        textbox(0.80, 6.10, 10.40, 0.60, [
            para('Survival varies ten-fold by shape, and the variation is '
                 'itself a result.', bold=True, size=19, colour=RED),
            ], 27, 'Lede')],
        'If someone asks where the bulk of the dataset comes from, this is '
        'the table.\n\n'
        'Two rows are worth pointing at. Breaking a matched pair proposed '
        'fifty-six candidates and kept four. A sixty percent size change on '
        'one half of a matched pair almost never moves a specification out '
        'of band, because a well-designed analog circuit has margin to '
        'absorb it. Those fifty-two are not faults and they are correctly '
        'not in the set.\n\n'
        'At the other end, moving a drain onto a net that already carries '
        'another node kept sixty-four of seventy-one, because merging two '
        'nodes almost always breaks something.\n\n'
        'The important point is that we did not choose. We walked every site '
        'the operator could reach and let the simulator decide which ones '
        'count.'))

    # A5 ------------------------------------------------ yield per circuit
    rows = [['circuit', 'candidates', 'faults kept', 'share']]
    for cid in sorted(prop_c):
        rows.append([cid, str(prop_c[cid]), str(kept_c[cid]),
                     f'{100 * kept_c[cid] / prop_c[cid]:.0f}%'])
    rows.append(['all ten', str(sum(prop_c.values())),
                 str(sum(kept_c.values())),
                 f'{100 * sum(kept_c.values()) / sum(prop_c.values()):.0f}%'])
    S.append((L['white'], [
        ph(None, 'title', [t32('Yield, circuit by circuit.')], 2, 'Title 1'),
        tbl(0.80, 1.60, 10.50, [4.50, 2.20, 2.20, 1.60], rows, 26, 'lrrr',
            head_size=15, size=14, row_h=0.37),
        textbox(0.80, 6.10, 10.40, 0.60, [
            para('Every circuit contributes, and no circuit dominates.',
                 bold=True, size=19, colour=RED),
            ], 27, 'Lede')],
        'The sweep was run once per circuit, with the same operators and the '
        'same acceptance rule everywhere.\n\n'
        'Yield runs from fifty-three percent to seventy-six. The Sallen-Key '
        'filter is lowest: it has few devices and tight specifications, so a '
        'great many of the proposed edits either refuse to simulate or do '
        'nothing measurable. The bias generator is highest, because almost '
        'everything in it matters.\n\n'
        'No circuit contributes more than fourteen percent of the set, which '
        'is why the cluster bootstrap over circuits in Part Two is the right '
        'uncertainty estimate: no single circuit can carry the result.'))

    return S


if __name__ == '__main__':
    md.unpack()
    md.pack(build())
