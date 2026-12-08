#!/usr/bin/env python3
"""Build the talk on the Northeastern ECE template, neutral theme.

The template is unpacked, its 27 example slides are dropped, and new slides are
written against master 2's layouts, so every title, colour and footer is the
template's own rather than something invented here.

Stdlib only: this machine has no python-pptx and no pip.
"""

from __future__ import annotations
import pathlib, re, shutil, subprocess, sys, zipfile

HERE = pathlib.Path(__file__).resolve().parent
TEMPLATE = pathlib.Path.home() / 'Downloads' / 'NU ECE Presentation Template 16x9widescreen-.pptx'
BUILD = HERE / '.build'
FIG = HERE / 'figures'
OUT = HERE / 'circuit-debugging-talk.pptx'

EMU = 914400                       # per inch
SW, SH = 12192000, 6858000         # 13.333 x 7.5 in

# master 2 is the neutral theme (accent1 = Northeastern red)
L = {'title': 22, 'section': 27, 'white': 28, 'black': 29,
     'two': 33, 'image': 34, 'table': 40, 'end': 42}

NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')


def esc(s):
    return (str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))


def inch(v):
    return int(round(v * EMU))


# ---------------------------------------------------------------- XML pieces

def t26(s):
    """A two-column title. The box is 5.41" wide, so 32 pt still wraps badly."""
    return para(s, size=26)


def t32(s):
    """A content-slide title. 44 pt (the master default) overflows its box."""
    return para(s, size=32)


def runs(parts, size=None, bold=False, colour=None):
    """parts: a string, or a list of (text, {bold/colour/size}) pairs."""
    if isinstance(parts, str):
        parts = [(parts, {})]
    out = []
    for txt, o in parts:
        pr = ['lang="en-US" dirty="0"']
        sz = o.get('size', size)
        if sz:
            pr.append(f'sz="{int(sz * 100)}"')
        if o.get('bold', bold):
            pr.append('b="1"')
        c = o.get('colour', colour)
        body = f'<a:solidFill><a:srgbClr val="{c}"/></a:solidFill>' if c else ''
        out.append(f'<a:r><a:rPr {" ".join(pr)}>{body}</a:rPr>'
                   f'<a:t>{esc(txt)}</a:t></a:r>')
    return ''.join(out)


def para(parts, size=None, bold=False, colour=None, bullet=False,
         space_before=0, align=None):
    pr = []
    if space_before:
        pr.append(f'<a:spcBef><a:spcPts val="{int(space_before * 100)}"/></a:spcBef>')
    if not bullet:
        pr.append('<a:buNone/>')
    a = f' algn="{align}"' if align else ''
    ppr = f'<a:pPr{a}>{"".join(pr)}</a:pPr>' if (pr or align) else ''
    return f'<a:p>{ppr}{runs(parts, size, bold, colour)}</a:p>'


def ph(idx, typ, paras, sid, name, anchor=None, normalize=True, half=False,
       body_size=None):
    # The Northeastern template declares its content placeholders as bare
    # <p:ph idx="N"/> with no type. A type attribute we invent will not match,
    # and the shape silently falls back to the master's own body box.
    t = ' type="body"' if typ == 'sbody' else (f' type="{typ}"' if typ else '')
    z = ' sz="half"' if half else ''
    i = f'{z} idx="{idx}"' if idx is not None else ''
    fit = '<a:normAutofit/>' if normalize else ''
    # every two-column body is a half placeholder at 16 pt; relying on each
    # call site to say so left two columns rendering at the master's size
    if name.startswith('Content') and idx in (1, 10):
        half = True
        body_size = body_size or 16
    anc = f' anchor="{anchor}"' if anchor else ''
    lst = (f'<a:lstStyle><a:lvl1pPr><a:defRPr sz="{int(body_size * 100)}"/>'
           f'</a:lvl1pPr></a:lstStyle>') if body_size else '<a:lstStyle/>'
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/>'
            f'<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
            f'<p:nvPr><p:ph{t}{i}/></p:nvPr></p:nvSpPr><p:spPr/>'
            f'<p:txBody><a:bodyPr{anc}>{fit}</a:bodyPr>'
            f'{lst}{"".join(paras)}</p:txBody></p:sp>')


def textbox(x, y, w, h, paras, sid, name='Text'):
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/>'
            f'<p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{inch(x)}" y="{inch(y)}"/>'
            f'<a:ext cx="{inch(w)}" cy="{inch(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square"><a:normAutofit/></a:bodyPr>'
            f'<a:lstStyle/>{"".join(paras)}</p:txBody></p:sp>')


def picture(x, y, w, h, rid, sid, name='Figure'):
    return (f'<p:pic><p:nvPicPr><p:cNvPr id="{sid}" name="{name}"/>'
            f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>'
            f'<p:nvPr/></p:nvPicPr>'
            f'<p:blipFill><a:blip r:embed="{rid}"/>'
            f'<a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr><a:xfrm><a:off x="{inch(x)}" y="{inch(y)}"/>'
            f'<a:ext cx="{inch(w)}" cy="{inch(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>')


def table(x, y, w, cols, rows, sid, head_size=14, size=13, row_h=0.36):
    """cols: list of column widths in inches. rows[0] is the header."""
    grid = ''.join(f'<a:gridCol w="{inch(c)}"/>' for c in cols)
    body = ''
    for ri, row in enumerate(rows):
        cells = ''
        for ci, cell in enumerate(row):
            al = ' algn="r"' if ci and not isinstance(cell, tuple) and \
                 re.fullmatch(r'[−\-+]?[\d.,%/ µAVs]+', str(cell) or 'x') else ''
            txt, bold = (cell if isinstance(cell, tuple) else (cell, ri == 0))
            fill = ('<a:solidFill><a:srgbClr val="000000"/></a:solidFill>'
                    if ri == 0 else
                    ('<a:solidFill><a:srgbClr val="F2F2F2"/></a:solidFill>'
                     if ri % 2 == 0 else '<a:noFill/>'))
            col = 'FFFFFF' if ri == 0 else '000000'
            cells += (f'<a:tc><a:txBody><a:bodyPr/><a:lstStyle/>'
                      f'<a:p><a:pPr{al}><a:buNone/></a:pPr>'
                      f'<a:r><a:rPr lang="en-US" sz="{int((head_size if ri==0 else size)*100)}"'
                      f'{" b=\"1\"" if bold else ""} dirty="0">'
                      f'<a:solidFill><a:srgbClr val="{col}"/></a:solidFill></a:rPr>'
                      f'<a:t>{esc(txt)}</a:t></a:r></a:p></a:txBody>'
                      f'<a:tcPr marL="68580" marR="68580" marT="34290" marB="34290"'
                      f' anchor="ctr">{fill}</a:tcPr></a:tc>')
        body += f'<a:tr h="{inch(row_h)}">{cells}</a:tr>'
    return (f'<p:graphicFrame><p:nvGraphicFramePr>'
            f'<p:cNvPr id="{sid}" name="Table"/><p:cNvGraphicFramePr>'
            f'<a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/>'
            f'</p:nvGraphicFramePr>'
            f'<p:xfrm><a:off x="{inch(x)}" y="{inch(y)}"/>'
            f'<a:ext cx="{inch(w)}" cy="{inch(row_h*len(rows))}"/></p:xfrm>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/'
            f'drawingml/2006/table"><a:tbl><a:tblPr firstRow="1" bandRow="1"/>'
            f'<a:tblGrid>{grid}</a:tblGrid>{body}</a:tbl></a:graphicData></a:graphic>'
            f'</p:graphicFrame>')


def slide_xml(shapes):
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f'<p:sld {NS}><p:cSld><p:spTree>'
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
            '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            + ''.join(shapes) +
            '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>')


def notes_xml(text):
    paras = ''.join(para(line) for line in text.split('\n\n') if line.strip())
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f'<p:notes {NS}><p:cSld><p:spTree>'
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
            '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Notes Placeholder 1"/>'
            '<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
            '<p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr><p:spPr/>'
            f'<p:txBody><a:bodyPr/><a:lstStyle/>{paras}</p:txBody></p:sp>'
            '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:notes>')


# ---------------------------------------------------------------- the slides
# Every slide is (layout key, [shapes], speaker notes). Shapes that need a
# picture call pic('name') and the packer wires the relationship.

RED = 'D41B2C'
GREY = '5A5A5A'

FIGW, FIGH = 10.66, 5.15         # the schematics, 1822x880, on the slide
FIGX, FIGY = 1.33, 1.55


def fault_slide(title, fig, notes, sid=2):
    return (L['white'],
            [ph(None, 'title', [t32(title)], sid, 'Title 1'),
             ('PIC', fig, FIGX, FIGY, FIGW, FIGH)],
            notes)


def build():
    S = []

    # 1 ---------------------------------------------------------------- title
    S.append((L['title'], [
        ph(None, 'ctrTitle', [para('Does simulator feedback help an AI repair '
                                   'a broken circuit?')], 2, 'Title 1'),
        ph(1, 'subTitle', [
            para('780 reversible faults in ten analog circuits, and a paired '
                 'three-condition experiment against them.'),
            para('Saunak Samantray · Pratosh Karthikeyan · Jingshu Yang',
                 space_before=12),
            para('EECE 7398 · Topic 3 · 9 December 2026')], 3, 'Subtitle 2')],
        'Twenty-five seconds. Name the question and move on.\n\n'
        'We built a benchmark of broken analog circuits, and then we used it to '
        'ask one question: when an AI agent is trying to fix a circuit, how much '
        'does it help to let it run a simulator?'))

    # 2 ------------------------------------------------------------ the problem
    S.append((L['two'], [
        ph(None, 'title', [t26('A circuit that runs is not one that works.')], 2, 'Title 1'),
        ph(1, None, [
            para([('The trap.', {'bold': True}),
                  (' A netlist with one wrong transistor width still opens, '
                   'still simulates, and still draws curves that look like '
                   'curves.', {})]),
            para('It only fails when you measure the thing it was built for — '
                 'the gain, the current, the margin — and often only at one '
                 'corner of supply voltage and temperature.', space_before=10),
            para('Nothing in the file says "this is wrong". You have to know '
                 'what the circuit was for.', space_before=10)], 3, 'Content 2', half=True, body_size=16),
        ph(10, None, [
            para('What a person actually does', bold=True),
            para('1.  Read the spec. What is it supposed to do?', space_before=8),
            para('2.  Read the netlist as a circuit, not as text.'),
            para('3.  Simulate. What actually fails, and where?'),
            para('4.  Reason back from the symptom.'),
            para('5.  Check what is always true in a healthy design.'),
            para('6.  Change one thing. Re-simulate. Confirm.'),
            para([('Steps 3 and 6 need a simulator.', {'bold': True})],
                 space_before=12, colour=RED),
            para([('That is what we took away.', {'bold': True})],
                 colour=RED)], 4, 'Content 3', half=True, body_size=16)],
        'About a minute.\n\n'
        'Here is the thing that makes analog debugging hard. If I change one '
        'transistor width in a netlist, the file is still perfectly valid. It '
        'opens, it simulates, it produces waveforms. Nothing is flagged. The '
        'circuit only misbehaves when you measure the specific thing it was '
        'designed for, and sometimes only when it is cold, or only when the '
        'supply is low.\n\n'
        'On the right is what an engineer actually does when handed one of '
        'these. Six steps. Notice steps three and six: simulate, and confirm. '
        'Those are the only two that need a simulator. Our whole experiment is '
        'built on taking those away and seeing what happens.'))

    # 3 ------------------------------------------------------------- section
    S.append((L['section'], [
        ph(None, 'title', [para('Part 1 — The benchmark')], 2, 'Title 1'),
        ph(1, 'sbody', [para('One circuit, and what a fault actually is')],
           3, 'Text 2')],
        'Eight seconds. Part one: what we built.'))

    # 4 ------------------------------------------------- why the circuit exists
    S.append((L['two'], [
        ph(None, 'title', [t26('A circuit whose only job is to hold still.')], 2, 'Title 1'),
        ph(1, None, [
            para('Why a chip needs one', bold=True),
            para('Every analog block runs on a bias current. Its gain, its '
                 'speed and its noise all follow from that current.',
                 space_before=8),
            para('The easy way to make one is a resistor from the supply. That '
                 'fails for an obvious reason: the current then follows the '
                 'supply. When the battery sags, every block on the chip '
                 'changes behaviour.', space_before=10)], 3, 'Content 2', half=True, body_size=16),
        ph(10, None, [
            para('How this one gets around it', bold=True),
            para('It never looks at the supply at all. It balances two things '
                 'that are both inside the chip — a size ratio between two '
                 'transistors, and a resistor — and settles at the one current '
                 'where they agree.', space_before=8),
            para([('Measured: a ±10% supply swing moves the current by about '
                   '6%.', {'bold': True})], space_before=10, colour=RED),
            para('Its weakness is heat: across −40 to +125 °C the current moves '
                 '45%. It is supply-steady, not temperature-steady.',
                 space_before=10, colour=GREY)], 4, 'Content 3', half=True, body_size=16)],
        'About a minute and five seconds. This is the slide where you teach '
        'the circuit, so do not rush it.\n\n'
        'Every analog block on a chip needs a steady current to work from. The '
        'gain of an amplifier, how fast it is, how much noise it makes — all of '
        'that comes from the current you run its transistors at. So something '
        'on the chip has to manufacture a current and hand copies out.\n\n'
        'The naive way is a resistor from the supply down to ground. The '
        'problem is that the current you get is then set by the supply. Drop '
        'the battery voltage by ten percent and the current falls by much more '
        'than ten percent. Now every block biased from it behaves differently.\n\n'
        'This circuit dodges that completely by never referring to the supply. '
        'It balances a ratio between two transistor sizes against a resistor, '
        'both of which are inside the chip and neither of which knows what the '
        'supply is doing. We measured it: swing the supply ten percent either '
        'way and the output current moves about six percent.\n\n'
        'Be honest about the weakness, because someone will ask. It is not '
        'temperature-steady. Over the full range the current moves about '
        'forty-five percent, because the resistor and the silicon both change '
        'with heat and nothing here cancels that. If you need a current that '
        'holds across temperature you use a bandgap reference, and we have one '
        'of those in the dataset too.'))

    # 5 ------------------------------------------------------- the circuit
    S.append((L['white'], [
        ph(None, 'title', [t32('Ten lines of netlist, five columns on screen.')],
           2, 'Title 1'),
        ('PIC', 'bias-00-reference', FIGX, FIGY, FIGW, FIGH)],
        'About seventy seconds. Walk left to right along the bottom labels. '
        'Everything after this slide is this same picture with one thing in '
        'red, so spend the time here.\n\n'
        'Far left, that three-megohm resistor is a start-up kick — I will come '
        'back to it, because it matters more than it looks.\n\n'
        'The two middle columns are the heart. Along the top, those two PMOS '
        'transistors form a mirror: the left one is wired gate-to-drain so it '
        'sets a voltage, and the right one copies it. That forces both columns '
        'to carry exactly the same current.\n\n'
        'Underneath, the two columns are deliberately different. On the right, '
        'XM1 is one transistor straight to ground. On the left, XM2 is four of '
        'that same transistor in parallel, and its foot sits on top of three '
        'resistors instead of on ground.\n\n'
        'So: equal current, through a one-times device and a four-times device. '
        'Those need different gate voltages, and the difference has to appear '
        'across those resistors. There is exactly one current where that works '
        'out, and the circuit finds it. No supply voltage anywhere in that '
        'sentence — that is the trick.\n\n'
        'The two right-hand columns just copy the result out. The far right one '
        'is two transistors in parallel, so it should deliver exactly twice the '
        'other. Hold on to that, because it becomes a specification.'))

    # 6 --------------------------------------------------- what working means
    S.append((L['two'], [
        ph(None, 'title', [t26('What "working" means, in two numbers.')],
           2, 'Title 1'),
        ph(1, None, [
            para('The whole specification', bold=True),
            para([('Output current', {'bold': True}),
                  ('  must sit between 5 and 20 microamps.', {})],
                 space_before=8),
            para([('Mirror ratio', {'bold': True}),
                  ('  — the second output divided by the first — must sit '
                   'between 1.8 and 2.2.', {})], space_before=6),
            para('That is it. Two measurements, both taken at the DC operating '
                 'point.', space_before=10, colour=GREY)], 3, 'Content 2', half=True, body_size=16),
        ph(10, None, [
            para('Checked at nine corners', bold=True),
            para('Three supply voltages (1.62, 1.80, 1.98 V) × three '
                 'temperatures (−40, 27, 125 °C).', space_before=8),
            para('Healthy, measured: current 8.0 to 12.3 µA across all nine. '
                 'Mirror ratio 2.0000 at every single one — the ratio is pure '
                 'geometry, so heat and supply cannot touch it.',
                 space_before=10),
            para([('We proved the healthy circuit passes everything before we '
                   'broke anything.', {'bold': True}),
                  (' So a failure afterwards was caused by the fault, not '
                   'inherited from a design that never worked.', {})],
                 space_before=10, colour=RED)], 4, 'Content 3', half=True, body_size=16)],
        'About sixty-five seconds.\n\n'
        'This circuit has a beautifully small specification: two numbers. The '
        'current it makes has to land between five and twenty microamps, and '
        'the second output has to be twice the first.\n\n'
        'We check both at nine operating points — three supply voltages crossed '
        'with three temperatures, cold, room and hot. The healthy circuit '
        'measures between eight and twelve microamps across all nine, well '
        'inside the band.\n\n'
        'The mirror ratio is worth a sentence. It reads two point zero zero '
        'zero zero at every one of the nine corners. Not approximately — '
        'exactly. That is because the ratio is set by geometry: two transistors '
        'against one. Geometry does not care how hot it is. Which also means '
        'that if you ever see that ratio move, something is genuinely wired '
        'wrong.\n\n'
        'And the order matters enormously. We verified the healthy circuit '
        'passes every spec at every corner first, and only then started '
        'injecting faults. So when something fails afterwards, we know the '
        'fault caused it.'))

    # 7-10 ------------------------------------------------------ the four kinds
    S.append(fault_slide(
        'Fault type 1 — a number is wrong.', 'bias-01-parameter',
        'About fifty seconds.\n\n'
        'The first kind of fault changes a number and nothing else. Here one '
        'transistor width went from eight down to one. Look at the picture: '
        'every wire is exactly where it should be. The topology is perfect. '
        'You could stare at this netlist for an hour and see nothing wrong, '
        'because nothing is disconnected — a number is just too small.\n\n'
        'The output current then fails at all nine corners. These are the '
        'faults that survive a careful read of the file, and they are the '
        'hardest to catch by eye.'))

    S.append(fault_slide(
        'Fault type 2 — a wire is on the wrong node.', 'bias-02-connectivity',
        'About forty-five seconds.\n\n'
        'The second kind moves a terminal. Here the bulk of XM2 — the body the '
        'transistor is built in — has been tied to the supply instead of to '
        'ground, where it belongs.\n\n'
        'One word changed on that line: a zero became v-d-d. The file still '
        'simulates happily. But that connection now forward-biases a junction '
        'inside the device that is supposed to stay reverse-biased, and the '
        'output current fails.\n\n'
        'This is the classic mis-wire, and in our dataset it is by far the '
        'biggest category — five hundred and eight of the seven hundred and '
        'eighty.'))

    S.append(fault_slide(
        'Fault type 3 — a device is missing.', 'bias-03-structural',
        'About forty-five seconds.\n\n'
        'The third kind deletes something. Here it is XM1, ghosted out — and '
        'XM1 is not just any transistor, it is the diode the entire loop is '
        'referenced to. Take it away and the voltage that sets the current is '
        'no longer defined by anything.\n\n'
        'Predictably, the output current fails at all nine corners. We comment '
        'the line out rather than deleting it, which is what makes every fault '
        'in this dataset exactly reversible.'))

    S.append(fault_slide(
        'Fault type 4 — two of them at once.', 'bias-04-combined',
        'About forty seconds. Cut this slide first if you are running long.\n\n'
        'The fourth category stacks two faults. Here both an output copy and '
        'the four-times device are gone.\n\n'
        'The important bit is the grading rule: the agent has to find both. '
        'Fixing one and declaring victory scores zero. And the second edit is '
        'generated against the netlist the first one already changed, so it is '
        'a real sequence rather than two unrelated edits bundled together.'))

    # 11-13 ------------------------------------------- what is not a fault
    S.append(fault_slide(
        'But hold on — this is NOT a fault.', 'bias-05-notfault-XM4',
        'About fifty-five seconds. This slide and the next are the pair. Do '
        'not rush between them — let the audience see that the pictures are '
        'nearly identical.\n\n'
        'Here is a genuine mis-wire. XM4 has had its gate taken off the shared '
        'bias line and tied to its own drain. If you saw that in a code review '
        'you would flag it.\n\n'
        'And the circuit does not care. Ten point one microamps, inside the '
        'five-to-twenty band. Mirror ratio two point zero zero zero, dead '
        'centre. Every specification still passes.\n\n'
        'So this is not in our dataset. We threw it away. Because our '
        'definition of a fault is not "someone changed something" — it is '
        '"something that used to pass now fails".'))

    S.append(fault_slide(
        'The same edit, one device along — and now it IS a fault.',
        'bias-06-fault-XMo1',
        'About fifty-five seconds.\n\n'
        'Same operator. Take a transistor gate off the bias line, tie it to '
        'its own drain. The only difference is which device.\n\n'
        'Twenty-one point six microamps — over the ceiling. Mirror ratio zero '
        'point nine one three, when it should be two. Both specifications '
        'fail. This one is in the dataset.\n\n'
        'Why the difference? XM4 was only ever following the mirror, so taking '
        'it out of the loop changed nothing important. XMo1 is an output copy — '
        'disconnect it from the bias line and it stops copying, so the ratio '
        'collapses.\n\n'
        'That is the point I want to land. The edit does not tell you whether '
        'it is a bug. Only measuring does.'))

    S.append(fault_slide(
        'And this one is a real bug the specs cannot see.',
        'bias-07-notfault-Rkick',
        'About fifty seconds.\n\n'
        'Remember that start-up resistor on the far left. A circuit that finds '
        'its own operating point has two solutions. One is the useful one. The '
        'other is everything switched off — no current anywhere, every gate at '
        'zero, nothing to turn anything on. That state is perfectly stable, and '
        'a chip that powers up into it stays dead forever.\n\n'
        'That resistor leaks a trickle of current in to break the dead state. '
        'Delete it and the DC operating point is unchanged, so neither of our '
        'two visible specs moves at all. It was rejected as a fault.\n\n'
        'But it is obviously a real bug. That gap is exactly why every repair '
        'in this project is also checked against a hidden test suite the agent '
        'never sees — and start-up is in it.'))

    # 14 ------------------------------------------------------ the gates
    S.append((L['white'], [
        ph(None, 'title', [t32('We made 1207 changes. Only 780 are faults.')],
           2, 'Title 1'),
        table(0.92, 2.00, 6.70,
              [4.30, 1.10, 1.30],
              [['what happened to the 1207 candidates', 'count', 'share'],
               ['kept — a real, reversible fault', '780', '65%'],
               ['thrown out — still passed every spec', '305', '25%'],
               ['thrown out — would not simulate', '107', '9%'],
               ['thrown out — duplicate of another change', '15', '1%']],
              5, row_h=0.45),
        textbox(8.05, 1.95, 4.40, 4.40, [
            para('A fault has to clear three bars', bold=True, size=16),
            para('1.  Exactly one line changes, and it reverses exactly.',
                 size=14, space_before=8),
            para('2.  The netlist still simulates.', size=14),
            para('3.  At least one spec that used to pass now fails.', size=14),
            para('305 candidates cleared the first two bars and failed the '
                 'third. The change was real and the circuit did not care.',
                 size=14, space_before=12, colour=RED, bold=True),
            para('The 780 that survived:', size=14, bold=True, space_before=12),
            para('connectivity 508 · structural 116 · parameter 87 · '
                 'combined 69', size=14),
            para('easy 366 · medium 232 · hard 182', size=14),
            ], 6, 'Side note')],
        'About fifty-five seconds.\n\n'
        'Here is the number that makes the previous three slides concrete. We '
        'generated twelve hundred and seven candidate faults. We kept seven '
        'hundred and eighty.\n\n'
        'Look at why the rest went. A hundred and seven would not simulate at '
        'all — those are easy to dismiss. Fifteen were duplicates. But three '
        'hundred and five of them, a quarter of everything we generated, '
        'simulated perfectly and still met every single specification.\n\n'
        'Those are not faults. They are changes. The distinction is the whole '
        'reason this is a benchmark and not just a pile of mutated files, and '
        'the only way to tell the two apart is to simulate and measure.\n\n'
        'The seven hundred and eighty that survived break down four ways, and '
        'we label difficulty by how loud the failure is — a hard fault is one '
        'where exactly one specification fails and everything else still looks '
        'healthy.'))

    # 15 ------------------------------------------------------------- section
    S.append((L['section'], [
        ph(None, 'title', [para('Part 2 — The experiment')], 2, 'Title 1'),
        ph(1, 'sbody', [para('Three conditions, one agent, the same tasks')],
           3, 'Text 2')],
        'Eight seconds.'))

    # 16 ------------------------------------------------------- conditions
    S.append((L['two'], [
        ph(None, 'title', [t26('Three conditions, one task, the same agent.')],
           2, 'Title 1'),
        ph(1, None, [
            para([('A — no simulator', {'bold': True})]),
            para('Reads the task, the spec and the broken netlist. Reasons '
                 'from the circuit alone.', space_before=4),
            para([('B — raw values', {'bold': True})], space_before=12),
            para('May simulate. Gets the numbers back as measured: gain in '
                 'decibels, current in amps.', space_before=4),
            para([('C — pass / fail table', {'bold': True})], space_before=12),
            para('May simulate. Gets the same run back as a table of specs '
                 'marked pass or fail.', space_before=4)], 3, 'Content 2', half=True, body_size=16),
        ph(10, None, [
            para('What each comparison isolates', bold=True),
            para([('A against C', {'bold': True, 'colour': RED}),
                  ('  measures what simulator access is worth. That is steps 3 '
                   'and 6 of the debugging loop.', {})], space_before=8),
            para([('B against C', {'bold': True, 'colour': RED}),
                  ('  measures only how the feedback is presented. Same run, '
                   'same information, two renderings.', {})], space_before=8),
            para('Every task is attempted in all three conditions, so the '
                 'circuit and the difficulty cancel out.', space_before=12,
                 colour=GREY),
            para('No edit tool in any condition. The agent must submit a '
                 'complete netlist plus a written diagnosis.', space_before=8,
                 colour=GREY)], 4, 'Content 3', half=True, body_size=16)],
        'About sixty-five seconds.\n\n'
        'Three conditions. A gets no simulator at all — it reads the broken '
        'netlist and the specification and has to reason from the circuit. B '
        'can simulate and gets raw measured numbers back. C can simulate and '
        'gets the same run back as a pass-fail table.\n\n'
        'Two comparisons fall out. A against C tells you what having a '
        'simulator is worth — that is steps three and six from the second '
        'slide. B against C holds the information fixed and changes only how '
        'it is presented, so it tells you whether the format matters.\n\n'
        'Every task is run in all three conditions, so a task being on a hard '
        'circuit affects all three equally and cancels out.'))

    # 17 ---------------------------------------------------- harness + grading
    S.append((L['two'], [
        ph(None, 'title', [t26('The harness, and how a repair is graded.')],
           2, 'Title 1'),
        ph(1, None, [
            para('The harness', bold=True),
            para('claude-opus-5, pinned by binary checksum. 900 seconds, 30 '
                 'turns, 5 candidate submissions, 5 simulator calls.',
                 space_before=8),
            para('Every run gets a fresh workspace and home directory. No run '
                 'can see another.', space_before=8),
            para('76 tasks, frozen before the first run, each attempted three '
                 'times — 228 runs.', space_before=8, bold=True)],
           3, 'Content 2'),
        ph(10, None, [
            para('Three gates, and the third is hidden', bold=True),
            para('1.  Legal — it parses, it simulates, and it changed only '
                 'what a repair is allowed to change.', space_before=8),
            para('2.  Visible pass — it meets every spec the agent was shown, '
                 'at all nine corners.', space_before=6),
            para('3.  Hidden pass — it also meets a second suite the agent '
                 'never sees. Start-up lives here.', space_before=6),
            para('All three, or it does not count as a repair. Without the '
                 'hidden suite we could not tell a repair from a '
                 'specification-shaped guess.', space_before=12, colour=RED,
                 bold=True)], 4, 'Content 3', half=True, body_size=16)],
        'About seventy seconds.\n\n'
        'The agent is pinned down hard: one model, recorded by the checksum of '
        'the binary, fifteen minutes of wall clock, thirty turns, five '
        'submissions and five simulator calls. Every run is isolated.\n\n'
        'Seventy-six tasks, chosen and frozen before we ran anything, each done '
        'three times — once per condition. Two hundred and twenty-eight runs.\n\n'
        'Grading has three gates. It has to be legal, it has to pass every spec '
        'the agent could see, and then it has to pass a second suite written by '
        'a different team member that the agent never sees. Remember the '
        'start-up resistor — that check lives in the hidden suite. Without it, '
        'an agent shown the specifications it is judged on can just optimise '
        'them directly.'))

    # 18 ------------------------------------------------------------- section
    S.append((L['section'], [
        ph(None, 'title', [para('Part 3 — The result')], 2, 'Title 1'),
        ph(1, 'sbody', [para('228 runs · 76 paired tasks · 223 graded')],
           3, 'Text 2')],
        'Eight seconds.'))

    # 19 ------------------------------------------------------------- headline
    S.append((L['white'], [
        ph(None, 'title', [t32('A simulator raises the repair rate 12 points.')], 2, 'Title 1'),
        ('PIC', '_fig-rates', 1.17, 1.75, 11.00, 3.71),
        textbox(0.92, 5.70, 11.50, 1.10, [
            para([('A repairs 69.3% of faults, B 79.2%, C 80.3%.  ', {}),
                  ('A against C: p = 0.0225, interval [−23.6, −2.3] points.',
                   {'bold': True, 'colour': RED}),
                  ('  Exact McNemar on the paired tasks; the interval is a '
                   'bootstrap that resamples whole circuits.', {})], size=14)],
            5, 'Caption')],
        'About eighty-five seconds. This is the slide the talk exists for.\n\n'
        'Condition A, with no simulator, repairs sixty-nine percent of the '
        'faults. B and C, both with a simulator, repair seventy-nine and eighty '
        'percent. The gap that matters is between having a simulator and not '
        'having one, and it is about twelve points.\n\n'
        'The p-value is 0.0225 on an exact McNemar test, which is the right '
        'test here because the tasks are paired — the same fault attempted in '
        'both conditions. The interval excludes zero.\n\n'
        'Two things to say unprompted. First, the bootstrap resamples whole '
        'circuits rather than individual tasks, because tasks on the same '
        'circuit are not independent. Second, these seventy-six tasks were '
        'frozen before we ran anything, so we are not reporting a sample we '
        'chose after seeing the answer.'))

    # 20 --------------------------------------------------------- the surprises
    S.append((L['two'], [
        ph(None, 'title', [t26('Three things we did not expect.')],
           2, 'Title 1'),
        ph(1, None, [
            para('The format of the feedback does nothing', bold=True),
            para('B against C is p = 0.69, and the interval runs through zero. '
                 'Raw numbers or a pass-fail table — it made no difference we '
                 'can measure. We report that as a null, not as a gap.',
                 space_before=8),
            para('Three repairs passed every visible check and were still '
                 'broken', bold=True, space_before=14),
            para('Zero in A, two in B, one in C — every case in a condition '
                 'that could see the specs through a simulator. The hidden '
                 'suite caught all three.', space_before=8)], 3, 'Content 2', half=True, body_size=16),
        ph(10, None, [
            para('Feedback never made the agent wrong. It made it slow.',
                 bold=True, colour=RED),
            para('There are five cases where a less-informed condition solved '
                 'a task that a better-informed one missed. We went looking '
                 'for an agent that had real measurements, had budget left, '
                 'and reasoned its way to a wrong answer anyway.',
                 space_before=8),
            para('It is not there. Every losing run hit the 900-second wall. '
                 'None of them ran out of simulator calls.', space_before=8),
            para('And the clock binds hardest on the best condition: 11 of C’s '
                 'runs hit the wall against 5 of A’s. Median wall time 149 s '
                 'in A, 431 s in C.', space_before=10, colour=GREY)],
           4, 'Content 3')],
        'About seventy seconds.\n\n'
        'Three surprises. First, the format of the feedback did nothing. Raw '
        'numbers versus a pass-fail table came out at p equals 0.69 with the '
        'interval straddling zero. We report that honestly as a null.\n\n'
        'Second, three repairs passed every check the agent could see and were '
        'still broken. All three were in conditions that could run the '
        'simulator, which is the direction the hidden suite was built to '
        'catch.\n\n'
        'Third, and this one changed our minds. There are five cases where a '
        'worse-informed condition won. We went hunting for the interesting '
        'story — an agent with good data reasoning itself into the wrong '
        'answer. It is not there. Every single losing run simply ran out of '
        'time at the fifteen-minute wall, and not one of them had exhausted '
        'its simulator calls. So feedback never made the agent wrong. It made '
        'it slower, and the clock did the rest.'))

    # 21 ----------------------------------------------------------- conclusion
    S.append((L['black'], [
        ph(None, 'title', [t32('Access matters. Format does not.')],
           2, 'Title 1'),
        ph(1, None, [
            para([('What we claim.', {'bold': True}),
                  ('  On 76 pre-registered hard faults, an agent with a '
                   'simulator repairs 12 points more often than one without. '
                   'p = 0.0225, interval excluding zero, stable across both '
                   'ways we analysed it.', {})]),
            para([('What we do not claim.', {'bold': True}),
                  ('  That the form of the feedback helps. B against C is '
                   'p = 0.69 with the direction split across circuits.', {})],
                 space_before=12),
            para([('What surprised us.', {'bold': True}),
                  ('  The cost of a simulator is the clock, not wrong '
                   'answers — all five reversals are timeouts. And three '
                   'repairs passed every visible check while failing hidden '
                   'ones.', {})], space_before=12),
            para([('What we are leaving behind.', {'bold': True}),
                  ('  780 reversible faults across ten circuits, with '
                   'schematics and per-fault reasoning, a pinned harness, and '
                   'every number on these slides re-derivable from two '
                   'commands.', {})], space_before=12)], 3, 'Content 2', half=True, body_size=16)],
        'About sixty seconds.\n\n'
        'To close. We claim that simulator access is worth about twelve points '
        'of repair rate on hard analog faults, and that this holds up '
        'statistically and survives both ways we analysed the data.\n\n'
        'We do not claim that the shape of the feedback matters — we looked, '
        'and it does not, at least not at this sample size.\n\n'
        'What surprised us is that the cost of giving an agent a simulator is '
        'time, not confusion. And the hidden test suite earned its keep: three '
        'repairs would have been scored as successes without it.\n\n'
        'And the artefact outlasts the result — the benchmark is there for the '
        'next model.'))

    # 22 ----------------------------------------------------------------- end
    S.append((L['end'], [
        ph(None, 'title', [para('Thank you — questions?')], 2, 'Title 1')],
        'Backup slides follow: limits, cost, the five reversals in detail, '
        'per-circuit rates, and the op-amp pin-swap and matched-pair examples.'))

    return S


# ---------------------------------------------------------------- packaging

def unpack():
    if not TEMPLATE.is_file():
        sys.exit(f'template not found: {TEMPLATE}')
    if BUILD.exists():
        shutil.rmtree(BUILD)
    BUILD.mkdir(parents=True)
    with zipfile.ZipFile(TEMPLATE) as z:
        z.extractall(BUILD)
    # drop the template's 27 example slides and their notes
    for d in ('slides', 'notesSlides'):
        p = BUILD / 'ppt' / d
        if p.exists():
            shutil.rmtree(p)
    (BUILD / 'ppt' / 'slides' / '_rels').mkdir(parents=True)
    (BUILD / 'ppt' / 'notesSlides' / '_rels').mkdir(parents=True)


def pack(slides):
    media = BUILD / 'ppt' / 'media'
    n_media = len(list(media.glob('image*')))
    images = {}                       # figure name -> media file name

    def add_image(name):
        nonlocal n_media
        if name in images:
            return images[name]
        src = FIG / f'{name}.png'
        if not src.is_file():
            sys.exit(f'figure missing: {src}')
        n_media += 1
        dst = f'image{n_media + 100}.png'
        shutil.copy(src, media / dst)
        images[name] = dst
        return dst

    ct_adds, pres_rels, sld_ids = [], [], []
    base_rid = 100

    for i, (layout, shapes, notes) in enumerate(slides, 1):
        rels = [f'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
                f'officeDocument/2006/relationships/slideLayout" '
                f'Target="../slideLayouts/slideLayout{layout}.xml"/>']
        rid = 2
        out = []
        for sh in shapes:
            if isinstance(sh, tuple) and sh and sh[0] == 'PIC':
                _, fig, x, y, w, h = sh
                f = add_image(fig)
                rels.append(f'<Relationship Id="rId{rid}" Type="http://schemas.'
                            f'openxmlformats.org/officeDocument/2006/'
                            f'relationships/image" Target="../media/{f}"/>')
                out.append(picture(x, y, w, h, f'rId{rid}', 40 + rid, fig))
                rid += 1
            else:
                out.append(sh)

        if notes:
            rels.append(f'<Relationship Id="rId{rid}" Type="http://schemas.'
                        f'openxmlformats.org/officeDocument/2006/relationships/'
                        f'notesSlide" Target="../notesSlides/notesSlide{i}.xml"/>')
            (BUILD / 'ppt' / 'notesSlides' / f'notesSlide{i}.xml').write_text(
                notes_xml(notes), encoding='utf8')
            (BUILD / 'ppt' / 'notesSlides' / '_rels' /
             f'notesSlide{i}.xml.rels').write_text(
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                '<Relationships xmlns="http://schemas.openxmlformats.org/'
                'package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
                'officeDocument/2006/relationships/notesMaster" '
                'Target="../notesMasters/notesMaster1.xml"/>'
                f'<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/'
                f'officeDocument/2006/relationships/slide" '
                f'Target="../slides/slide{i}.xml"/></Relationships>',
                encoding='utf8')
            ct_adds.append(f'<Override PartName="/ppt/notesSlides/notesSlide{i}.xml" '
                           f'ContentType="application/vnd.openxmlformats-'
                           f'officedocument.presentationml.notesSlide+xml"/>')

        (BUILD / 'ppt' / 'slides' / f'slide{i}.xml').write_text(
            slide_xml(out), encoding='utf8')
        (BUILD / 'ppt' / 'slides' / '_rels' / f'slide{i}.xml.rels').write_text(
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/'
            '2006/relationships">' + ''.join(rels) + '</Relationships>',
            encoding='utf8')
        ct_adds.append(f'<Override PartName="/ppt/slides/slide{i}.xml" '
                       f'ContentType="application/vnd.openxmlformats-'
                       f'officedocument.presentationml.slide+xml"/>')
        pres_rels.append(f'<Relationship Id="rId{base_rid + i}" '
                         f'Type="http://schemas.openxmlformats.org/officeDocument/'
                         f'2006/relationships/slide" Target="slides/slide{i}.xml"/>')
        sld_ids.append(f'<p:sldId id="{255 + i}" r:id="rId{base_rid + i}"/>')

    # --- presentation.xml: replace the slide id list, keep everything else ---
    pp = BUILD / 'ppt' / 'presentation.xml'
    s = pp.read_text(encoding='utf8')
    s = re.sub(r'<p:sldIdLst>.*?</p:sldIdLst>',
               '<p:sldIdLst>' + ''.join(sld_ids) + '</p:sldIdLst>', s, flags=re.S)
    pp.write_text(s, encoding='utf8')

    # --- presentation rels: drop the old slide rels, add the new ones --------
    pr = BUILD / 'ppt' / '_rels' / 'presentation.xml.rels'
    s = pr.read_text(encoding='utf8')
    s = re.sub(r'<Relationship [^>]*Target="slides/slide\d+\.xml"/>', '', s)
    s = s.replace('</Relationships>', ''.join(pres_rels) + '</Relationships>')
    pr.write_text(s, encoding='utf8')

    # --- content types: drop old slide/notes overrides, add the new ----------
    ct = BUILD / '[Content_Types].xml'
    s = ct.read_text(encoding='utf8')
    s = re.sub(r'<Override PartName="/ppt/(slides|notesSlides)/[^"]*"[^>]*/>', '', s)
    if 'Extension="png"' not in s:
        s = s.replace('<Types ', '<Types ', 1)
        s = s.replace('>', '><Default Extension="png" ContentType="image/png"/>', 1)
    s = s.replace('</Types>', ''.join(ct_adds) + '</Types>')
    ct.write_text(s, encoding='utf8')

    # --- zip -----------------------------------------------------------------
    if OUT.exists():
        OUT.unlink()
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(BUILD.rglob('*')):
            if f.is_file():
                z.write(f, f.relative_to(BUILD).as_posix())
    kb = OUT.stat().st_size / 1024
    print(f'wrote {OUT}  ({kb:.0f} KB, {len(slides)} slides, '
          f'{len(images)} figures)')


if __name__ == '__main__':
    unpack()
    pack(build())
