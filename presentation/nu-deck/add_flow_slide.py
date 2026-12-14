#!/usr/bin/env python3
"""Add "The process" as an editable PowerPoint slide: real shapes, no picture.

Every box, arrow, diamond and label below is a native shape, so the slide can
be moved and retyped in PowerPoint. figures/fig-flow.png draws the same thing
as a flat image, if a picture is ever wanted instead.

The loop runs from step 6 back to step 4, not back to step 3: step 6 already
runs the circuit, so what is missing after a failed repair is a better guess,
not another measurement.

    python3 add_flow_slide.py IN.pptx OUT.pptx
"""

from __future__ import annotations
import re, shutil, sys, tempfile, zipfile, pathlib

E = lambda i: str(int(round(i * 914400)))
RED, INK, GREY = 'D41B2C', '000000', '5A5A5A'
EDGE, SOFT, PINK, PAPER = 'C9CAC8', '9A9A9A', 'F6B9C0', 'FFFFFF'

STEPS = [
    ('1', 'Find out what', 'it should do', False),
    ('2', 'Read the file,', 'draw the circuit', False),
    ('3', 'Run it, and see', 'what fails', True),
    ('4', 'Guess which', 'part is wrong', False),
    ('5', 'Check what', 'must be true', False),
    ('6', 'Change it, and', 'run it again', True),
]

X0, BW, GAP, TOP, BH = 0.70, 1.72, 0.21, 2.14, 1.16
bx = lambda i: X0 + i * (BW + GAP)
cxb = lambda i: bx(i) + BW / 2
MID = TOP + BH / 2
DCX, DCY, DW, DH = cxb(5), 4.42, 1.30, 0.60

_id = [100]


def nid():
    _id[0] += 1
    return _id[0]


def para(runs, align=None, space_before=0):
    pPr = ''
    if align or space_before:
        sp = f'<a:spcBef><a:spcPts val="{int(space_before * 100)}"/></a:spcBef>' if space_before else ''
        pPr = f'<a:pPr{f" algn={chr(34)}{align}{chr(34)}" if align else ""}>{sp}<a:buNone/></a:pPr>'
    return f'<a:p>{pPr}{runs}</a:p>'


def run(text, sz, colour=INK, bold=False, italic=False):
    return (f'<a:r><a:rPr lang="en-US" sz="{sz}" b="{1 if bold else 0}" '
            f'i="{1 if italic else 0}" dirty="0">'
            f'<a:solidFill><a:srgbClr val="{colour}"/></a:solidFill></a:rPr>'
            f'<a:t>{text}</a:t></a:r>')


def shape(name, prst, x, y, w, h, body, fill=None, line=None, lw=25400,
          anchor='t', ins=(0.10, 0.07, 0.10, 0.05), adj=''):
    f = (f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill
         else '<a:noFill/>')
    ln = (f'<a:ln w="{lw}"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill></a:ln>'
          if line else '<a:ln><a:noFill/></a:ln>')
    l, t, r, b = ins
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{nid()}" name="{name}"/>'
            f'<p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>'
            f'<a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="{prst}">{adj or "<a:avLst/>"}</a:prstGeom>{f}{ln}</p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square" lIns="{E(l)}" tIns="{E(t)}" '
            f'rIns="{E(r)}" bIns="{E(b)}" anchor="{anchor}"><a:noAutofit/></a:bodyPr>'
            f'<a:lstStyle/>{body}</p:txBody></p:sp>')


def textbox(name, x, y, w, h, body, anchor='t'):
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{nid()}" name="{name}"/>'
            f'<p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>'
            f'<a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" '
            f'anchor="{anchor}"><a:noAutofit/></a:bodyPr><a:lstStyle/>{body}</p:txBody></p:sp>')


def connector(name, x1, y1, x2, y2, colour=SOFT, w=19050):
    flipH = ' flipH="1"' if x2 < x1 else ''
    flipV = ' flipV="1"' if y2 < y1 else ''
    return (f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{nid()}" name="{name}"/>'
            f'<p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr><p:spPr>'
            f'<a:xfrm{flipH}{flipV}><a:off x="{E(min(x1, x2))}" y="{E(min(y1, y2))}"/>'
            f'<a:ext cx="{E(abs(x2 - x1))}" cy="{E(abs(y2 - y1))}"/></a:xfrm>'
            f'<a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
            f'<a:ln w="{w}"><a:solidFill><a:srgbClr val="{colour}"/></a:solidFill>'
            f'<a:tailEnd type="triangle" w="med" len="med"/></a:ln></p:spPr>'
            f'</p:cxnSp>')


def plain_line(name, x1, y1, x2, y2, colour=SOFT, w=19050):
    flipH = ' flipH="1"' if x2 < x1 else ''
    return (f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{nid()}" name="{name}"/>'
            f'<p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr><p:spPr>'
            f'<a:xfrm{flipH}><a:off x="{E(min(x1, x2))}" y="{E(min(y1, y2))}"/>'
            f'<a:ext cx="{E(abs(x2 - x1))}" cy="{E(abs(y2 - y1))}"/></a:xfrm>'
            f'<a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
            f'<a:ln w="{w}"><a:solidFill><a:srgbClr val="{colour}"/></a:solidFill>'
            f'</a:ln></p:spPr></p:cxnSp>')


def build_shapes():
    s = []
    s.append('<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title 1"/><p:cNvSpPr>'
             '<a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="title"/></p:nvPr>'
             '</p:nvSpPr><p:spPr/><p:txBody><a:bodyPr><a:normAutofit/></a:bodyPr>'
             '<a:lstStyle/><a:p><a:pPr><a:buNone/></a:pPr>'
             '<a:r><a:rPr lang="en-US" sz="3200" dirty="0"/>'
             '<a:t>How you would fix it.</a:t></a:r></a:p></p:txBody></p:sp>')

    # the lede paragraph was dropped: the title and the boxes say it

    # the way in
    s.append(shape('Start', 'ellipse', 0.18, MID - 0.11, 0.22, 0.22,
                   para(''), fill=INK))
    s.append(connector('In', 0.44, MID, X0 - 0.06, MID))

    for i, (n, l1, l2, red) in enumerate(STEPS):
        body = (para(run(n, 1800, PINK if red else GREY, bold=True))
                + para(run(l1, 1400, PAPER if red else INK), space_before=6)
                + para(run(l2, 1400, PAPER if red else INK)))
        s.append(shape(f'Step{n}', 'roundRect', bx(i), TOP, BW, BH, body,
                       fill=RED if red else PAPER,
                       line=RED if red else EDGE,
                       adj='<a:avLst><a:gd name="adj" fmla="val 10000"/></a:avLst>'))
        if i < len(STEPS) - 1:
            s.append(connector(f'A{i}', bx(i) + BW + 0.02, MID,
                               bx(i + 1) - 0.04, MID, w=15875))

    # into the decision
    s.append(connector('ToQ', DCX, TOP + BH + 0.02, DCX, DCY - DH - 0.04))
    s.append(shape('Question', 'diamond', DCX - DW, DCY - DH, DW * 2, DH * 2,
                   para(run('Does it', 1300), align='ctr')
                   + para(run('pass now?', 1300), align='ctr'),
                   fill=PAPER, line=EDGE, anchor='ctr', ins=(0.08, 0.02, 0.08, 0.02)))

    # yes, out of the loop
    s.append(connector('Yes', DCX, DCY + DH, DCX, 5.26))
    s.append(textbox('YesLbl', DCX + 0.08, DCY + DH + 0.06, 0.6, 0.26,
                     para(run('yes', 1200, GREY, italic=True))))
    s.append(shape('Done', 'roundRect', DCX - 0.75, 5.30, 1.50, 0.46,
                   para(run('Fixed.', 1600, PAPER, bold=True), align='ctr'),
                   fill=INK, line=INK, anchor='ctr', ins=(0.05, 0.02, 0.05, 0.02)))

    # no, back to the guess
    back = cxb(3)
    s.append(plain_line('NoH', DCX - DW, DCY, back, DCY))
    s.append(connector('NoV', back, DCY, back, TOP + BH + 0.06))
    s.append(textbox('NoLbl', back + 0.25, DCY - 0.34, 2.6, 0.28,
                     para(run('no, still broken', 1200, GREY, italic=True))))

    s.append(textbox('Payoff', 0.70, 5.95, 9.3, 0.45, para(
        run('Only the two red steps need a simulator. Those are exactly the two '
            'that condition A takes away.', 1700, RED, bold=True))))
    return ''.join(s)


SLIDE = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
         '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
         'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
         'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
         '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/>'
         '<p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/>'
         '<a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm>'
         '</p:grpSpPr>{shapes}</p:spTree></p:cSld>'
         '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>')

NOTES = [
    'About fifty seconds. Walk the arrows, do not read the boxes out.',
    'This is what a person does when they are handed one of these files, and it is a '
    'loop, not a list. Find out what the circuit was supposed to do. Read the file and '
    'work out what circuit it actually describes. Run it and see which requirement it '
    'misses. Guess which single part would cause that symptom. Check the things a '
    'healthy design always obeys, matched devices matched, every transistor bulk tied '
    'to its own source. Then change that one part and run it again.',
    'If it still fails you do not go back to the beginning. You go back to the guess, '
    'because you have just measured it and what you are short of is a better theory, '
    'not another measurement.',
    'Now look at the two red boxes. Step three and step six, the two places where you '
    'run the circuit. Those are the only two steps in the whole loop that need a '
    'simulator, and they are exactly the two that condition A removes. The rest of '
    'the talk is about what that costs.',
]


def main(src, dst):
    work = pathlib.Path(tempfile.mkdtemp(prefix='flow-slide-'))
    with zipfile.ZipFile(src) as z:
        z.extractall(work)
    P = work / 'ppt'

    n = 1 + max(int(re.search(r'\d+', p.name).group())
                for p in (P / 'slides').glob('slide*.xml'))
    (P / 'slides' / f'slide{n}.xml').write_text(
        SLIDE.replace('{shapes}', build_shapes()), encoding='utf8')
    (P / 'slides' / '_rels' / f'slide{n}.xml.rels').write_text(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/'
        f'2006/relationships/notesSlide" Target="../notesSlides/notesSlide{n}.xml"/>'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/'
        '2006/relationships/slideLayout" Target="../slideLayouts/slideLayout28.xml"/>'
        '</Relationships>', encoding='utf8')

    paras = ''.join('<a:p><a:pPr><a:buNone/></a:pPr><a:r><a:rPr lang="en-US" dirty="0"/>'
                    f'<a:t>{t}</a:t></a:r></a:p>' for t in NOTES)
    nb = (P / 'notesSlides' / 'notesSlide2.xml').read_text()
    nb = re.sub(r'(<a:lstStyle/>).*?(</p:txBody>)', lambda m: m.group(1) + paras + m.group(2),
                nb, count=1, flags=re.S)
    (P / 'notesSlides' / f'notesSlide{n}.xml').write_text(nb, encoding='utf8')
    (P / 'notesSlides' / '_rels' / f'notesSlide{n}.xml.rels').write_text(
        (P / 'notesSlides' / '_rels' / 'notesSlide2.xml.rels').read_text()
        .replace('../slides/slide2.xml', f'../slides/slide{n}.xml'), encoding='utf8')

    ct = (work / '[Content_Types].xml').read_text()
    ct = ct.replace('</Types>',
        f'<Override PartName="/ppt/slides/slide{n}.xml" ContentType="application/vnd.'
        'openxmlformats-officedocument.presentationml.slide+xml"/>'
        f'<Override PartName="/ppt/notesSlides/notesSlide{n}.xml" ContentType="application/'
        'vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/></Types>')
    (work / '[Content_Types].xml').write_text(ct, encoding='utf8')

    rels = (P / '_rels' / 'presentation.xml.rels').read_text()
    rid = 'rId' + str(1 + max(int(x) for x in re.findall(r'Id="rId(\d+)"', rels)))
    rels = rels.replace('</Relationships>',
        f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/'
        f'2006/relationships/slide" Target="slides/slide{n}.xml"/></Relationships>')
    (P / '_rels' / 'presentation.xml.rels').write_text(rels, encoding='utf8')

    pres = (P / 'presentation.xml').read_text()
    lst = re.search(r'<p:sldIdLst>(.*?)</p:sldIdLst>', pres, re.S).group(1)
    entries = re.findall(r'<p:sldId [^/]*?/>', lst)
    sid = 1 + max(int(x) for x in re.findall(r'id="(\d+)"', lst))
    entries.insert(2, f'<p:sldId id="{sid}" r:id="{rid}"/>')   # third in the running order
    pres = pres.replace(lst, ''.join(entries))
    (P / 'presentation.xml').write_text(pres, encoding='utf8')

    out = pathlib.Path(dst)
    if out.exists():
        out.unlink()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted(work.rglob('*')):
            if p.is_file():
                z.write(p, str(p.relative_to(work)))
    print(f'wrote {out}  (new slide is number 3, built from {len(entries)} entries)')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
