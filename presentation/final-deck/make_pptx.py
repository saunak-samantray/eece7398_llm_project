#!/usr/bin/env python3
"""Build final-deck.pptx from this folder's deck, using only the standard library.

    python3 make_pptx.py            # writes final-deck.pptx beside this script

There is no node and no python-pptx on this machine, so the OOXML is written
directly. The two figures are rasterised from the committed SVGs with LibreOffice
(see build_pngs below); the speaker notes are lifted verbatim out of
project/slides/<id>.html, so the file and the published deck always say the same
thing. Verify with:

    soffice --headless --convert-to pdf final-deck.pptx && pdftoppm -jpeg -r 150 final-deck.pdf slide
"""
import html as _html
import re, shutil, struct, subprocess, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLIDES = HERE / 'project' / 'slides'
OUT = HERE / 'final-deck.pptx'
BUILD = HERE / '.pptx-build'

PX = 6350                      # EMU per px of a 1920x1080 design
W, H = 1920, 1080
EMU_W, EMU_H = W * PX, H * PX

INK, SOFT, PAPER, PAPER2 = '14202E', '4A5568', 'F7F8F6', 'ECEEE8'
ACCENT, LIGHT, WARN, ONDARK = '216C88', '7FB4C8', 'B35A2E', 'C9D6DF'
CARD_D = '1C2A3A'
HEAD, BODY, MONO = 'Cambria', 'Calibri', 'Courier New'

def esc(t):
    return (t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))

def pt(px):                     # 1080 px == 540 pt
    return int(round(px * 0.5 * 100))

# ---------------------------------------------------------------- shapes

_sid = [1]
def _next():
    _sid[0] += 1
    return _sid[0]

def _xfrm(x, y, w, h):
    return (f'<a:xfrm><a:off x="{int(x*PX)}" y="{int(y*PX)}"/>'
            f'<a:ext cx="{int(w*PX)}" cy="{int(h*PX)}"/></a:xfrm>')

def runs(parts, size, color, font=BODY, bold=False, italic=False):
    """parts: a string, or a list of (text, {bold,color,font,italic}) pairs."""
    if isinstance(parts, str):
        parts = [(parts, {})]
    out = []
    for text, o in parts:
        b = ' b="1"' if o.get('bold', bold) else ''
        i = ' i="1"' if o.get('italic', italic) else ''
        c = o.get('color', color)
        f = o.get('font', font)
        sz = pt(o.get('size', size))
        out.append(f'<a:r><a:rPr lang="en-US" sz="{sz}"{b}{i} dirty="0">'
                   f'<a:solidFill><a:srgbClr val="{c}"/></a:solidFill>'
                   f'<a:latin typeface="{f}"/><a:cs typeface="{f}"/></a:rPr>'
                   f'<a:t>{esc(text)}</a:t></a:r>')
    return ''.join(out)

def para(parts, size, color, font=BODY, bold=False, italic=False,
         align='l', space_after=0, line=100000, space_before=0):
    ppr = f'<a:pPr algn="{align}"'
    ppr += f' marL="0" indent="0">'
    ppr += f'<a:lnSpc><a:spcPct val="{line}"/></a:lnSpc>'
    if space_before:
        ppr += f'<a:spcBef><a:spcPts val="{int(space_before*50)}"/></a:spcBef>'
    if space_after:
        ppr += f'<a:spcAft><a:spcPts val="{int(space_after*50)}"/></a:spcAft>'
    ppr += '</a:pPr>'
    return f'<a:p>{ppr}{runs(parts, size, color, font, bold, italic)}</a:p>'

def textbox(x, y, w, h, paras, name='t', valign='t', wrap=True, ins=0):
    i = int(ins * PX)
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{_next()}" name="{name}"/>'
            f'<p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr>{_xfrm(x,y,w,h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
            f'<a:noFill/></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="{"square" if wrap else "none"}" lIns="{i}" tIns="{i}" '
            f'rIns="{i}" bIns="{i}" anchor="{valign}"><a:noAutofit/></a:bodyPr>'
            f'<a:lstStyle/>{"".join(paras)}</p:txBody></p:sp>')

def rect(x, y, w, h, fill, name='r', radius=0):
    prst = 'roundRect' if radius else 'rect'
    av = f'<a:gd name="adj" fmla="val {int(radius)}"/>' if radius else ''
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{_next()}" name="{name}"/>'
            f'<p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>{_xfrm(x,y,w,h)}'
            f'<a:prstGeom prst="{prst}"><a:avLst>{av}</a:avLst></a:prstGeom>'
            f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>'
            f'<a:ln><a:noFill/></a:ln></p:spPr>'
            f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody></p:sp>')

def line(x, y, w, color, weight=2):
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{_next()}" name="rule"/><p:cNvSpPr/>'
            f'<p:nvPr/></p:nvSpPr><p:spPr>{_xfrm(x,y,w,weight)}'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
            f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            f'<a:ln><a:noFill/></a:ln></p:spPr>'
            f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody></p:sp>')

def picture(x, y, w, h, rid, name='fig'):
    return (f'<p:pic><p:nvPicPr><p:cNvPr id="{_next()}" name="{name}" descr="{esc(name)}"/>'
            f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
            f'<p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr>{_xfrm(x,y,w,h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
            f'</p:spPr></p:pic>')

# ---------------------------------------------------------------- composites

M = 100                        # side margin, px
CW = W - 2 * M                 # content width

def head(eyebrow, title, dark=False, title_size=78):
    c = PAPER if dark else INK
    eye = ACCENT if not dark else LIGHT
    s = [textbox(M, 62, CW, 40, [para(eyebrow.upper(), 27, eye, MONO, bold=True)], 'eyebrow')]
    s.append(textbox(M, 112, CW, 190, [para(title, title_size, c, HEAD, bold=True, line=98000)],
                     'title'))
    return s

def cards(x, y, w, h, items, dark=False, gap=28, head_size=40, body_size=30):
    """items: list of (heading|None, [body parts]) laid out left to right."""
    n = len(items)
    cw = (w - gap * (n - 1)) / n
    out = []
    for i, (hd, bd) in enumerate(items):
        cx = x + i * (cw + gap)
        out.append(rect(cx, y, cw, h, CARD_D if dark else PAPER2, 'card', radius=4000))
        ps = []
        if hd:
            ps.append(para(hd, head_size, PAPER if dark else INK, HEAD, bold=True, space_after=16))
        for b in bd:
            ps.append(para(b, body_size, ONDARK if dark else SOFT, BODY, line=132000, space_after=14))
        out.append(textbox(cx + 34, y + 30, cw - 68, h - 60, ps, 'cardtext'))
    return out

def grid(x, y, w, cols, rows, dark=False, size=30, head_size=30, row_h=62, rule=True):
    """cols: list of (width_fraction, align). rows[0] is the header."""
    out = []
    total = sum(c[0] for c in cols)
    yy = y
    for ri, row in enumerate(rows):
        isheader = ri == 0
        if rule and ri <= 1:
            out.append(line(x, yy - 10, w, SOFT if dark else '9AA7B4', 2))
        cx = x
        for ci, cell in enumerate(row):
            cwd = w * cols[ci][0] / total
            al = cols[ci][1]
            colr = (PAPER if dark else INK) if isheader else (ONDARK if dark else SOFT)
            fnt = cols[ci][2] if len(cols[ci]) > 2 else BODY
            out.append(textbox(cx, yy, cwd - 14, row_h,
                               [para(cell, head_size if isheader else size, colr,
                                     HEAD if isheader else fnt, bold=isheader, align=al,
                                     line=112000)],
                               'cell', valign='ctr'))
            cx += cwd
        yy += row_h
    return out

def lede(y, parts, dark=False, size=36, x=M, w=CW):
    return [textbox(x, y, w, 150,
                    [para(parts, size, PAPER if dark else INK, BODY, line=136000)], 'lede')]

def footnote(parts, dark=False):
    return [textbox(M, 975, CW, 60, [para(parts, 23, ONDARK if dark else SOFT, BODY,
                                          line=124000)], 'footnote')]

def stat(x, y, w, h, big, label, dark=False, big_size=84):
    out = [rect(x, y, w, h, CARD_D if dark else PAPER2, 'tile', radius=4000)]
    out.append(textbox(x + 30, y + 26, w - 60, 86,
                       [para(big, big_size, ACCENT if not dark else LIGHT, MONO, bold=True)], 'big'))
    out.append(textbox(x + 30, y + 118, w - 60, h - 140,
                       [para(label, 25, SOFT if not dark else ONDARK, BODY, line=130000)], 'lbl'))
    return out

# ---------------------------------------------------------------- the slides

def build_slides():
    S = []

    # 1 cover -------------------------------------------------------------
    s = [textbox(M, 250, CW, 50, [para('EECE 7398 · TOPIC 3 · FINAL PRESENTATION', 27,
                                       LIGHT, MONO, bold=True)], 'eyebrow')]
    s.append(textbox(M, 310, CW - 120, 260,
                     [para('Does simulator feedback help an LLM repair a circuit?',
                           96, PAPER, HEAD, bold=True, line=98000)], 'title'))
    s.append(line(M, 600, 190, LIGHT, 7))
    s.append(textbox(M, 646, CW - 180, 130,
                     [para('A benchmark of 780 reversible faults in ten analog circuits, and a '
                           'paired three-condition evaluation of Claude Code against it.',
                           34, ONDARK, BODY, line=136000)], 'sub'))
    s.append(textbox(M, 930, CW * 0.6, 48,
                     [para('Saunak Samantray · Pratosh Karthikeyan · Jingshu Yang', 26,
                           LIGHT, MONO)], 'who'))
    s.append(textbox(M + CW * 0.6, 930, CW * 0.4, 48,
                     [para('9 December 2026', 26, LIGHT, MONO, align='r')], 'when'))
    S.append(('cover', INK, s))

    # 2 problem -----------------------------------------------------------
    s = head('The problem', 'A circuit that simulates is not a circuit that works.')
    s += [line(M, 322, 150, ACCENT, 6)]
    s += lede(366, 'An analog netlist with a single wrong transistor width still parses, still '
                   'simulates, and still produces curves. It fails only when you measure the '
                   'thing it was built for — gain, phase margin, offset — and often only at one '
                   'corner of supply and temperature.', size=33)
    s += cards(M, 610, CW, 330, [
        ('Why it is hard for a person',
         ['The symptom appears far from the cause. A mirror reference one length out of step '
          'rescales every current in the block at once.']),
        ('Why it is hard to benchmark',
         ['"Did it fix it?" has no cheap oracle. You need the original design, a specification '
          'it provably met, and a way to re-measure.']),
        ('Why an LLM might help',
         ['The reasoning is symbolic — topology, mirrors, bias blocks — even though the evidence '
          'arriving is numerical.'])])
    S.append(('problem', PAPER, s))

    # 3 question ----------------------------------------------------------
    s = head('The question', 'Three conditions, one task, same agent.', dark=True)
    s += cards(M, 336, CW, 400, [
        ('CONDITION A — no simulator',
         ['Reads the task, the specification and the broken netlist.',
          'Reasons from the circuit alone.']),
        ('CONDITION B — raw values',
         ['May simulate. Gets the numbers back as measured — gain in decibels, phase margin '
          'in degrees.']),
        ('CONDITION C — pass / fail',
         ['May simulate. Gets the same run back as a table of specifications marked pass '
          'or fail.'])], dark=True, head_size=32)
    s += lede(778, [('Comparing ', {}), ('A against B or C', {'bold': True, 'color': LIGHT}),
                    (' measures the value of simulator access. Comparing ', {}),
                    ('B against C', {'bold': True, 'color': LIGHT}),
                    (' isolates the presentation of the feedback, with the information held '
                     'fixed.', {})], dark=True, size=33)
    S.append(('question', INK, s))

    # 4 benchmark ---------------------------------------------------------
    s = head('Part 1 · the benchmark', '780 reversible faults in ten verified circuits.')
    gap, tw = 26, (CW - 3 * 26) / 4
    for i, (big, lbl) in enumerate([
            ('10', 'circuits — op-amps, a bandgap reference, a bias generator, two active '
                   'filters, a fan controller'),
            ('780', 'fault instances kept, filtered down from 1207 generated candidates'),
            ('9', 'supply-and-temperature points every circuit passes BEFORE any fault '
                  'is injected'),
            ('780/780', 'patches that apply and reverse exactly, re-checked on every build')]):
        s += stat(M + i * (tw + gap), 338, tw, 300, big, lbl,
                  big_size=60 if len(big) > 4 else 84)
    s += lede(676, [('The order matters. We verify the healthy circuit against its full '
                     'specification at all nine corners ', {}), ('first', {'bold': True}),
                    (', then inject. So a failure after injection is caused by the fault, '
                     'not inherited from a design that never worked.', {})], size=33)
    s += footnote('ngspice 45.2 with the KLU solver, SKY130 models. Sources: LOADBench and '
                  'AnalogGym. audit/verify_dataset.py and dataset-release/verify.py both '
                  're-derive 780/780 by different code paths.')
    S.append(('benchmark', PAPER, s))

    # 5 faults ------------------------------------------------------------
    s = head('Part 1 · what a fault looks like', 'Four categories, three difficulty tiers.')
    tw = CW * 0.60
    s += grid(M, 350, tw, [(0.30, 'l'), (0.13, 'r', MONO), (0.57, 'l')], [
        ['category', 'n', 'what is changed'],
        ['connectivity', '508', 'a terminal moved — drain and gate transposed, a bulk tied '
                                'to the wrong rail'],
        ['structural', '116', 'a device deleted, duplicated, or swapped for the opposite '
                              'polarity'],
        ['parameter', '87', 'a width, length or value scaled — the hardest to see by eye'],
        ['combined', '69', 'two or three faults at once, in one category or across them']],
        size=27, head_size=27, row_h=96)
    s += lede(846, [('Difficulty is labelled from how far the symptom sits from the cause: ', {}),
                    ('366 easy, 232 medium, 182 hard', {'bold': True, 'color': ACCENT})],
              size=30, x=M, w=tw)
    cx = M + tw + 50
    s += cards(cx, 350, CW - tw - 50, 560, [
        ('An example, in words',
         ['In a folded-cascode amplifier, every MOSFET matches the current density of the diode '
          'on its gate to six digits. Scale one width by 1.4 and that invariant breaks for '
          'exactly one pair.',
          'The netlist still simulates. Gain drops a few decibels. At the cold, low-supply '
          'corner, phase margin goes under specification.',
          'Nothing in the file says "this is wrong". You have to know what the circuit was for.'])],
        head_size=34, body_size=27)
    S.append(('faults', PAPER, s))

    # 6 conditions --------------------------------------------------------
    s = head('Part 2 · the harness', 'What the agent can do, and what it costs.')
    rows = [('tools, all conditions',
             'read_task — the task, the visible specification, the broken netlist pair. '
             'submit_candidate — a complete netlist pair plus a written diagnosis. '
             'There is no edit tool.'),
            ('tools, B and C only',
             'simulate — runs the circuit and returns either raw measured values (B) or a '
             'pass/fail table (C). Same simulation, two renderings.'),
            ('budget',
             '900 seconds of wall clock · 30 turns · 5 candidate submissions · 5 simulator '
             'calls in B and C'),
            ('agent, pinned',
             'claude-opus-5, CLI 2.1.326, effort high, thinking on — recorded with the binary’s '
             'SHA-256 in every result file, and the merge refuses if two files disagree'),
            ('isolation',
             'Each run gets a fresh workspace and a fresh home directory. No run can see '
             'another’s files, notes or history.')]
    yy = 348
    for k, v in rows:
        s.append(textbox(M, yy, 330, 110, [para(k, 27, ACCENT, MONO, bold=True, line=120000)],
                         'k', valign='t'))
        s.append(textbox(M + 350, yy, CW - 350, 110,
                         [para(v, 28, SOFT, BODY, line=130000)], 'v', valign='t'))
        yy += 122
    s += footnote('The diagnosis is a required argument of submit_candidate, so an explanation '
                  'always travels with the repair it belongs to.')
    S.append(('conditions', PAPER, s))

    # 7 grading -----------------------------------------------------------
    s = head('Part 2 · how a repair is graded', 'Three gates, and the third one is hidden.')
    s += cards(M, 340, CW, 290, [
        ('1 · legal', ['The submission parses, simulates, and changes only what a repair is '
                       'allowed to change.']),
        ('2 · visible pass', ['It meets every specification the agent was shown, at all nine '
                              'supply-and-temperature points.']),
        ('3 · hidden pass', ['It also meets a second suite the agent never sees — slew rate, '
                             'supply and common-mode rejection, internal node probes.'])])
    s += lede(672, [('verified repair = all three.', {'bold': True, 'color': ACCENT}),
                    (' The hidden suite exists for one reason: an agent shown the specifications '
                     'it is judged on can optimise them directly. Without a hidden check we could '
                     'not tell a repair from a specification-shaped guess.', {})], size=33)
    s += footnote('Written by a different team member than the visible specifications. Known '
                  'limitation: the hidden suite currently shares one simulation run with the '
                  'visible evaluator — the checks are separate, the simulation is not.')
    S.append(('grading', PAPER, s))

    # 8 design ------------------------------------------------------------
    s = head('Part 2 · the design', '76 tasks, fixed before anything ran.', dark=True)
    lw = CW * 0.56
    s += cards(M, 336, lw, 180, [
        ('Paired, not pooled', ['Every task is attempted in all three conditions, so A and C '
                                'are compared on the same 76 faults and circuit difficulty '
                                'cancels.'])], dark=True, head_size=32, body_size=26)
    s += cards(M, 534, lw, 180, [
        ('Sampled in advance', ['All 76 are hard tier, drawn and frozen before the first run. '
                                '228 runs = 76 × 3. Three people, ten circuits, one harness.'])],
        dark=True, head_size=32, body_size=26)
    s += cards(M, 732, lw, 180, [
        ('Analysed two ways', ['Exact McNemar on the discordant pairs, and a cluster bootstrap '
                               'that resamples whole circuits.'])],
        dark=True, head_size=32, body_size=26)
    s += cards(M + lw + 44, 336, CW - lw - 44, 576, [
        ('What we did not do',
         ['We did not stop when the numbers looked good. The sample was frozen at 76 tasks '
          'before any run, and every one of the 228 was attempted.',
          'We did not drop runs quietly. Five slots could not be graded — all five cut off by '
          'an account limit — and they are named in the result file, which refuses to call '
          'itself complete.',
          'We did not pick the favourable analysis. Both arms are committed side by side.'])],
        dark=True, head_size=34, body_size=26)
    S.append(('design', INK, s))
    # 9 headline ----------------------------------------------------------
    s = head('The result · 228 runs · 76 paired tasks · 223 graded',
             'Simulator access raises the repair rate.')
    s.append(picture(M, 318, CW, CW * 862 / 2560, 'rId2', 'Verified repair rate by condition, '
                     'with 95 percent cluster bootstrap intervals'))
    s += lede(318 + CW * 862 / 2560 + 22,
              [('Condition A repairs ', {}), ('69.3%', {'bold': True, 'color': ACCENT}),
               (' of faults, B ', {}), ('79.2%', {'bold': True, 'color': ACCENT}),
               (', C ', {}), ('80.3%', {'bold': True, 'color': ACCENT}),
               ('. The gap that matters is the one between having a simulator and not '
                'having one.', {})], size=33)
    S.append(('headline', PAPER, s))

    # 10 significance -----------------------------------------------------
    s = head('Is it real?', 'A versus C survives every way we cut it.', dark=True)
    s += grid(M, 348, CW, [(0.36, 'l'), (0.18, 'r', MONO), (0.28, 'r', MONO), (0.18, 'r', MONO)], [
        ['comparison', 'difference', '95% bootstrap', 'exact McNemar'],
        ['A vs C — simulator or not', '−12.0 points', '[−23.6, −2.3]', 'p = 0.0225'],
        ['A vs B', '−7.0 points', '[−14.1, 0.0]', 'p = 0.125'],
        ['B vs C — format only', '−2.8 points', '[−11.3, +6.7]', 'p = 0.6875']],
        dark=True, size=28, head_size=28, row_h=76)
    s += cards(M, 648, CW, 300, [
        ('Pre-registered, not fished',
         ['These are the 76 tasks frozen before any run. We had added six more after seeing an '
          'earlier p of 0.0625 — the honest worry was that the result depended on them. It does '
          'not: on the original sample alone it is p = 0.0225, and adding the extra tasks moves '
          'it to 0.0129, in the same direction.']),
        ('Identical in both arms',
         ['Three runs were cut off after submitting and their grades recovered from checkpoints. '
          'Keeping or dropping them changes condition B by 5.7 points — and changes A versus C '
          'by nothing at all. Both arms give p = 0.0225.'])],
        dark=True, head_size=32, body_size=26)
    S.append(('significance', INK, s))

    # 11 bcnull -----------------------------------------------------------
    s = head('The second comparison', 'The format of the feedback does nothing.')
    s.append(picture(M, 302, CW, CW * 923 / 2560, 'rId2', 'Verified repair rate per circuit, '
                     'conditions A, B and C side by side'))
    s += lede(302 + CW * 923 / 2560 + 20,
              [('B against C: ', {}), ('p = 0.69', {'bold': True, 'color': ACCENT}),
               (', interval [−11.3, +6.7] points. Per circuit the direction is split — three up, '
                'three down, four with nothing to say. ', {}),
               ('There is no effect here to report.', {'bold': True, 'color': ACCENT})], size=32)
    S.append(('bcnull', PAPER, s))

    # 12 overfitting ------------------------------------------------------
    s = head('What the hidden suite caught',
             'Three repairs passed every visible check and were still broken.', title_size=66)
    yy = 340
    for task, cond in [
            ('lb_opamp_1_1 / vs-decade_down-odeTransistorNmos1-0034', 'condition B'),
            ('lb_opamp_1_1 / vs-decade_down-odeTransistorNmos1-0034', 'condition C'),
            ('filter_F2_tow_thomas / sb7-subtle-2 — passed all nine corners, then failed '
             'the internal node probes', 'condition B')]:
        s.append(rect(M, yy, CW, 96, PAPER2, 'row', radius=3000))
        s.append(textbox(M + 32, yy, CW - 300, 96,
                         [para([(task, {'font': MONO, 'size': 25}), ('   ', {}),
                                (cond, {'bold': True})], 27, SOFT, BODY, line=124000)],
                         'claim', valign='ctr'))
        s.append(textbox(M + CW - 250, yy, 220, 96,
                         [para('HIDDEN FAIL', 26, WARN, MONO, bold=True, align='r')],
                         'verdict', valign='ctr'))
        yy += 112
    s += lede(700, [('Zero in A. Two in B. One in C.', {'bold': True, 'color': ACCENT}),
                    (' Every case is in a condition that could see the specifications through '
                     'a simulator — which is the direction the hidden suite was built to catch.',
                     {})], size=33)
    s += footnote('Three of 223 graded runs, so this is a signal and not yet a rate. But without '
                  'a hidden suite all three would have been scored as successful repairs.')
    S.append(('overfitting', PAPER, s))

    # 13 reversals --------------------------------------------------------
    s = head('Where more information lost',
             'Five reversals — and every one is a clock, not a mistake.', title_size=70)
    tw = CW * 0.56
    s += grid(M, 350, tw, [(0.52, 'l', MONO), (0.16, 'c'), (0.14, 'c'), (0.18, 'r')], [
        ['task', 'won', 'lost', 'how it ended'],
        ['lb_opamp_33_7 / vs-transpose_0-…Nmos1-0047', 'A', 'B, C', '900 s wall'],
        ['lb_opamp_47_9 / vs-decade_up-…Nmos3', 'A, B', 'C', '900 s wall'],
        ['lb_opamp_47_9 / vs-transpose_0-…Nmos3', 'B', 'C', '900 s wall']],
        size=24, head_size=26, row_h=104)
    s += cards(M + tw + 50, 350, CW - tw - 50, 530, [
        ('We expected to find the opposite',
         ['We went looking for a run where the agent had real measurements, had budget left, and '
          'still reasoned its way to the wrong answer. That would have said a simulator can '
          'mislead.',
          'It is not there. Every losing run hit the 900-second wall. Every submission was '
          'legal; none exhausted its five simulator calls — the four losing runs used '
          '1, 2, 2 and 3.',
          'So feedback never made the agent wrong. It made it slow, and the budget did the rest.'])],
        head_size=34, body_size=26)
    s += footnote('Five reversals over three tasks: the first task is lost by both B and C, so '
                  'the five reversals are carried by four distinct losing runs.')
    S.append(('reversals', PAPER, s))

    # 14 cost -------------------------------------------------------------
    s = head('What it costs', 'The simulator doubles the clock, not the thinking.')
    tw = CW * 0.56
    s += grid(M, 350, tw, [(0.44, 'l'), (0.18, 'r', MONO), (0.18, 'r', MONO), (0.20, 'r', MONO)], [
        ['per run, median', 'A', 'B', 'C'],
        ['agent wall time', '149 s', '305 s', '431 s'],
        ['recorded spend, total', '$50.59', '$46.53', '$45.14'],
        ['hit the 900 s wall', '5', '9', '11']], size=28, head_size=28, row_h=78)
    s += lede(688, [('Paired per task, A is faster than B by a median ', {}),
                    ('70 s', {'bold': True, 'color': ACCENT}),
                    (' — but A uses more tokens than C, a median ', {}),
                    ('+1,721', {'bold': True, 'color': ACCENT}),
                    ('. The extra time is the simulator running, not the agent thinking harder.',
                     {})], size=29, x=M, w=tw)
    s += cards(M + tw + 50, 350, CW - tw - 50, 470, [
        ('Two honest caveats',
         ['$142.27 is a lower bound. A run killed at the 900-second wall is terminated before '
          'the tool writes its usage record, so 25 of 228 runs report no cost at all — and those '
          'are the expensive ones.',
          'The clock binds hardest on the best condition. Eleven of C’s runs hit the wall '
          'against five of A’s — and all five reversals are timeouts.'])],
        head_size=34, body_size=26)
    S.append(('cost', PAPER, s))

    # 15 limits -----------------------------------------------------------
    s = head('What we cannot claim', 'Four things we would ask about.', dark=True)
    s += cards(M, 336, CW, 290, [
        ('1 · The denominators differ, and not at random',
         ['A is out of 75, B out of 72, C out of 76. Five slots have no grade — four in B, and A '
          'failed all four of those tasks too, so B’s 79.2% is biased upward. On the 71 tasks '
          'where all three are graded it reads A 73.2, B 80.3, C 83.1. A versus C is unaffected.']),
        ('2 · A quarter of the sample is at the ceiling',
         ['Four circuits of ten are solved by every condition on every task. 25 of 76 tasks carry '
          'no information about feedback at all.'])],
        dark=True, head_size=30, body_size=25)
    s += cards(M, 652, CW, 290, [
        ('3 · Reasoning scores cover half the circuits',
         ['Diagnosis scoring reads each run’s final workspace off disk, and five circuits’ run '
          'folders live on teammates’ machines. Localization and category accuracy are '
          'five-circuit numbers today.']),
        ('4 · One model, one trial, hard tier only',
         ['Claude Opus 5 at one setting. No repeats, so we cannot separate the effect from '
          'run-to-run variance. All 76 tasks are hard tier — easy and medium are unevaluated.'])],
        dark=True, head_size=30, body_size=25)
    S.append(('limits', INK, s))

    # 16 conclusion -------------------------------------------------------
    s = head('Conclusion', 'Access to a simulator matters. The format does not.')
    s += cards(M, 340, CW, 300, [
        ('What we claim',
         ['On 76 pre-registered hard faults, an agent with a pass/fail simulator repairs '
          '12 points more often than one without — p = 0.0225, interval excluding zero, stable '
          'across both analysis arms.']),
        ('What we do not claim',
         ['That the form of feedback helps: raw values against a pass/fail table is p = 0.69 '
          'with the direction split across circuits. We report that as a null, not a gap.']),
        ('What surprised us',
         ['The cost of a simulator is the clock: all five reversals are 900-second timeouts, '
          'not wrong answers. And three repairs passed every visible check while failing '
          'hidden ones.'])], head_size=34, body_size=26)
    s += cards(M, 672, CW, 292, [
        ('Next',
         ['Raise the budget past 900 s, since the clock binds hardest on the best condition · '
          'weight the sample toward the six circuits that discriminate · repeat trials to '
          'separate the effect from variance · finish human rating of the explanations.']),
        ('Artefacts',
         ['780 reversible faults with schematics and per-fault reasoning, a pinned harness, and '
          'every number on these slides re-derivable from two committed commands.'])],
        head_size=34, body_size=26)
    S.append(('conclusion', PAPER, s))
    return S

# ---------------------------------------------------------------- packaging

DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
NS_P = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')

def notes_of(sid):
    m = re.search(r'<aside>(.*?)</aside>', (SLIDES / f'{sid}.html').read_text(), re.S)
    if not m:
        return ''
    txt = _html.unescape(re.sub(r'<[^>]+>', '', m.group(1)))
    return '\n'.join(l.strip() for l in txt.strip().splitlines())

def theme_xml():
    def scheme():
        pairs = [('dk1', INK), ('lt1', PAPER), ('dk2', SOFT), ('lt2', PAPER2),
                 ('accent1', ACCENT), ('accent2', LIGHT), ('accent3', WARN),
                 ('accent4', ONDARK), ('accent5', CARD_D), ('accent6', '9AA7B4'),
                 ('hlink', ACCENT), ('folHlink', SOFT)]
        return ''.join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k, v in pairs)
    fill = ('<a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
            '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
            '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>')
    ln = ('<a:lnStyleLst>' + '<a:ln w="9525" cap="flat" cmpd="sng" algn="ctr"><a:solidFill>'
          '<a:schemeClr val="phClr"/></a:solidFill><a:prstDash val="solid"/></a:ln>' * 3 +
          '</a:lnStyleLst>')
    efx = '<a:effectStyleLst>' + '<a:effectStyle><a:effectLst/></a:effectStyle>' * 3 + \
          '</a:effectStyleLst>'
    bg = ('<a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
          '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
          '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>')
    return (DECL + '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'name="Circuit Debugging Benchmark"><a:themeElements>'
            f'<a:clrScheme name="CDB">{scheme()}</a:clrScheme>'
            f'<a:fontScheme name="CDB"><a:majorFont><a:latin typeface="{HEAD}"/><a:ea typeface=""/>'
            f'<a:cs typeface=""/></a:majorFont><a:minorFont><a:latin typeface="{BODY}"/>'
            '<a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme>'
            f'<a:fmtScheme name="CDB">{fill}{ln}{efx}{bg}</a:fmtScheme>'
            '</a:themeElements><a:objectDefaults/><a:extraClrSchemeLst/></a:theme>')

EMPTY_TREE = ('<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/>'
              '<p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/>'
              '<a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm>'
              '</p:grpSpPr></p:spTree></p:cSld>')

def master_xml():
    return (DECL + f'<p:sldMaster {NS_P}>{EMPTY_TREE}'
            '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" '
            'accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" '
            'accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
            '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
            '</p:sldMaster>')

def layout_xml():
    return (DECL + f'<p:sldLayout {NS_P} type="blank" preserve="1">{EMPTY_TREE}</p:sldLayout>')

def notes_master_xml():
    return (DECL + f'<p:notesMaster {NS_P}>{EMPTY_TREE}'
            '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" '
            'accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" '
            'accent6="accent6" hlink="hlink" folHlink="folHlink"/></p:notesMaster>')

def slide_xml(bg, shapes):
    return (DECL + f'<p:sld {NS_P}><p:cSld>'
            f'<p:bg><p:bgPr><a:solidFill><a:srgbClr val="{bg}"/></a:solidFill>'
            '<a:effectLst/></p:bgPr></p:bg>'
            '<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/>'
            '</p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
            '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            + ''.join(shapes) +
            '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>')

def notes_xml(text):
    paras = ''.join(
        f'<a:p><a:r><a:rPr lang="en-US" sz="1200" dirty="0"/><a:t>{esc(l)}</a:t></a:r></a:p>'
        if l.strip() else '<a:p/>' for l in text.splitlines()) or '<a:p/>'
    return (DECL + f'<p:notes {NS_P}><p:cSld><p:spTree>'
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
            '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Notes Placeholder"/>'
            '<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
            '<p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="685800" y="4343400"/>'
            '<a:ext cx="4572000" cy="4114800"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            f'<p:txBody><a:bodyPr/><a:lstStyle/>{paras}</p:txBody></p:sp>'
            '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:notes>')

R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
O = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'

def rels(items):
    body = ''.join(f'<Relationship Id="{i}" Type="{t}" Target="{tg}"/>' for i, t, tg in items)
    return (DECL + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
            f'relationships">{body}</Relationships>')

def build_pngs():
    """Rasterise the two committed SVGs with LibreOffice; returns the two PNG paths."""
    BUILD.mkdir(exist_ok=True)
    out = []
    for name, h in (('_fig-rates', 862), ('_fig-circuits', 923)):
        src, png = SLIDES / f'{name}.svg', BUILD / f'{name}.png'
        if not png.is_file() or png.stat().st_mtime < src.stat().st_mtime:
            shutil.copy(src, BUILD / f'{name}.svg')
            flt = ('png:impress_png_Export:{"PixelWidth":{"type":"long","value":2560},'
                   f'"PixelHeight":{{"type":"long","value":{h}}}}}')
            subprocess.run(['soffice', '--headless', '--convert-to', flt,
                            str(BUILD / f'{name}.svg'), '--outdir', str(BUILD)],
                           check=True, capture_output=True, timeout=300)
        out.append(png)
    return out


def main():
    pngs = build_pngs()
    slides = build_slides()
    assert len(slides) == 16, len(slides)
    pic_on = {'headline': 0, 'bcnull': 1}            # slide id -> index into pngs

    z = zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED)
    w = z.writestr

    ct = [('/ppt/presentation.xml', 'application/vnd.openxmlformats-officedocument.'
           'presentationml.presentation.main+xml'),
          ('/ppt/slideMasters/slideMaster1.xml', 'application/vnd.openxmlformats-officedocument.'
           'presentationml.slideMaster+xml'),
          ('/ppt/slideLayouts/slideLayout1.xml', 'application/vnd.openxmlformats-officedocument.'
           'presentationml.slideLayout+xml'),
          ('/ppt/notesMasters/notesMaster1.xml', 'application/vnd.openxmlformats-officedocument.'
           'presentationml.notesMaster+xml'),
          ('/ppt/theme/theme1.xml', 'application/vnd.openxmlformats-officedocument.theme+xml'),
          ('/docProps/core.xml', 'application/vnd.openxmlformats-package.core-properties+xml'),
          ('/docProps/app.xml', 'application/vnd.openxmlformats-officedocument.extended-'
           'properties+xml')]
    for i in range(1, 17):
        ct.append((f'/ppt/slides/slide{i}.xml', 'application/vnd.openxmlformats-officedocument.'
                   'presentationml.slide+xml'))
        ct.append((f'/ppt/notesSlides/notesSlide{i}.xml', 'application/vnd.openxmlformats-'
                   'officedocument.presentationml.notesSlide+xml'))
    w('[Content_Types].xml', DECL +
      '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.'
      'relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
      '<Default Extension="png" ContentType="image/png"/>' +
      ''.join(f'<Override PartName="{p}" ContentType="{c}"/>' for p, c in ct) + '</Types>')

    w('_rels/.rels', rels([
        ('rId1', f'{O}/officeDocument', 'ppt/presentation.xml'),
        ('rId2', f'{O}/metadata/core-properties', 'docProps/core.xml'),
        ('rId3', f'{O}/extended-properties', 'docProps/app.xml')]))

    title = 'Does simulator feedback help an LLM repair a circuit?'
    w('docProps/core.xml', DECL +
      '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/'
      'core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" '
      'xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/'
      f'XMLSchema-instance"><dc:title>{esc(title)}</dc:title>'
      '<dc:creator>Saunak Samantray, Pratosh Karthikeyan, Jingshu Yang</dc:creator>'
      '<cp:revision>1</cp:revision>'
      '<dcterms:created xsi:type="dcterms:W3CDTF">2026-12-07T00:00:00Z</dcterms:created>'
      '</cp:coreProperties>')
    w('docProps/app.xml', DECL +
      '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-'
      'properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docProps'
      f'Vtypes"><Application>Microsoft Office PowerPoint</Application><Slides>16</Slides>'
      f'<TitlesOfParts><vt:vector size="1" baseType="lpstr"><vt:lpstr>{esc(title)}</vt:lpstr>'
      '</vt:vector></TitlesOfParts></Properties>')

    pres_rels = [('rId1', f'{O}/slideMaster', 'slideMasters/slideMaster1.xml')]
    sld_ids = ''
    for i in range(1, 17):
        rid = f'rId{i+1}'
        pres_rels.append((rid, f'{O}/slide', f'slides/slide{i}.xml'))
        sld_ids += f'<p:sldId id="{255+i}" r:id="{rid}"/>'
    pres_rels.append(('rId18', f'{O}/notesMaster', 'notesMasters/notesMaster1.xml'))
    pres_rels.append(('rId19', f'{O}/theme', 'theme/theme1.xml'))
    w('ppt/_rels/presentation.xml.rels', rels(pres_rels))
    w('ppt/presentation.xml', DECL + f'<p:presentation {NS_P} saveSubsetFonts="1">'
      '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
      f'<p:sldIdLst>{sld_ids}</p:sldIdLst>'
      '<p:notesMasterIdLst><p:notesMasterId r:id="rId18"/></p:notesMasterIdLst>'
      f'<p:sldSz cx="{EMU_W}" cy="{EMU_H}"/><p:notesSz cx="{EMU_H}" cy="{EMU_W}"/>'
      '</p:presentation>')

    w('ppt/theme/theme1.xml', theme_xml())
    w('ppt/slideMasters/slideMaster1.xml', master_xml())
    w('ppt/slideMasters/_rels/slideMaster1.xml.rels', rels([
        ('rId1', f'{O}/slideLayout', '../slideLayouts/slideLayout1.xml'),
        ('rId2', f'{O}/theme', '../theme/theme1.xml')]))
    w('ppt/slideLayouts/slideLayout1.xml', layout_xml())
    w('ppt/slideLayouts/_rels/slideLayout1.xml.rels', rels([
        ('rId1', f'{O}/slideMaster', '../slideMasters/slideMaster1.xml')]))
    w('ppt/notesMasters/notesMaster1.xml', notes_master_xml())
    w('ppt/notesMasters/_rels/notesMaster1.xml.rels', rels([
        ('rId1', f'{O}/theme', '../theme/theme1.xml')]))

    for idx, p in enumerate(pngs, start=1):
        w(f'ppt/media/image{idx}.png', p.read_bytes())

    for i, (sid, bg, shapes) in enumerate(slides, start=1):
        w(f'ppt/slides/slide{i}.xml', slide_xml(bg, shapes))
        r = [('rId1', f'{O}/slideLayout', '../slideLayouts/slideLayout1.xml')]
        if sid in pic_on:
            r.append(('rId2', f'{O}/image', f'../media/image{pic_on[sid]+1}.png'))
        r.append(('rId3', f'{O}/notesSlide', f'../notesSlides/notesSlide{i}.xml'))
        w(f'ppt/slides/_rels/slide{i}.xml.rels', rels(r))
        w(f'ppt/notesSlides/notesSlide{i}.xml', notes_xml(notes_of(sid)))
        w(f'ppt/notesSlides/_rels/notesSlide{i}.xml.rels', rels([
            ('rId1', f'{O}/notesMaster', '../notesMasters/notesMaster1.xml'),
            ('rId2', f'{O}/slide', f'../slides/slide{i}.xml')]))
    z.close()
    print(f'wrote {OUT}  ({OUT.stat().st_size/1024:.0f} KB, {len(slides)} slides)')


if __name__ == '__main__':
    main()
