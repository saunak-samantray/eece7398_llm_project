#!/usr/bin/env python3
"""The final deck: final-deck.pptx's 16 slides, rebuilt on the Northeastern
ECE template, with one worked circuit added.

What changed against presentation/final-deck/final-deck.pptx:
  * every slide now sits on a Northeastern layout, so the typography, the red
    rule and the footer are the template's own;
  * three slides are new — the Sallen-Key filter, the four fault categories
    drawn on it, and the pair that shows a huge edit is not automatically a
    fault;
  * three section dividers and a closing slide carry the talk.

Numbers are unchanged from final-deck.pptx. The figures come from
make_f1_figs.py and make_figures_nu.py; the packing machinery comes from
make_deck.py, so there is one implementation of the template handling.

    python3 make_f1_figs.py      # f1-00 / f1-01 / f1-02
    python3 make_figures_nu.py   # _fig-rates / _fig-circuits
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


def build():
    S = []

    # 1 ----------------------------------------------------------- the cover
    S.append((L['title'], [
        ph(None, 'ctrTitle', [para('Does simulator feedback help an AI '
                                   'repair a broken circuit?')], 2, 'Title 1'),
        ph(1, 'subTitle', [
            para('780 reversible faults in ten analog circuits, and a paired '
                 'three-condition evaluation against them.'),
            para('Saunak Samantray · Pratosh Karthikeyan · Jingshu Yang',
                 space_before=12),
            para('EECE 7398 · Topic 3 · 9 December 2026')], 3, 'Subtitle 2')],
        'Twenty-five seconds. Name the question and move on.\n\n'
        'We built a benchmark of broken analog circuits, and then we used it '
        'to ask one question: when an AI agent is trying to fix a circuit, '
        'how much does it help to let it run a simulator?'))

    # 2 ---------------------------------------------------------- the problem
    S.append((L['two'], [
        ph(None, 'title', [t26('A circuit that runs is not one that works.')],
           2, 'Title 1'),
        ph(1, None, [
            para([('The trap.', {'bold': True}),
                  ('  A netlist with one wrong component still opens, still '
                   'simulates, and still draws curves that look like curves.',
                   {})]),
            para('It fails only when you measure the thing it was built for — '
                 'the gain, the cutoff, the margin — and often only at one '
                 'corner of supply voltage and temperature.', space_before=10),
            para('Nothing in the file says "this is wrong". You have to know '
                 'what the circuit was for.', space_before=10)],
           3, 'Content 2'),
        ph(10, None, [
            para('What a person actually does', bold=True),
            para('1.  Read the spec. What is it supposed to do?',
                 space_before=8),
            para('2.  Read the netlist as a circuit, not as text.'),
            para('3.  Simulate. What fails, and where?'),
            para('4.  Reason back from the symptom to a cause.'),
            para('5.  Check what is always true in a healthy design.'),
            para('6.  Change one thing. Re-simulate. Confirm.'),
            para([('Steps 3 and 6 need a simulator.', {'bold': True})],
                 space_before=12, colour=RED),
            para([('That is what we took away.', {'bold': True})],
                 colour=RED)], 4, 'Content 3')],
        'About a minute.\n\n'
        'Here is what makes analog debugging hard. Change one component in a '
        'netlist and the file is still perfectly valid. It opens, it '
        'simulates, it produces waveforms. Nothing is flagged. The circuit '
        'only misbehaves when you measure the specific thing it was designed '
        'for, and sometimes only when it is cold, or only when the supply is '
        'low.\n\n'
        'On the right is what an engineer actually does. Six steps. Notice '
        'steps three and six: simulate, and confirm. Those are the only two '
        'that need a simulator. Our whole experiment is built on taking them '
        'away and seeing what happens.'))

    # 3 ------------------------------------------------------- the question
    S.append((L['white'], [
        ph(None, 'title', [t32('Three conditions, one task, same agent.')],
           2, 'Title 1'),
        textbox(0.92, 1.80, 3.70, 2.10, [
            para('CONDITION A', bold=True, size=18, colour=RED),
            para('no simulator', size=15, colour=GREY),
            para('Reads the task, the specification and the broken netlist. '
                 'Reasons from the circuit alone.', size=15, space_before=10),
            ], 10, 'Card A'),
        textbox(4.82, 1.80, 3.70, 2.10, [
            para('CONDITION B', bold=True, size=18, colour=RED),
            para('raw measured values', size=15, colour=GREY),
            para('May simulate. Gets the numbers back as measured — gain in '
                 'decibels, a cutoff in hertz.', size=15, space_before=10),
            ], 11, 'Card B'),
        textbox(8.72, 1.80, 3.70, 2.10, [
            para('CONDITION C', bold=True, size=18, colour=RED),
            para('pass / fail table', size=15, colour=GREY),
            para('May simulate. Gets the same run back as a table of '
                 'specifications marked pass or fail.', size=15,
                 space_before=10),
            ], 12, 'Card C'),
        textbox(0.92, 4.15, 10.50, 1.30, [
            para([('A against B or C', {'bold': True, 'colour': RED}),
                  (' measures what a simulator is worth.  ', {}),
                  ('B against C', {'bold': True, 'colour': RED}),
                  (' isolates the shape of the feedback, with the information '
                   'held fixed.', {})], size=17)], 13, 'Lede')],
        'About fifty seconds.\n\n'
        'Three conditions. In A the agent has no simulator at all — it reads '
        'the specification and the broken netlist and has to reason. In B it '
        'can simulate, and it gets the raw numbers back. In C it can simulate '
        'and it gets exactly the same run back, but rendered as a table of '
        'specifications marked pass or fail.\n\n'
        'Two comparisons fall out. A against C tells you what simulator '
        'access is worth. B against C holds the information fixed and changes '
        'only how it is presented, so it tells you whether the shape of the '
        'feedback matters.'))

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
        ('PIC', 'f1-00-reference', 1.17, 1.85, 11.00, 3.00),
        textbox(0.92, 5.05, 5.60, 1.70, [
            para('What it is for', bold=True, size=17),
            para('Let through everything slower than 1 MHz. Block everything '
                 'faster. That is the whole job.', size=15, space_before=6),
            ], 20, 'Why'),
        textbox(6.82, 5.05, 5.60, 1.70, [
            para('What it is made of', bold=True, size=17),
            para('Four resistors, four capacitors, two amplifiers drawn as '
                 'triangles — sealed blocks we never open.', size=15,
                 space_before=6),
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
        'with its corner at one megahertz but tuned differently — the first '
        'gentle, the second peaky — and together they make a fourth-order '
        'Butterworth response. That is a named, textbook shape, and it is '
        'the check that we drew it right: the design equations predict '
        'fifty-six decibels of rejection at five megahertz, and the simulator '
        'measures fifty-five point seven to fifty-six point one across every '
        'corner.'))

    # 6 ------------------------------------------------------- fault types
    S.append((L['white'], [
        ph(None, 'title', [t32('Four kinds of fault, on that same circuit.')],
           2, 'Title 1'),
        ('PIC', 'f1-01-faults', 1.00, 1.62, 10.40, 4.72)],
        'About a hundred seconds — the longest slide in the talk. Take each '
        'box in turn and say the plain-English line first, then the number.\n\n'
        'Top left, parameter. Nothing moves. Every wire is where it was, '
        'every part is still there. One number changed: a ten kilohm resistor '
        'is now two point five kilohm. The filter still works, still filters, '
        'still looks completely healthy — but the corner it cuts at has moved '
        'from nine hundred and ninety-five kilohertz to one thousand one '
        'hundred and fifty-one, and the specification says it has to be '
        'between nine fifty and one thousand fifty. That is the whole fault. '
        'These are the hardest to spot, because nothing is visibly wrong.\n\n'
        'Top right, structural. A part is gone. We deleted the capacitor that '
        'drains to ground in the second stage. Now two things fail: the '
        'corner, and the rejection — with one less capacitor, the filter has '
        'one less way to kill high frequencies, so instead of fifty-six '
        'decibels of rejection at five megahertz you get twenty-seven.\n\n'
        'Bottom left, connectivity. Every part is present and every value is '
        'right. One wire goes to the wrong pin — the amplifier\'s two inputs '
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
        ph(None, 'title', [t32('Changing something is not the same as '
                               'breaking it.')], 2, 'Title 1'),
        ('PIC', 'f1-02-notfault', 0.97, 1.80, 11.40, 2.72),
        textbox(0.92, 4.80, 10.40, 1.90, [
            para('On this one circuit we generated 133 candidate changes and '
                 'kept 71.', bold=True, size=17),
            para('34 were thrown out for exactly this reason: the change was '
                 'real, the netlist still simulated, and every specification '
                 'still passed. 24 more would not simulate at all, and 4 were '
                 'duplicates.', size=15, space_before=8),
            para('Across all ten circuits: 1207 candidates generated, 780 '
                 'kept, 305 thrown out because the circuit did not care.',
                 size=15, space_before=8, colour=RED, bold=True),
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

    # 8 ------------------------------------------------------ 780 and the gates
    S.append((L['white'], [
        ph(None, 'title', [t32('780 faults in ten circuits, verified first.')],
           2, 'Title 1'),
        tbl(0.92, 1.85, 6.70, [4.30, 1.10, 1.30],
            [['what happened to the 1207 candidates', 'count', 'share'],
             ['kept — a real, reversible fault', '780', '65%'],
             ['thrown out — still passed every spec', '305', '25%'],
             ['thrown out — would not simulate', '107', '9%'],
             ['thrown out — duplicate of another change', '15', '1%']],
            5, 'lrr', row_h=0.45),
        textbox(8.05, 1.80, 4.40, 4.70, [
            para('The order matters', bold=True, size=17),
            para('Every circuit passes its full specification at nine '
                 'supply-and-temperature points BEFORE anything is injected. '
                 'So a failure after injection is caused by the fault, not '
                 'inherited from a design that never worked.', size=15,
                 space_before=8),
            para('The 780 that survived', bold=True, size=16, space_before=14),
            para('connectivity 508 · structural 116 · parameter 87 · '
                 'combined 69', size=15),
            para('easy 366 · medium 232 · hard 182', size=15),
            para('780 of 780 patches apply and reverse exactly, re-checked on '
                 'every build.', size=14, space_before=12, colour=RED),
            ], 6, 'Side note')],
        'About fifty-five seconds.\n\n'
        'Ten circuits: five op-amps, a bandgap reference, a bias generator, '
        'two active filters and a fan controller. Seven hundred and eighty '
        'faults.\n\n'
        'The order on the right is the thing I would defend hardest. We '
        'verify the healthy circuit against its full specification at all '
        'nine corners of supply and temperature first, and only then inject. '
        'That is what lets us say a failure is caused by the fault rather '
        'than inherited from a design that never really worked.\n\n'
        'Difficulty is labelled by how far the symptom sits from the cause. A '
        'hard fault is one where exactly one specification fails and '
        'everything else still looks healthy. All seventy-six tasks in the '
        'experiment are hard tier.'))

    # 9 ------------------------------------------------------------- section
    S.append((L['section'], [
        ph(None, 'title', [para('Part 2 — The experiment')], 2, 'Title 1'),
        ph(1, 'sbody', [para('Three conditions, one agent, the same tasks')],
           3, 'Text 2')],
        'Eight seconds.'))

    # 10 ------------------------------------------------------- the harness
    rows = [
        ('tools, all conditions',
         'read_task — the task, the visible specification, the broken netlist '
         'pair.   submit_candidate — a complete netlist pair plus a written '
         'diagnosis.   There is no edit tool.'),
        ('tools, B and C only',
         'simulate — runs the circuit and returns either the raw measured '
         'values (B) or a pass/fail table (C). Same simulation, two '
         'renderings.'),
        ('budget',
         '900 seconds of wall clock · 30 turns · 5 candidate submissions · '
         '5 simulator calls in B and C'),
        ('agent, pinned',
         'claude-opus-5, CLI 2.1.326, effort high, thinking on — recorded '
         'with the binary’s SHA-256 in every result file, and the merge '
         'refuses if two files disagree'),
        ('isolation',
         'Each run gets a fresh workspace and a fresh home directory. No run '
         'can see another’s files, notes or history.'),
    ]
    shapes = [ph(None, 'title', [t32('What the agent can do, and what it '
                                     'costs.')], 2, 'Title 1')]
    yy = 1.80
    for i, (k, v) in enumerate(rows):
        shapes.append(textbox(0.92, yy, 2.70, 1.00,
                              [para(k, size=16, bold=True, colour=RED)],
                              30 + i * 2, 'Key'))
        shapes.append(textbox(3.75, yy, 8.70, 1.00,
                              [para(v, size=15)], 31 + i * 2, 'Value'))
        yy += 0.94
    shapes.append(textbox(0.92, 6.35, 11.50, 0.50, [
        para('The diagnosis is a required argument of submit_candidate, so an '
             'explanation always travels with the repair it belongs to.',
             size=13, colour=GREY)], 48, 'Foot'))
    S.append((L['white'], shapes,
              'About fifty seconds.\n\n'
              'Every condition gets the same two tools: read the task, and '
              'submit a candidate repair. There is deliberately no edit tool '
              '— the agent has to write out the whole netlist it believes in, '
              'which means it cannot stumble into a fix.\n\n'
              'B and C additionally get a simulate tool. It is the same '
              'simulation in both; the only difference is whether the result '
              'comes back as numbers or as a pass/fail table.\n\n'
              'Everything is budgeted and everything is pinned. The model, '
              'the command-line version, the effort setting, and a hash of '
              'the binary go into every result file, and the merge step '
              'refuses to combine two files that disagree about any of it.'))

    # 11 ---------------------------------------------------------- grading
    S.append((L['white'], [
        ph(None, 'title', [t32('Three gates, and the third one is hidden.')],
           2, 'Title 1'),
        textbox(0.92, 1.80, 3.70, 1.70, [
            para('1 · legal', bold=True, size=18, colour=RED),
            para('The submission parses, simulates, and changes only what a '
                 'repair is allowed to change.', size=15, space_before=8),
            ], 50, 'Gate 1'),
        textbox(4.82, 1.80, 3.70, 1.70, [
            para('2 · visible pass', bold=True, size=18, colour=RED),
            para('It meets every specification the agent was shown, at all '
                 'nine supply-and-temperature points.', size=15,
                 space_before=8),
            ], 51, 'Gate 2'),
        textbox(8.72, 1.80, 3.70, 1.70, [
            para('3 · hidden pass', bold=True, size=18, colour=RED),
            para('It also meets a second suite the agent never sees — slew '
                 'rate, supply and common-mode rejection, internal node '
                 'probes.', size=15, space_before=8),
            ], 52, 'Gate 3'),
        textbox(0.92, 3.70, 10.50, 2.20, [
            para([('A verified repair is all three.', {'bold': True,
                                                       'colour': RED}),
                  ('  The hidden suite exists for one reason: an agent shown '
                   'the specifications it is judged on can optimise them '
                   'directly. Without a hidden check we could not tell a '
                   'repair from a specification-shaped guess.', {})], size=17),
            para('Written by a different team member than the visible '
                 'specifications. Known limitation: the hidden suite '
                 'currently shares one simulation run with the visible '
                 'evaluator — the checks are separate, the simulation is not.',
                 size=13, colour=GREY, space_before=12),
            ], 53, 'Lede')],
        'About fifty seconds.\n\n'
        'Grading has three gates. Legal: does it parse, does it simulate, did '
        'it only touch what a repair is allowed to touch. Visible: does it '
        'meet every specification the agent could see, at all nine corners. '
        'Hidden: does it also meet a second suite the agent never saw.\n\n'
        'The third gate is the one worth explaining. If you show an agent the '
        'exact specifications it will be graded on, it can aim at them '
        'directly without ever understanding the circuit. The hidden suite is '
        'how we catch that, and it did catch it — three times.'))

    # 12 ----------------------------------------------------------- the design
    S.append((L['black'], [
        ph(None, 'title', [t32('76 tasks, fixed before anything ran.')],
           2, 'Title 1'),
        ph(1, None, [
            para([('Paired, not pooled.', {'bold': True}),
                  ('  Every task is attempted in all three conditions, so A '
                   'and C are compared on the same 76 faults and circuit '
                   'difficulty cancels.', {})]),
            para([('Sampled in advance.', {'bold': True}),
                  ('  All 76 are hard tier, drawn and frozen before the first '
                   'run. 228 runs = 76 × 3. Three people, ten circuits, one '
                   'harness.', {})], space_before=12),
            para([('Analysed two ways.', {'bold': True}),
                  ('  Exact McNemar on the discordant pairs, and a cluster '
                   'bootstrap that resamples whole circuits.', {})],
                 space_before=12),
            para([('We did not stop when the numbers looked good.', {'bold': True}),
                  ('  Every one of the 228 was attempted. Five slots could '
                   'not be graded — all five cut off by an account limit — '
                   'and they are named in the result file, which refuses to '
                   'call itself complete.', {})], space_before=12),
            ], 3, 'Body 2', body_size=18)],
        'About fifty seconds.\n\n'
        'The design decision that matters most is pairing. Every task is '
        'attempted in all three conditions, so when we compare A against C we '
        'are comparing them on the same seventy-six faults. Circuit '
        'difficulty cancels out.\n\n'
        'The sample was frozen before the first run. Seventy-six hard-tier '
        'faults, drawn in advance. Two hundred and twenty-eight runs.\n\n'
        'And we did not quietly drop anything. Five slots could not be '
        'graded, all five because an account hit a rate limit, and they are '
        'named in the result file — which refuses to describe itself as '
        'complete.'))

    # 13 ------------------------------------------------------------ section
    S.append((L['section'], [
        ph(None, 'title', [para('Part 3 — The result')], 2, 'Title 1'),
        ph(1, 'sbody', [para('228 runs · 76 paired tasks · 223 graded')],
           3, 'Text 2')],
        'Eight seconds.'))

    # 14 ----------------------------------------------------------- headline
    S.append((L['white'], [
        ph(None, 'title', [t32('A simulator raises the repair rate 12 points.')],
           2, 'Title 1'),
        ('PIC', '_fig-rates', 1.17, 1.75, 11.00, 3.71),
        textbox(0.92, 5.70, 11.50, 1.10, [
            para([('A repairs 69.3% of faults, B 79.2%, C 80.3%.  ', {}),
                  ('A against C: p = 0.0225, interval [−23.6, −2.3] points.',
                   {'bold': True, 'colour': RED})], size=17)], 60, 'Lede')],
        'About fifty seconds.\n\n'
        'This is the headline. Condition A, with no simulator, repairs sixty-'
        'nine point three percent of the faults. B repairs seventy-nine point '
        'two, C eighty point three.\n\n'
        'The bars that matter are the first and the last. Twelve points, and '
        'the ninety-five percent interval does not cross zero. The gap that '
        'matters is between having a simulator and not having one.'))

    # 15 ------------------------------------------------------- significance
    S.append((L['white'], [
        ph(None, 'title', [t32('A versus C survives every way we cut it.')],
           2, 'Title 1'),
        tbl(0.92, 1.80, 11.50, [4.60, 2.20, 2.70, 2.00],
            [['comparison', 'difference', '95% bootstrap', 'exact McNemar'],
             ['A vs C — simulator or not', '−12.0 points', '[−23.6, −2.3]',
              'p = 0.0225'],
             ['A vs B', '−7.0 points', '[−14.1, 0.0]', 'p = 0.125'],
             ['B vs C — format only', '−2.8 points', '[−11.3, +6.7]',
              'p = 0.6875']], 61, 'lrrr', row_h=0.50),
        textbox(0.92, 4.15, 5.60, 2.40, [
            para('Pre-registered, not fished', bold=True, size=17),
            para('These are the 76 tasks frozen before any run. We had added '
                 'six more after seeing an earlier p of 0.0625 — the honest '
                 'worry was that the result depended on them. It does not: on '
                 'the original sample alone it is p = 0.0225, and adding the '
                 'extra tasks moves it to 0.0129, in the same direction.',
                 size=14, space_before=8),
            ], 62, 'Note A'),
        textbox(6.82, 4.15, 5.60, 2.40, [
            para('Identical in both arms', bold=True, size=17),
            para('Three runs were cut off after submitting and their grades '
                 'recovered from checkpoints. Keeping or dropping them '
                 'changes condition B by 5.7 points — and changes A versus C '
                 'by nothing at all. Both arms give p = 0.0225.', size=14,
                 space_before=8),
            ], 63, 'Note B')],
        'About sixty seconds. This is the slide a sceptical examiner will '
        'stop you on, so know these two boxes cold.\n\n'
        'A against C: twelve points, interval excluding zero, exact McNemar p '
        'of nought point zero two two five.\n\n'
        'Two things we did to try to break it. First, the sample. We had '
        'added six extra tasks after an earlier analysis gave p of nought '
        'point zero six two five, and the honest worry was that the result '
        'depended on those six. It does not — on the original pre-registered '
        'seventy-six alone it is still nought point zero two two five.\n\n'
        'Second, three runs were cut off after they had already submitted, '
        'and we recovered their grades from checkpoints. Whether you keep '
        'them or drop them changes condition B by nearly six points, and '
        'changes A against C by nothing at all.'))

    # 16 ------------------------------------------------------------- B vs C
    S.append((L['white'], [
        ph(None, 'title', [t32('The format of the feedback does nothing.')],
           2, 'Title 1'),
        ('PIC', '_fig-circuits', 1.17, 1.70, 11.00, 3.97),
        textbox(0.92, 5.85, 10.40, 1.00, [
            para([('B against C: p = 0.69, interval [−11.3, +6.7] points. '
                   'Per circuit the direction is split — three up, three '
                   'down, four with nothing to say.  ', {}),
                  ('There is no effect here to report.',
                   {'bold': True, 'colour': RED})], size=16)], 64, 'Lede')],
        'About forty seconds.\n\n'
        'The second comparison is a null, and we are reporting it as one. '
        'Raw numbers against a pass/fail table: p of nought point six nine, '
        'and the interval straddles zero comfortably.\n\n'
        'Per circuit the direction is split — three circuits go one way, '
        'three the other, and four are at the ceiling with nothing to say. '
        'We looked, and there is nothing there.'))

    # 17 -------------------------------------------------------- overfitting
    shapes = [ph(None, 'title', [t32('Three repairs passed every visible '
                                     'check and were still broken.')],
                 2, 'Title 1')]
    yy = 1.95
    for i, (task, cond) in enumerate([
            ('lb_opamp_1_1 / vs-decade_down-odeTransistorNmos1-0034',
             'condition B'),
            ('lb_opamp_1_1 / vs-decade_down-odeTransistorNmos1-0034',
             'condition C'),
            ('filter_F2_tow_thomas / sb7-subtle-2', 'condition B')]):
        shapes.append(textbox(0.92, yy, 9.40, 0.80,
                              [para([(task, {'size': 13}), ('    ', {}),
                                     (cond, {'bold': True, 'size': 15})],
                                    size=15)], 70 + i * 2, 'Claim'))
        shapes.append(textbox(10.50, yy, 1.90, 0.80,
                              [para('HIDDEN FAIL', size=15, bold=True,
                                    colour=RED, align='r')],
                              71 + i * 2, 'Verdict'))
        yy += 0.86
    shapes.append(textbox(0.92, 4.40, 10.50, 2.00, [
        para([('Zero in A. Two in B. One in C.', {'bold': True,
                                                  'colour': RED}),
              ('  Every case is in a condition that could see the '
               'specifications through a simulator — which is the direction '
               'the hidden suite was built to catch.', {})], size=17),
        para('Three of 223 graded runs, so this is a signal and not yet a '
             'rate. But without a hidden suite all three would have been '
             'scored as successful repairs.', size=13, colour=GREY,
             space_before=12)], 78, 'Lede'))
    S.append((L['white'], shapes,
              'About forty-five seconds.\n\n'
              'Three repairs passed every specification the agent was shown, '
              'at all nine corners, and still failed the hidden suite.\n\n'
              'Look at where they are: zero in A, two in B, one in C. Every '
              'one is in a condition that could see the specifications '
              'through a simulator. That is exactly the direction the hidden '
              'suite was built to catch.\n\n'
              'Three out of two hundred and twenty-three is a signal, not a '
              'rate — I would not put a percentage on it. But without a '
              'hidden suite all three would have been scored as successes.'))

    # 18 ---------------------------------------------------------- reversals
    S.append((L['white'], [
        ph(None, 'title', [t32('Where more information lost — and why.')],
           2, 'Title 1'),
        tbl(0.92, 1.80, 6.90, [3.30, 0.90, 1.00, 1.70],
            [['task', 'won', 'lost', 'how it ended'],
             ['lb_opamp_33_7 / vs-transpose_0-…Nmos1-0047', 'A', 'B, C',
              '900 s wall'],
             ['lb_opamp_47_9 / vs-decade_up-…Nmos3', 'A, B', 'C',
              '900 s wall'],
             ['lb_opamp_47_9 / vs-transpose_0-…Nmos3', 'B', 'C',
              '900 s wall']], 80, 'lccl', row_h=0.52, size=12),
        textbox(8.20, 1.75, 4.25, 4.60, [
            para('We expected the opposite', bold=True, size=17),
            para('We went looking for a run where the agent had real '
                 'measurements, had budget left, and still reasoned its way '
                 'to the wrong answer. That would have said a simulator can '
                 'mislead.', size=14, space_before=8),
            para('It is not there. Every losing run hit the 900-second wall. '
                 'Every submission was legal; none exhausted its five '
                 'simulator calls — the four losing runs used 1, 2, 2 and 3.',
                 size=14, space_before=10),
            para('Feedback never made the agent wrong. It made it slow, and '
                 'the budget did the rest.', size=14, space_before=10,
                 bold=True, colour=RED),
            ], 81, 'Note'),
        textbox(0.92, 4.30, 6.90, 1.10, [
            para('Five reversals over three tasks: the first task is lost by '
                 'both B and C, so the five reversals are carried by four '
                 'distinct losing runs.', size=13, colour=GREY)],
                 82, 'Foot')],
        'About fifty seconds.\n\n'
        'There are five reversals — cases where the condition with less '
        'information won. They sit on three tasks, because the first task is '
        'lost by both B and C.\n\n'
        'We went looking for the interesting story here: a run where the '
        'agent had real measurements in front of it, had budget left, and '
        'still talked itself into the wrong answer. That would have been a '
        'finding — it would have said a simulator can actively mislead.\n\n'
        'It is not there. Every single losing run hit the nine-hundred-second '
        'wall. Every submission was legal. None of them even used up their '
        'five simulator calls — the four losing runs used one, two, two and '
        'three. So feedback never made the agent wrong. It made it slow, and '
        'the clock did the rest.'))

    # 19 --------------------------------------------------------------- cost
    S.append((L['white'], [
        ph(None, 'title', [t32('The simulator doubles the clock, not the '
                               'thinking.')], 2, 'Title 1'),
        tbl(0.92, 1.80, 6.90, [3.30, 1.20, 1.20, 1.20],
            [['per run, median', 'A', 'B', 'C'],
             ['agent wall time', '149 s', '305 s', '431 s'],
             ['recorded spend, total', '$50.59', '$46.53', '$45.14'],
             ['hit the 900 s wall', '5', '9', '11']], 85, 'lrrr',
            row_h=0.50),
        textbox(0.92, 4.15, 6.90, 2.30, [
            para([('Paired per task, A is faster than B by a median ', {}),
                  ('70 s', {'bold': True, 'colour': RED}),
                  (' — but A uses more tokens than C, a median ', {}),
                  ('+1,721', {'bold': True, 'colour': RED}),
                  ('. The extra time is the simulator running, not the agent '
                   'thinking harder.', {})], size=15)], 86, 'Lede'),
        textbox(8.20, 1.75, 4.25, 4.70, [
            para('Two honest caveats', bold=True, size=17),
            para('$142.27 is a lower bound. A run killed at the 900-second '
                 'wall is terminated before the tool writes its usage record, '
                 'so 25 of 228 runs report no cost at all — and those are the '
                 'expensive ones.', size=14, space_before=8),
            para('The clock binds hardest on the best condition. Eleven of '
                 'C’s runs hit the wall against five of A’s — and '
                 'all five reversals are timeouts.', size=14, space_before=10),
            ], 87, 'Note')],
        'About forty-five seconds.\n\n'
        'What does the simulator cost? Median wall time goes from a hundred '
        'and forty-nine seconds in A to three hundred and five in B and four '
        'hundred and thirty-one in C.\n\n'
        'But look at the tokens: A actually uses more than C. So the extra '
        'time is the simulator running, not the agent thinking harder.\n\n'
        'Two caveats. The hundred and forty-two dollar total is a lower '
        'bound — a run killed at the wall is terminated before it writes its '
        'usage record, and twenty-five of the two hundred and twenty-eight '
        'report no cost at all. Those are exactly the expensive ones.\n\n'
        'And the clock binds hardest on the best condition. Eleven of C’s '
        'runs hit the wall against five of A’s.'))

    # 20 ------------------------------------------------------------- limits
    S.append((L['black'], [
        ph(None, 'title', [t32('What we cannot claim.')], 2, 'Title 1'),
        ph(1, None, [
            para([('1 · The denominators differ, and not at random.',
                   {'bold': True}),
                  ('  A is out of 75, B out of 72, C out of 76. Five slots '
                   'have no grade — four in B, and A failed all four of those '
                   'tasks too, so B’s 79.2% is biased upward. On the 71 '
                   'tasks where all three are graded it reads A 73.2, B 80.3, '
                   'C 83.1. A versus C is unaffected.', {})]),
            para([('2 · A quarter of the sample is at the ceiling.',
                   {'bold': True}),
                  ('  Four circuits of ten are solved by every condition on '
                   'every task. 25 of 76 tasks carry no information about '
                   'feedback at all.', {})], space_before=10),
            para([('3 · Reasoning scores cover half the circuits.',
                   {'bold': True}),
                  ('  Diagnosis scoring reads each run’s final workspace '
                   'off disk, and five circuits’ run folders live on '
                   'teammates’ machines.', {})], space_before=10),
            para([('4 · One model, one trial, hard tier only.',
                   {'bold': True}),
                  ('  Claude Opus 5 at one setting. No repeats, so we cannot '
                   'separate the effect from run-to-run variance. Easy and '
                   'medium tiers are unevaluated.', {})], space_before=10),
            ], 3, 'Body 2', body_size=16)],
        'About fifty seconds. Say these before anyone asks — it is worth '
        'more marks than defending them afterwards.\n\n'
        'One. The denominators differ and not at random. Five slots have no '
        'grade, four of them in B, and A failed all four of those tasks too. '
        'So B’s number is biased upward. On the seventy-one tasks where '
        'all three are graded it reads seventy-three, eighty, eighty-three — '
        'and A against C is unaffected either way.\n\n'
        'Two. A quarter of the sample is at the ceiling. Four circuits are '
        'solved by every condition on every task, so twenty-five of the '
        'seventy-six tasks carry no information about feedback at all.\n\n'
        'Three. The reasoning scores cover half the circuits, because the run '
        'folders for the rest live on teammates’ machines.\n\n'
        'Four. One model, one setting, no repeats, hard tier only. We cannot '
        'separate this effect from run-to-run variance.'))

    # 21 --------------------------------------------------------- conclusion
    S.append((L['white'], [
        ph(None, 'title', [t32('Access matters. Format does not.')],
           2, 'Title 1'),
        textbox(0.92, 1.80, 3.70, 3.00, [
            para('What we claim', bold=True, size=18, colour=RED),
            para('On 76 pre-registered hard faults, an agent with a pass/fail '
                 'simulator repairs 12 points more often than one without — '
                 'p = 0.0225, interval excluding zero, stable across both '
                 'analysis arms.', size=15, space_before=8),
            ], 90, 'Claim'),
        textbox(4.82, 1.80, 3.70, 3.00, [
            para('What we do not claim', bold=True, size=18, colour=RED),
            para('That the form of feedback helps. Raw values against a '
                 'pass/fail table is p = 0.69 with the direction split across '
                 'circuits. We report that as a null, not a gap.', size=15,
                 space_before=8),
            ], 91, 'No claim'),
        textbox(8.72, 1.80, 3.70, 3.00, [
            para('What surprised us', bold=True, size=18, colour=RED),
            para('The cost of a simulator is the clock, not wrong answers — '
                 'all five reversals are 900-second timeouts. And three '
                 'repairs passed every visible check while failing hidden '
                 'ones.', size=15, space_before=8),
            ], 92, 'Surprise'),
        textbox(0.92, 5.05, 11.50, 1.60, [
            para([('What we are leaving behind.', {'bold': True}),
                  ('  780 reversible faults across ten circuits, with '
                   'schematics and per-fault reasoning, a pinned harness, and '
                   'every number on these slides re-derivable from two '
                   'committed commands.', {})], size=17),
            ], 93, 'Artefacts')],
        'About sixty seconds.\n\n'
        'To close. We claim that simulator access is worth about twelve '
        'points of repair rate on hard analog faults, and that this holds up '
        'statistically and survives both ways we analysed the data.\n\n'
        'We do not claim that the shape of the feedback matters — we looked, '
        'and it does not, at least not at this sample size.\n\n'
        'What surprised us is that the cost of giving an agent a simulator is '
        'time, not confusion. And the hidden suite earned its keep: three '
        'repairs would have been scored as successes without it.\n\n'
        'And the artefact outlasts the result. The benchmark is there for the '
        'next model.'))

    # 22 ---------------------------------------------------------------- end
    S.append((L['end'], [
        ph(None, 'title', [para('Thank you — questions?')], 2, 'Title 1')],
        'Backup material: the per-circuit rates, the five reversals in '
        'detail, the cost table, and the beta-multiplier figures in '
        'figures/bias-*.png if anyone asks for a second circuit.'))

    return S


if __name__ == '__main__':
    md.unpack()
    md.pack(build())
