#!/usr/bin/env python3
"""Per-circuit registry driving reference-package construction and fault generation.

`worst` holds the stage-3 VERIFIED worst case over that circuit's 9-point grid. Visible specs are
derived from it by SPEC_RULE below - a uniform tolerance band, so limits are never hand-tuned per
circuit to make faults appear. `supplies` is each circuit's documented qualified range.
"""
LB='loadbench'
# SPLIT, redrawn 30 November 2026, before any held-out run.
#
# The proposal assigns about one-third of designs to development and two-thirds to held-out
# testing. The first draw had it the other way round (51 development instances to 33), and it
# also left 16 of the 19 hard-tier faults on the development side -- the tier the budget pilot
# concluded was the only place the three feedback conditions might separate.
#
# lb_opamp_47_9 and bias_B1_beta_multiplier moved to held_out. Both were legal to move: neither
# embeds another circuit nor is embedded in one, and no real agent run has touched either (all
# twelve pilot tasks ran on lb_opamp_1_1). bias_B1 alone carries 6 of the 19 hard faults and is
# the only bias reference, a family the first draw never tested.
#
# Result: 32 development / 52 held-out, 10 hard faults held out instead of 3.
#
# filter_F1 and lb_opamp_1_1/lb_opamp_8_7 cannot move: F1 embeds 1_1, and 1_1/8_7 are
# complementary duals. filter_F2 and lb_opamp_43_9 are already held out together.
CIRCUITS={
 'lb_opamp_1_1':  dict(kind=LB,design='SimpleTwoStageOpAmp_SimpleOpAmp1_1',family='two_stage_opamp',
    split='development',supplies=[1.62,1.8,1.98],
    worst=dict(gain_dB=61.018,ugf_Hz=164441800.308,pm_deg=60.682,swing_V=1.229)),
 'lb_opamp_33_7': dict(kind=LB,design='SimpleTwoStageOpAmp_SimpleOpAmp33_7',family='two_stage_opamp',
    split='development',supplies=[1.8,1.89,1.98],
    worst=dict(gain_dB=44.232,ugf_Hz=33795624.477,pm_deg=59.707,swing_V=0.953)),
 'lb_opamp_47_9': dict(kind=LB,design='SimpleTwoStageOpAmp_SimpleOpAmp47_9',family='two_stage_opamp',
    split='held_out',supplies=[1.8,1.89,1.98],
    worst=dict(gain_dB=53.82,ugf_Hz=464559005.022,pm_deg=52.753,swing_V=0.605)),
 'lb_opamp_8_7':  dict(kind=LB,design='SimpleTwoStageOpAmp_SimpleOpAmp8_7',family='two_stage_opamp',
    split='development',supplies=[1.8,1.89,1.98],
    worst=dict(gain_dB=45.822,ugf_Hz=68980565.563,pm_deg=50.852,swing_V=0.812)),
 'lb_opamp_43_9': dict(kind=LB,design='SimpleTwoStageOpAmp_SimpleOpAmp43_9',family='two_stage_opamp',
    split='held_out',supplies=[1.62,1.8,1.98],
    worst=dict(gain_dB=81.106,ugf_Hz=23604682.946,pm_deg=55.983,swing_V=0.964)),
 # three-stage amplifier: self-contained deck, measurements in .control, no output-swing metric
 'filter_F1_sallen_key_lp4': dict(kind='filter',which='F1',family='active_filter',
    split='development',supplies=[1.62,1.8,1.98],worst=None),
 'filter_F2_tow_thomas': dict(kind='filter',which='F2',family='active_filter',
    split='held_out',supplies=[1.62,1.8,1.98],worst=None),
 'bias_B1_beta_multiplier': dict(kind='flat',which='B1',family='bias_reference',
    split='held_out',supplies=[1.62,1.8,1.98],worst=None),
 'ref_R1_bandgap': dict(kind='flat',which='R1',family='voltage_reference',
    split='held_out',supplies=[1.8,1.89,1.98],worst=None),
 'fan_smc': dict(kind='fan_smc',family='multi_stage_opamp',split='held_out',
    supplies=[1.8,1.89,1.98],
    worst=dict(gain_dB=63.976,ugf_Hz=2020761.0,pm_deg=74.015)),
}
TEMPS=[-40,27,125]
def spec_rule(worst):
    """Uniform tolerance band below the verified worst case, with stated margin.
    Only metrics present in `worst` are emitted: fan_smc has no output-swing measurement."""
    all_specs={
     'gain_dB': dict(op='>',limit=round(worst['gain_dB']-6.0,3),analysis='AC, open loop',
        provenance='project-defined',basis=f"verified worst case {worst['gain_dB']:.3f} dB, 6 dB margin"),
     'ugf_Hz':  dict(op='>',limit=round(worst['ugf_Hz']/1.6,1),analysis='AC, unity-gain frequency',
        provenance='project-defined',basis=f"verified worst case {worst['ugf_Hz']:.0f} Hz, 1.6x margin"),
     'pm_deg':  dict(op='>',limit=round(worst['pm_deg']-5.7,3),analysis='AC, phase margin',
        provenance='project-defined',basis=f"verified worst case {worst['pm_deg']:.3f} deg, 5.7 deg margin"),
     'swing_V': dict(op='>',limit=round(worst['swing_V']-0.23,4),analysis='DC sweep, output range',
        provenance='project-defined',basis=f"verified worst case {worst['swing_V']:.3f} V, 0.23 V margin")
        if 'swing_V' in worst else None,
    }
    return {k:v for k,v in all_specs.items() if v is not None and k in worst}
