#!/usr/bin/env python3
"""Check the hand-written explanations against the netlists they describe.

Prose is the easiest part of a dataset to get quietly wrong, so every device name and
net name in backticks is looked up, and the specific structural claims are asserted.
"""
import re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent/'release-build'))
import netlist as NL, draw, explain

REL=HERE.parent/'dataset-release'/'circuits'
SPEC={'gain_dB','ugf_Hz','pm_deg','swing_V','iout1_A','mirror_ratio','vref_V','iq_A',
      'gain_10k_dB','f3dB_Hz','att_5M_dB','peak_gain_dB','f0_Hz','q','lp_dc_gain_dB'}
WORDS={'ibias','in1','in2','out','m=4','m=2','vdd','gnd','0'}

def claims(cid,devs,params):
    by={d.name.lower():d for d in devs}
    nets={p.lower() for d in devs for p in d.pins}
    def dev(n): return by.get(n.lower())
    def kv(n,k):
        d=dev(n); 
        return dict(x.split('=',1) for x in d.raw.split() if '=' in x).get(k) if d else None
    out=[]
    if cid=='bias_B1_beta_multiplier':
        out.append(('XM2 is four in parallel', kv('XM2','m')=='4'))
        out.append(('XMo2 is two in parallel', kv('XMo2','m')=='2'))
        out.append(('Rkick spans vdd and vbn', dev('Rkick') and
                    {p.lower() for p in dev('Rkick').pins}=={'vdd','vbn'}))
        out.append(('Rkick is 3 MOhm', (dev('Rkick').value or '').lower()=='3meg'))
        out.append(('three resistors in series from sR to ground',
                    dev('XR0').pins[0]=='sR' and dev('XR0').pins[1]==dev('XR1').pins[0]
                    and dev('XR1').pins[1]==dev('XR2').pins[0] and dev('XR2').pins[1]=='0'))
        out.append(('XM3 and XM4 share a gate on vbp',
                    dev('XM3').pins[1]=='vbp' and dev('XM4').pins[1]=='vbp'))
    if cid=='ref_R1_bandgap':
        q2=[d for d in devs if d.name.lower().startswith('xq2_')]
        out.append(('eight XQ2 devices in parallel', len(q2)==8 and
                    len({tuple(d.pins) for d in q2})==1))
        out.append(('XQ1 is a single PNP', dev('XQ1') and dev('XQ1').kind=='pnp'))
        rb=[d for d in devs if re.fullmatch(r'(?i)xrb\d+',d.name)]
        out.append(('twelve resistors in the Rb ladder', len(rb)==12))
        out.append(('the ladder runs from vref to qp3',
                    dev('Xrb0').pins[0]=='vref' and dev('Xrb11').pins[1]=='qp3'))
        out.append(('Xra0 and Xra1 are in series into qp2',
                    dev('Xra0').pins[1]==dev('Xra1').pins[0] and dev('Xra1').pins[1]=='qp2'))
        out.append(('vid1..vid5 are zero-volt sources',
                    all((dev(f'vid{i}').value or '').strip().lower() in ('dc 0','dc 0 ','0')
                        for i in range(1,6))))
        out.append(('xmp1/xmp2/xmp3 share a gate on net2',
                    all(dev(n).pins[1]=='net2' for n in ('xmp1','xmp2','xmp3'))))
    if cid=='fan_smc':
        out.append(('net013 biases xm4, xm7, xm3, xm2, xm1',
                    all(dev(n).pins[1].lower()=='net013' for n in ('xm4','xm7','xm3','xm2','xm1'))))
        out.append(('xm8 and xm9 are the input pair on net31',
                    dev('xm8').pins[1].lower()=='vinn' and dev('xm9').pins[1].lower()=='vinp'
                    and dev('xm8').pins[2].lower()==dev('xm9').pins[2].lower()=='net31'))
        out.append(('C0 bridges net050 and VOUT',
                    {p.lower() for p in dev('C0').pins}=={'net050','vout'}))
        out.append(('xm11 and xm23 drive VOUT',
                    dev('xm11').pins[0].lower()=='vout' and dev('xm23').pins[0].lower()=='vout'))
        out.append(('xm11 gate is net050, xm23 gate is net049',
                    dev('xm11').pins[1].lower()=='net050' and dev('xm23').pins[1].lower()=='net049'))
        txt=(REL/cid/'reference'/'dut.spice').read_text()
        sub=next(l for l in txt.splitlines() if l.strip().lower().startswith('.subckt'))
        out.append(('the port spelling differs from the terminal spelling',
                    'vdda' in sub and 'VDDA' in txt and 'vdda' not in txt.replace(sub,'')))
    if cid.startswith('lb_opamp'):
        cap=[d for d in devs if d.kind=='cap']
        out.append(('one Miller capacitor from outFirstStage to out',
                    len(cap)==1 and {p.lower() for p in cap[0].pins}=={'outfirststage','out'}))
    if cid=='filter_F1_sallen_key_lp4':
        out.append(('XA1 output is tied to its own in1 (unity gain)',
                    dev('XA1').pins[1]==dev('XA1').pins[3]))
        out.append(('C1f returns the output to the R1a/R1b junction',
                    {p for p in dev('C1f').pins}=={'s1a','o1'}
                    and dev('R1a').pins[1]=='s1a' and dev('R1b').pins[0]=='s1a'))
        out.append(('C1g holds s1b to ground', {p for p in dev('C1g').pins}=={'s1b','0'}))
        out.append(('the two sections use different capacitor values',
                    dev('C1f').value!=dev('C2f').value and dev('C1g').value!=dev('C2g').value))
        out.append(('both op-amps are the same block',
                    dev('XA1').model==dev('XA2').model))
    if cid=='filter_F2_tow_thomas':
        out.append(('Rq1 is in parallel with C1 around XA1',
                    {p for p in dev('Rq1').pins}=={p for p in dev('C1').pins}=={'n1','o1'}))
        out.append(('Rin feeds the XA1 summing node', dev('Rin').pins[1]=='n1'))
        out.append(('Rf closes the loop from o3 back to n1',
                    {p for p in dev('Rf').pins}=={'o3','n1'}))
        out.append(('all three non-inverting inputs sit on vcm',
                    all(dev(n).pins[2]=='vcm' for n in ('XA1','XA2','XA3'))))
        out.append(('XA3 is a unity-gain inverter built from R3 and R4',
                    dev('R3').pins[1]=='n3' and dev('R4').pins[0]=='n3'
                    and dev('R4').pins[1]=='o3' and dev('R3').value==dev('R4').value))
        out.append(('all three op-amps are the same block',
                    dev('XA1').model==dev('XA2').model==dev('XA3').model))
    return out

bad=0; tested=0
for cid,e in sorted(explain.EXPLAIN.items()):
    base=REL/cid/'reference'
    devs,nets,ports=NL.parse((base/'dut.spice').read_text())
    params=draw.load_params(base/'params.cir')
    names={d.name.lower() for d in devs}|{p.lower() for d in devs for p in d.pins}
    text=e['oneline']+e['body']
    for tok in sorted(set(re.findall(r'`([^`]+)`',text))):
        t=tok.strip()
        if t in SPEC or t in WORDS or ' ' in t or t in explain.EXPLAIN: continue
        if t.lower() not in names and t.lower() not in {p.lower() for p in ports}:
            print(f'{cid}: `{t}` is not a device or net in this netlist'); bad+=1
        tested+=1
    for what,ok in claims(cid,devs,params):
        tested+=1
        if not ok: print(f'{cid}: claim fails -- {what}'); bad+=1
print(f'{tested} checks, {bad} failed')
sys.exit(1 if bad else 0)
