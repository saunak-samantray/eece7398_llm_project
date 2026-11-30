#!/usr/bin/env python3
"""Authored placement, one entry per circuit.

PLACEMENT ONLY. Nothing here states a connection. `wires` names two PINS, and the
renderer refuses to draw one unless the netlist already has those two pins on the same
net, so a wrong entry is a build failure rather than a wrong picture.

Columns run left to right in signal order; within a column, row 0 is nearest the top
rail. `extra` places a device anywhere (fractional column/row, optional rotation).
"""
N=None
LAY={}

# ---------------------------------------------------------------- op-amps
LAY['lb_opamp_1_1']=dict(
  rail_top='sourcePmos', rail_bot='sourceNmos',
  cols=[
    dict(label='bias diode',  devs=['XDiodeTransistorPmos2',N,N]),
    dict(label='tail source', devs=['XNormalTransistorPmos8',N,N]),
    dict(label='input − / mirror diode', devs=[N,'XNormalTransistorPmos7','XDiodeTransistorNmos1']),
    dict(label='input + / mirror out',        devs=[N,'XNormalTransistorPmos6','XNormalTransistorNmos4']),
    dict(label='output stage', devs=['XNormalTransistorPmos5',N,'XNormalTransistorNmos3']),
  ],
  extra=[dict(dev='Capacitor2',col=3.5,row=1.2,rot=-90)],
  wires=[('XNormalTransistorPmos8.bot','XNormalTransistorPmos7.top'),
         ('XNormalTransistorPmos8.bot','XNormalTransistorPmos6.top'),
         ('Capacitor2.top','XNormalTransistorNmos4.top'),
         ('Capacitor2.bot','XNormalTransistorNmos3.top')],
  wire_y={'XNormalTransistorPmos8.bot-XNormalTransistorPmos7.top':240,
          'XNormalTransistorPmos8.bot-XNormalTransistorPmos6.top':240},
)

LAY['lb_opamp_8_7']=dict(
  rail_top='sourcePmos', rail_bot='sourceNmos',
  cols=[
    dict(label='bias diode',  devs=[N,N,'XDiodeTransistorNmos1']),
    dict(label='tail source', devs=[N,N,'XNormalTransistorNmos6']),
    dict(label='input − / mirror diode', devs=['XDiodeTransistorPmos2','XNormalTransistorNmos5',N]),
    dict(label='input + / mirror out',        devs=['XNormalTransistorPmos8','XNormalTransistorNmos4',N]),
    dict(label='output stage', devs=['XNormalTransistorPmos7',N,'XNormalTransistorNmos3']),
  ],
  extra=[dict(dev='Capacitor2',col=3.5,row=1.2,rot=-90)],
  wires=[('XNormalTransistorNmos6.top','XNormalTransistorNmos5.bot'),
         ('XNormalTransistorNmos6.top','XNormalTransistorNmos4.bot'),
         ('Capacitor2.top','XNormalTransistorNmos4.top'),
         ('Capacitor2.bot','XNormalTransistorNmos3.top')],
  wire_y={'XNormalTransistorNmos6.top-XNormalTransistorNmos5.bot':415,
          'XNormalTransistorNmos6.top-XNormalTransistorNmos4.bot':415},
)

LAY['lb_opamp_33_7']=dict(
  rail_top='sourcePmos', rail_bot='sourceNmos',
  cols=[
    dict(label='bias diode', devs=[N,N,N,'XDiodeTransistorNmos1']),
    dict(label='p-bias 1',   devs=['XDiodeTransistorPmos3',N,N,'XNormalTransistorNmos6']),
    dict(label='p-bias 0',   devs=['XDiodeTransistorPmos4',N,N,'XNormalTransistorNmos9']),
    dict(label='n-bias 1',   devs=['XNormalTransistorPmos15',N,N,'XDiodeTransistorNmos2']),
    dict(label='tail (cascoded)', devs=[N,N,'XNormalTransistorNmos12','XNormalTransistorNmos11']),
    dict(label='input − / load diode', devs=['XDiodeTransistorPmos5',N,'XNormalTransistorNmos10',N]),
    dict(label='input + / load cascode',    devs=['XNormalTransistorPmos16','XNormalTransistorPmos14','XNormalTransistorNmos8',N]),
    dict(label='output stage', devs=['XNormalTransistorPmos13',N,N,'XNormalTransistorNmos7']),
  ],
  extra=[dict(dev='Capacitor2',col=6.5,row=1.75,rot=-90)],
  wires=[('XNormalTransistorNmos12.top','XNormalTransistorNmos10.bot'),
         ('XNormalTransistorNmos12.top','XNormalTransistorNmos8.bot'),
         ('Capacitor2.top','XNormalTransistorNmos8.top'),
         ('Capacitor2.bot','XNormalTransistorNmos7.top')],
)

LAY['lb_opamp_43_9']=dict(
  rail_top='sourcePmos', rail_bot='sourceNmos',
  cols=[
    dict(label='bias diode', devs=['XDiodeTransistorPmos5',N,N,N]),
    dict(label='tail source', devs=['XNormalTransistorPmos19',N,N,N]),
    dict(label='input −', devs=[N,'XNormalTransistorPmos17',N,N]),
    dict(label='cascode − / load diode',
         devs=['XDiodeTransistorPmos6','XNormalTransistorNmos9','XNormalTransistorNmos10',N]),
    dict(label='cascode + / mirror out',
         devs=['XNormalTransistorPmos15','XNormalTransistorNmos8','XNormalTransistorNmos11',N]),
    dict(label='input +', devs=[N,'XNormalTransistorPmos18',N,N]),
    dict(label='output stage',
         devs=['XNormalTransistorPmos14',N,'XNormalTransistorNmos7','XDiodeTransistorNmos3']),
    dict(label='n-bias 1',
         devs=['XNormalTransistorPmos16','XDiodeTransistorNmos2','XNormalTransistorNmos12',N]),
    dict(label='n-bias 2',
         devs=['XNormalTransistorPmos13','XDiodeTransistorNmos1','XDiodeTransistorNmos4',N]),
    dict(label='Miller cap', devs=[N,'Capacitor2',N,N]),
  ],
  wires=[('XNormalTransistorPmos19.bot','XNormalTransistorPmos17.top'),
         ('XNormalTransistorPmos19.bot','XNormalTransistorPmos18.top'),
         ('XNormalTransistorPmos17.bot','XNormalTransistorNmos9.bot'),
         ('XNormalTransistorPmos18.bot','XNormalTransistorNmos8.bot')],
  wire_y={'XNormalTransistorPmos19.bot-XNormalTransistorPmos17.top':240,
          'XNormalTransistorPmos19.bot-XNormalTransistorPmos18.top':240},
)

LAY['lb_opamp_47_9']=dict(
  rail_top='sourcePmos', rail_bot='sourceNmos',
  cols=[
    dict(label='bias diode', devs=['XDiodeTransistorPmos5',N,N,N]),
    dict(label='tail source', devs=['XNormalTransistorPmos23',N,N,N]),
    dict(label='input −', devs=[N,'XNormalTransistorPmos21',N,N]),
    dict(label='load − (cascoded)',
         devs=['XNormalTransistorPmos19','XNormalTransistorPmos18','XNormalTransistorNmos10','XNormalTransistorNmos11']),
    dict(label='input +', devs=[N,'XNormalTransistorPmos22',N,N]),
    dict(label='load + / first-stage out',
         devs=['XNormalTransistorPmos20','XNormalTransistorPmos17','XNormalTransistorNmos9','XNormalTransistorNmos12']),
    dict(label='output stage',
         devs=['XNormalTransistorPmos16',N,'XNormalTransistorNmos8','XDiodeTransistorNmos3']),
    dict(label='n-bias 1',
         devs=['XNormalTransistorPmos15','XDiodeTransistorNmos2','XNormalTransistorNmos13',N]),
    dict(label='n-bias 2',
         devs=['XNormalTransistorPmos14','XDiodeTransistorNmos1','XDiodeTransistorNmos4',N]),
    dict(label='p-bias',
         devs=['XDiodeTransistorPmos6',N,'XNormalTransistorNmos7',N]),
    dict(label='Miller cap', devs=[N,'Capacitor2',N,N]),
  ],
  wires=[('XNormalTransistorPmos23.bot','XNormalTransistorPmos21.top'),
         ('XNormalTransistorPmos23.bot','XNormalTransistorPmos22.top'),
         ('XNormalTransistorPmos21.bot','XNormalTransistorNmos10.bot'),
         ('XNormalTransistorPmos22.bot','XNormalTransistorNmos9.bot')],
  wire_y={'XNormalTransistorPmos23.bot-XNormalTransistorPmos21.top':240,
          'XNormalTransistorPmos23.bot-XNormalTransistorPmos22.top':240},
)

# ---------------------------------------------------------------- bias and reference
LAY['bias_B1_beta_multiplier']=dict(
  rail_top='vdd', rail_bot='0',
  cols=[
    dict(label='start-up kick', devs=['Rkick',N,N,N,N]),
    dict(label='mirror left / degenerated branch',
         devs=['XM3','XM2','XR0','XR1','XR2']),
    dict(label='mirror right / diode branch', devs=['XM4','XM1',N,N,N]),
    dict(label='output 1 (×1)', devs=['XMo1',N,N,N,N]),
    dict(label='output 2 (×2)', devs=['XMo2',N,N,N,N]),
  ],
)

LAY['ref_R1_bandgap']=dict(
  rail_top='vdd', rail_bot='gnd', colw=250, rowh=168,
  cols=[
    dict(label='start-up chain', devs=['xmp4','xmp5','vid5','xmn3','xmn4']),
    dict(label='start-up inject', devs=[N,'xmp6','vid4',N,N]),
    dict(label='mirror left (1× PNP)', devs=['xmp1','xmn1','vid1','XQ1',N]),
    dict(label='mirror middle (8× PNP + Rₐ)', devs=['xmp2','xmn2','vid2','Xra0','Xra1']),
    dict(label='output mirror', devs=['xmp3','vid3',N,N,N]),
    dict(label='R_b ladder 1–4', devs=['Xrb0','Xrb1','Xrb2','Xrb3',N]),
    dict(label='R_b ladder 5–8', devs=['Xrb4','Xrb5','Xrb6','Xrb7',N]),
    dict(label='R_b ladder 9–12', devs=['Xrb8','Xrb9','Xrb10','Xrb11','XQ3']),
  ],
  # the eight XQ2 devices are one 8x PNP in parallel; drawn as the array it is,
  # below the core, every emitter flagged qp2
  extra=[dict(dev=f'XQ2_{i}',col=2.30+0.47*(i%4),row=5.30+0.66*(i//4)) for i in range(8)],
  wires=[('Xrb3.bot','Xrb4.top'),('Xrb7.bot','Xrb8.top')],
)

# ---------------------------------------------------------------- the three-stage OTA
LAY['fan_smc']=dict(
  rail_top='VDDA', rail_bot='GNDA', colw=244,
  cols=[
    dict(label='bias current', devs=[N,N,N,'I0']),
    dict(label='bias diode',   devs=['xm0',N,N,N]),
    dict(label='tail source',  devs=['xm4',N,N,N]),
    dict(label='input − (VINN)', devs=[N,'xm8',N,N]),
    dict(label='input + (VINP)',      devs=[N,'xm9',N,N]),
    dict(label='VOUTN branch', devs=['xm5',N,'xm15','xm19']),
    dict(label='net050 branch', devs=['xm6',N,'xm16','xm20']),
    dict(label='stage 2 load', devs=['xm10',N,N,'xm21']),
    dict(label='stage 2 drive', devs=['xm7',N,N,'xm22']),
    dict(label='output stage', devs=['xm11',N,N,'xm23']),
    dict(label='VB3 string', devs=['xm3',N,N,'xm14']),
    dict(label='VB4 string', devs=['xm1',N,'xm12','xm17']),
    dict(label='DM_1 string', devs=['xm2',N,'xm13','xm18']),
    dict(label='Miller cap', devs=[N,'C0',N,N]),
  ],
  wires=[('xm4.bot','xm8.top'),('xm4.bot','xm9.top'),
         ('xm8.bot','xm15.bot'),('xm9.bot','xm16.bot')],
  wire_y={'xm4.bot-xm8.top':240,'xm4.bot-xm9.top':240},
)

# ---------------------------------------------------------------- active filters
LAY['filter_F1_sallen_key_lp4']=dict(
  rail_top='vdd', rail_bot='0', colw=250, rowh=180,
  cols=[],
  extra=[
    dict(dev='R1a',col=0.35,row=1,rot=-90), dict(dev='R1b',col=1.15,row=1,rot=-90),
    dict(dev='C1g',col=1.62,row=2.05),      dict(dev='C1f',col=1.15,row=0.05,rot=-90),
    dict(dev='XA1',col=2.25,row=1),         dict(dev='Ib_A1',col=2.25,row=2.35),
    dict(dev='R2a',col=3.35,row=1,rot=-90), dict(dev='R2b',col=4.15,row=1,rot=-90),
    dict(dev='C2g',col=4.62,row=2.05),      dict(dev='C2f',col=4.15,row=0.05,rot=-90),
    dict(dev='XA2',col=5.25,row=1),         dict(dev='Ib_A2',col=5.25,row=2.35),
  ],
  wires=[('R1a.bot','R1b.top'),('R1b.bot','XA1.inp'),('C1f.top','R1b.top'),
         ('C1f.bot','XA1.out'),('XA1.out','XA1.inm'),('Ib_A1.top','XA1.ibias'),
         ('C1g.top','R1b.bot'),
         ('R2a.bot','R2b.top'),('R2b.bot','XA2.inp'),('C2f.top','R2b.top'),
         ('C2f.bot','XA2.out'),('XA2.out','XA2.inm'),('Ib_A2.top','XA2.ibias'),
         ('C2g.top','R2b.bot'),('XA1.out','R2a.top')],
  wire_y={'XA1.out-XA1.inm':196,'XA2.out-XA2.inm':196},
)

LAY['filter_F2_tow_thomas']=dict(
  rail_top='vdd', rail_bot='0', colw=250, rowh=180,
  cols=[],
  extra=[
    dict(dev='Rin',col=0.3,row=1,rot=-90),
    dict(dev='Rq1',col=1.2,row=-0.42,rot=-90), dict(dev='C1',col=1.2,row=0.12,rot=-90),
    dict(dev='Rf', col=1.2,row=2.45,rot=90),
    dict(dev='XA1',col=2.1,row=1), dict(dev='Ib_A1',col=2.1,row=2.3),
    dict(dev='R2', col=3.1,row=1,rot=-90), dict(dev='C2',col=3.95,row=0.12,rot=-90),
    dict(dev='XA2',col=4.85,row=1), dict(dev='Ib_A2',col=4.85,row=2.3),
    dict(dev='R3', col=5.85,row=1,rot=-90), dict(dev='R4',col=6.7,row=0.12,rot=-90),
    dict(dev='XA3',col=7.6,row=1), dict(dev='Ib_A3',col=7.6,row=2.3),
  ],
  wires=[('Rin.bot','XA1.inm'),('C1.top','XA1.inm'),('C1.bot','XA1.out'),
         ('Rq1.top','XA1.inm'),('Rq1.bot','XA1.out'),('Rf.bot','XA1.inm'),
         ('Ib_A1.top','XA1.ibias'),
         ('XA1.out','R2.top'),('R2.bot','XA2.inm'),('C2.top','XA2.inm'),
         ('C2.bot','XA2.out'),('Ib_A2.top','XA2.ibias'),
         ('XA2.out','R3.top'),('R3.bot','XA3.inm'),('R4.top','XA3.inm'),
         ('R4.bot','XA3.out'),('Ib_A3.top','XA3.ibias')],
)
