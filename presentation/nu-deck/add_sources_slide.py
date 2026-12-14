#!/usr/bin/env python3
"""Rebuild slide 8 ("The four ways we break a circuit") from native shapes.

The slide used to be one flat picture, figures/fig-sources.png. This writes
the same four cards as real PowerPoint objects, so each card, number and
caption can be edited in PowerPoint.

The four counts are not typed in here. They are recomputed from the build
journals by make_pipeline_fig.numbers(), and make_pipeline_fig.check() is run
first, so the slide cannot drift away from the dataset.

    python3 add_sources_slide.py IN.pptx OUT.pptx
"""

from __future__ import annotations
import re, shutil, sys, tempfile, zipfile, pathlib

import make_pipeline_fig as pipe
from add_flow_slide import E, para, run, shape, textbox, plain_line

RED, INK, GREY, FAINT = 'D41B2C', '000000', '6B6B6B', '9A9A9A'
RULE, TINT = 'D4D5D4', 'F4F4F3'

CARDS = [
    (('rules',), 'Seven rules we wrote', 'the part an engineer',
     'would suspect first', 'e.g. delete the diode load'),
    (('enum', 'fuzz'), 'Every possible edit', 'we walked every site we could,',
     'and sampled the rest at random', 'e.g. every port pair, swapped'),
    (('stack',), 'Hard-to-spot edits', 'no single line',
     'looks wrong', 'e.g. three harmless changes'),
]

X0, CW, GAP = 0.80, 3.71, 0.19
TOP, CH, PAD = 1.78, 2.45, 0.22
cx = lambda i: X0 + i * (CW + GAP)


def build_shapes(kept, made, total):
    s = []
    s.append('<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title 1"/><p:cNvSpPr>'
             '<a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="title"/></p:nvPr>'
             '</p:nvSpPr><p:spPr/><p:txBody><a:bodyPr><a:normAutofit/></a:bodyPr>'
             '<a:lstStyle/><a:p><a:pPr><a:buNone/></a:pPr>'
             '<a:r><a:rPr lang="en-US" sz="3200" dirty="0"/>'
             '<a:t>The three ways we break a circuit.</a:t></a:r></a:p></p:txBody></p:sp>')

    for i, (keys, head, b1, b2, eg) in enumerate(CARDS):
        x = cx(i)
        s.append(shape(f'Card{i + 1}', 'roundRect', x, TOP, CW, CH, para(''),
                       fill=TINT, line=RULE, lw=19050,
                       adj='<a:avLst><a:gd name="adj" fmla="val 7000"/></a:avLst>'))
        s.append(textbox(f'Head{i + 1}', x + PAD, TOP + 0.17, CW - 2 * PAD, 0.95,
                         para(run(head, 1500, INK, bold=True))
                         + para(run(b1, 1000, GREY), space_before=7)
                         + para(run(b2, 1000, GREY))))
        n = str(sum(kept[k] for k in keys))
        s.append(textbox(f'Count{i + 1}', x + PAD, TOP + 1.20, CW - 2 * PAD, 0.60,
                         para(run(n, 3200, RED, bold=True)
                              + run('  faults', 1100, GREY))))
        s.append(plain_line(f'Div{i + 1}', x + PAD, TOP + 1.88,
                            x + CW - PAD, TOP + 1.88, RULE, 12700))
        s.append(textbox(f'Eg{i + 1}', x + PAD, TOP + 2.00, CW - 2 * PAD, 0.30,
                         para(run(eg, 950, FAINT))))

    s.append(textbox('Footnote', X0, TOP + CH + 0.17, 11.0, 0.32, para(
        run(f'They add up to {total}, the whole dataset. Each one had to survive '
            f'four tests first; the appendix has them.', 1050, GREY))))
    s.append(textbox('Lede', X0, 5.00, 10.6, 0.40, para(
        run(f'Nothing is hand-picked. {made} made, {total} kept.', 1800, RED, bold=True))))
    s.append(textbox('Sub', X0, 5.44, 10.6, 0.40, para(
        run('A script breaks the circuit. The simulator decides whether it counts.',
            1600, INK))))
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
    'About ninety seconds. This is where the dataset comes from, and the three ways '
    'are deliberately different in kind.',

    'Seven rules we wrote go after the part an engineer would suspect first: the input '
    'pair, the output device, the diode-connected load, the first resistor. The important '
    'detail is that each rule finds its target by the part it plays in the netlist, not by '
    'its name. So the same seven rules work on a circuit they have never seen.',

    'The middle card is the bulk of the dataset and it is the one people miss. For most '
    'of these we do not sample. We enumerate. Every pair of ports on every subcircuit '
    'call. Every transistor that could be wrongly diode-connected. Every rail a source or '
    'a bulk could land on. Where that space is bigger than the budget there is a cap, and '
    'the cap is spread evenly across kinds rather than taking the first N, so we do not '
    'accidentally collect one flavour of fault. A smaller number inside this card were '
    'sampled at random instead, using operators the enumerators never walked, such as '
    'deleting a device outright or swapping two of its terminals. The random draw starts '
    'from a fixed seed, so the dataset reproduces exactly.',

    'The third is built to resist being read, and it is the part I would point a reviewer '
    'at. Twenty-nine of those eighty-five are chains where every part alone simulates and '
    'passes every requirement, and they fail only together. You cannot localise one of '
    'those by reading the netlist, because no single line looks wrong.',

    'Every one of the 780 had to survive four tests first: it still runs, something now '
    'fails that used to pass, it undoes byte for byte, and it is not a duplicate. That is '
    'the previous slide\'s rule applied twelve hundred times, and the appendix has the '
    'breakdown.',
]


POS = 8          # one-based position in the running order


def main(src_pptx, dst):
    counts, kept, rej = pipe.numbers()
    pipe.check(counts, kept, rej)
    made, total = sum(counts.values()), sum(kept.values())
    assert total == 780 and made == 1207, f'{made} made / {total} kept has moved'

    work = pathlib.Path(tempfile.mkdtemp(prefix='sources-slide-'))
    with zipfile.ZipFile(src_pptx) as z:
        z.extractall(work)
    P = work / 'ppt'

    n = 1 + max(int(re.search(r'\d+', p.name).group())
                for p in (P / 'slides').glob('slide*.xml'))

    pres = (P / 'presentation.xml').read_text()
    lst = re.search(r'<p:sldIdLst>(.*?)</p:sldIdLst>', pres, re.S).group(1)
    entries = re.findall(r'<p:sldId [^/]*?/>', lst)
    old_rid = re.search(r'r:id="(rId\d+)"', entries[POS - 1]).group(1)
    rels = (P / '_rels' / 'presentation.xml.rels').read_text()
    old = re.search(r'Id="%s"[^>]*Target="slides/(slide\d+\.xml)"' % old_rid, rels).group(1)

    # keep the old slide's notes, so the talk track survives the swap
    old_rels = (P / 'slides' / '_rels' / f'{old}.rels').read_text()
    notes = re.search(r'Target="\.\./notesSlides/(notesSlide\d+\.xml)"', old_rels)

    (P / 'slides' / f'slide{n}.xml').write_text(
        SLIDE.replace('{shapes}', build_shapes(kept, made, total)), encoding='utf8')
    layout = re.search(r'Target="\.\./slideLayouts/(slideLayout\d+\.xml)"', old_rels).group(1)
    note_rel = (f'<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/'
                f'officeDocument/2006/relationships/notesSlide" '
                f'Target="../notesSlides/notesSlide{n}.xml"/>') if notes else ''
    (P / 'slides' / '_rels' / f'slide{n}.xml.rels').write_text(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + note_rel +
        f'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/'
        f'2006/relationships/slideLayout" Target="../slideLayouts/{layout}"/>'
        '</Relationships>', encoding='utf8')

    ct = (work / '[Content_Types].xml').read_text()
    extra = ''
    if notes:
        paras = ''.join('<a:p><a:pPr><a:buNone/></a:pPr><a:r><a:rPr lang="en-US" '
                        f'dirty="0"/><a:t>{t}</a:t></a:r></a:p>' for t in NOTES)
        body = (P / 'notesSlides' / notes.group(1)).read_text()
        body = re.sub(r'(<a:lstStyle/>).*?(</p:txBody>)',
                      lambda m: m.group(1) + paras + m.group(2), body, count=1, flags=re.S)
        (P / 'notesSlides' / f'notesSlide{n}.xml').write_text(body, encoding='utf8')
        (P / 'notesSlides' / '_rels' / f'notesSlide{n}.xml.rels').write_text(
            (P / 'notesSlides' / '_rels' / f'{notes.group(1)}.rels').read_text()
            .replace(f'../slides/{old}', f'../slides/slide{n}.xml'), encoding='utf8')
        extra = (f'<Override PartName="/ppt/notesSlides/notesSlide{n}.xml" '
                 'ContentType="application/vnd.openxmlformats-officedocument.'
                 'presentationml.notesSlide+xml"/>')
    ct = ct.replace('</Types>',
        f'<Override PartName="/ppt/slides/slide{n}.xml" ContentType="application/vnd.'
        'openxmlformats-officedocument.presentationml.slide+xml"/>' + extra + '</Types>')
    (work / '[Content_Types].xml').write_text(ct, encoding='utf8')

    rid = 'rId' + str(1 + max(int(x) for x in re.findall(r'Id="rId(\d+)"', rels)))
    rels = rels.replace('</Relationships>',
        f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/'
        f'2006/relationships/slide" Target="slides/slide{n}.xml"/></Relationships>')
    (P / '_rels' / 'presentation.xml.rels').write_text(rels, encoding='utf8')

    sid = 1 + max(int(x) for x in re.findall(r'id="(\d+)"', lst))
    entries[POS - 1] = f'<p:sldId id="{sid}" r:id="{rid}"/>'
    (P / 'presentation.xml').write_text(pres.replace(lst, ''.join(entries)), encoding='utf8')

    out = pathlib.Path(dst)
    if out.exists():
        out.unlink()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted(work.rglob('*')):
            if p.is_file():
                z.write(p, str(p.relative_to(work)))
    print(f'wrote {out}: position {POS} is now slide{n}.xml, built from the live '
          f'counts {dict(kept)}; the old {old} is still in the package')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
