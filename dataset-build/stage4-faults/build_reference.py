#!/usr/bin/env python3
"""Build fault-injection-ready reference packages, driven by circuits.py.

Splits a shipped deck into mutable DUT files and protected testbench/evaluator/spec, so a fault can
be scoped safely. The split must be behaviour-preserving - verify by comparing the reference's
metrics against the stage-3 qualification.
"""
import re,json,sys,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from circuits import CIRCUITS,TEMPS,spec_rule
R=next(d for d in Path(__file__).resolve().parents if (d/'dataset-build').is_dir())
LB=R/'dataset-build/loadbench/extracted'
PDKLIB=R/'dataset-build/loadbench/reduced_pdk/reduced_sky130_combined/sky130.lib.spice'
sys.path.insert(0,str(R/'dataset-build/stage3-loadbench'))
import lb_qualify as q

def build_loadbench(cid,c):
    src=(LB/c['design']/'example_run/CombinedTestBench.cir').read_text()
    m=re.search(r'(\.subckt\s+(\S+)\s+ibias in1 in2 out sourceNmos sourcePmos.*?\.ends[^\n]*\n)',src,re.S|re.I)
    assert m, f'{cid}: DUT subckt not found'
    dut_text,subckt=m.group(1),m.group(2)
    tb=src.replace(dut_text,'.include ./dut.spice\n',1)
    tb=re.sub(r'\.lib\s+\S*sky130\.lib\.spice\s+tt',f'.lib "{PDKLIB}" tt',tb)
    tb=tb.replace('\tac dec 20 1 1G','\tac dec 20 1 1G\n\twrdata ac_out.txt xtb_ac_vtran.out',1)
    # strip per-device operating-point probes: a structural fault would otherwise make the
    # testbench print "no such device <name>", leaking the fault location to the agent
    tb=re.sub(r'(?im)^(\s*write result_op\.raw).*$',r'\1 v(xtb_tran.out) i(v.xtb_tran.vdd)',tb)
    assert '@m.xtb_tran' not in tb, f'{cid}: per-device probes still present'
    assert 'wrdata ac_out.txt' in tb and '.include ./dut.spice' in tb
    D=json.loads((R/'dataset-build/stage3-loadbench/lb-robust-results.json').read_text())['designs'][c['design']]
    out=HERE/'references'/cid; out.mkdir(parents=True,exist_ok=True)
    (out/'dut.spice').write_text(dut_text)
    (out/'params.cir').write_text(q.params_text(c['design'],D['chosen']))
    (out/'testbench.cir').write_text(tb)
    (out/'.spiceinit').write_text('set ngbehavior=hsa\nset skywaterpdk\noption sparse\n')
    ev=(HERE/'evaluator_template.py').read_text().replace('__SUPPLIES__',repr(tuple(c['supplies'])))
    (out/'evaluator.py').write_text(ev)
    spec=dict(circuit_id=cid,subckt=subckt,family=c['family'],split=c['split'],
      source=dict(dataset='LOADBench',doi='10.5281/zenodo.21759759',licence='CC-BY-4.0',design=c['design']),
      simulator='ngspice 45.2',pdk='LOADBench continuous SKY130 (reduced_sky130_combined)',
      conditions=dict(supply_V=c['supplies'],temperature_C=TEMPS,corner='tt'),
      visible_specs=spec_rule(c['worst']),
      spec_note=('Limits are a uniform tolerance band below this circuit\'s stage-3 verified worst '
                 'case over its own 9-point grid (see circuits.spec_rule), frozen before any fault '
                 'was generated. Selection-grade limits are far looser and let real faults pass.'),
      mutable_files=['dut.spice','params.cir'],
      protected_files=['testbench.cir','evaluator.py','spec.json','.spiceinit','the PDK tree'])
    (out/'spec.json').write_text(json.dumps(spec,indent=1))
    return out,subckt

PINNED=R/'tools/pdk-sganalog-54435919/sky130A/libs.tech/ngspice/sky130.lib.spice'
def build_fan_smc(cid,c):
    """Self-contained deck: .subckt + .PARAM sizing + testbench + .control in one file."""
    src=(R/'dataset-build/stage1-screen/circuits/fan_smc/circuit.cir').read_text()
    m=re.search(r'(\.subckt\s+(\S+)\s+gnda vdda vinn vinp vout.*?\.ends[^\n]*\n)',src,re.S|re.I)
    assert m, f'{cid}: DUT subckt not found'
    dut_text,subckt=m.group(1),m.group(2)
    rest=src.replace(dut_text,'.include ./dut.spice\n',1)
    pm=re.search(r'(?m)^(\.PARAM\s*\n(?:\+[^\n]*\n)+)',rest)
    assert pm, f'{cid}: sizing .PARAM block not found'
    params_text=pm.group(1)
    tb=rest.replace(params_text,'.include ./params.cir\n',1)
    tb=re.sub(r'(?im)^\.lib\s+\S*sky130\.lib\.spice\"?\s*tt\s*$',f'.lib "{PINNED}" tt',tb)
    tb=re.sub(r'(?im)^(ac dec 10 0\.1 1G)\s*$',r'\1\nwrdata ac_out.txt v(opout)',tb)
    assert 'wrdata ac_out.txt' in tb and '.include ./dut.spice' in tb and '.include ./params.cir' in tb
    out=HERE/'references'/cid; out.mkdir(parents=True,exist_ok=True)
    (out/'dut.spice').write_text(dut_text)
    (out/'params.cir').write_text(params_text)
    (out/'testbench.cir').write_text(tb)
    (out/'.spiceinit').write_text('set ngbehavior=hsa\nset skywaterpdk\noption sparse\n')
    ev=(HERE/'evaluator_fansmc.py').read_text().replace('__SUPPLIES__',repr(tuple(c['supplies'])))
    (out/'evaluator.py').write_text(ev)
    spec=dict(circuit_id=cid,subckt=subckt,family=c['family'],split=c['split'],
      source=dict(dataset='Open-Source Analog Circuit Sizing Benchmark Suite',
                  upstream='CODA-Team/AnalogGym',licence='BSD-3-Clause',
                  suite_revision='e8308aa273c1a6737a5dee89178c4d48270ff87e'),
      simulator='ngspice 45.2',pdk='pinned SKY130 open_pdks 54435919',
      conditions=dict(supply_V=c['supplies'],temperature_C=TEMPS,corner='tt'),
      visible_specs=spec_rule(c['worst']),
      spec_note=('Uniform tolerance band below the stage-3 verified worst case over this circuit\'s '
                 'documented 1.8-1.98 V range, frozen before any fault was generated. No output-swing '
                 'metric: this deck\'s DC analysis sweeps temperature, not the output.'),
      mutable_files=['dut.spice','params.cir'],
      protected_files=['testbench.cir','evaluator.py','spec.json','.spiceinit','the PDK tree'])
    (out/'spec.json').write_text(json.dumps(spec,indent=1))
    return out,subckt

def build_filter(cid,c):
    """Project-authored filter: deck is generated, then split on explicit DUT markers."""
    sys.path.insert(0,str(R/'dataset-build/stage3-bias-filter'))
    import filters as FL
    which=c['which']; name=FL.OP[which]
    sub,txt=FL.subckt(name); deck=FL.deck(which,1.8,27,sub,txt)
    b0=deck.index('* --- DUT BEGIN ---'); b1=deck.index('* --- DUT END ---')
    dut_text=deck[b0+len('* --- DUT BEGIN ---\n'):b1]
    tb=deck[:b0]+'.include ./dut.spice\n'+deck[b1+len('* --- DUT END ---\n'):]
    assert '.include ./dut.spice' in tb and '.control' in tb and 'Vdd vdd' in tb
    D=json.loads((R/'dataset-build/stage3-loadbench/lb-robust-results.json').read_text())['designs'][name]
    import lb_qualify as q2
    out=HERE/'references'/cid; out.mkdir(parents=True,exist_ok=True)
    (out/'dut.spice').write_text(dut_text)
    (out/'params.cir').write_text(q2.params_text(name,D['chosen']))
    (out/'testbench.cir').write_text(tb)
    (out/'.spiceinit').write_text('set ngbehavior=hsa\nset skywaterpdk\noption sparse\n')
    ev=(HERE/'evaluator_marker.py').read_text().replace('__KIND__',repr(which)).replace('__SUPPLIES__',repr(tuple(c['supplies'])))
    (out/'evaluator.py').write_text(ev)
    vs={}
    for k,v in FL.SPEC[which].items():
        vs[k]=dict(op='between',lo=v[1],hi=v[2],analysis='AC',provenance='project-defined',
                   basis='design-equation band; the verified reference sits well inside it') if v[0]=='between' \
             else dict(op='<',limit=v[1],analysis='AC',provenance='project-defined',
                   basis='design-equation limit')
    spec=dict(circuit_id=cid,subckt=f'{which} network around {name}',family=c['family'],split=c['split'],
      source=dict(dataset='project-authored',embeds=f'{name} (LOADBench, CC-BY-4.0)',
                  design_basis='textbook filter topology, component values from design equations'),
      simulator='ngspice 45.2',pdk='LOADBench continuous SKY130 (reduced_sky130_combined)',
      conditions=dict(supply_V=c['supplies'],temperature_C=TEMPS,corner='tt'),
      visible_specs=vs,
      spec_note=('Design-equation bands frozen before any fault was generated; the verified '
                 'reference sits well inside every one of them.'),
      mutable_files=['dut.spice','params.cir'],
      protected_files=['testbench.cir','evaluator.py','spec.json','.spiceinit','the PDK tree'])
    (out/'spec.json').write_text(json.dumps(spec,indent=1))
    return out,spec['subckt']

FLAT_CONTROL={
 'B1':"op\nprint i(vl1) i(vl2)\n",
 'R1':"op\nprint v(vref) i(vsup)\n"}
FLAT_SPECS={
 'B1':{'iout1_A':dict(op='between',lo=5e-6,hi=20e-6,analysis='DC operating point',
        provenance='project-defined',basis='stage-3 verified 8.016-12.341 uA across the grid'),
       'mirror_ratio':dict(op='between',lo=1.8,hi=2.2,analysis='DC operating point',
        provenance='project-defined',basis='1x/2x output devices; stage-3 verified ratio 2.000')},
 'R1':{'vref_V':dict(op='between',lo=1.10,hi=1.22,analysis='DC operating point',
        provenance='project-defined',basis='stage-3 frozen band; verified 1.1513-1.1664 V'),
       'iq_A':dict(op='between',lo=20e-6,hi=80e-6,analysis='DC operating point',
        provenance='project-defined',basis='stage-3 verified 40.5-41.6 uA; 2x margin either side')}}
def build_flat(cid,c):
    """Project-authored flat DC circuit: generated deck split on DUT markers, with a standard
    per-condition .control so each supply/temperature point is one operating point."""
    which=c['which']
    sys.path.insert(0,str(R/'dataset-build/stage3-bias-filter')); sys.path.insert(0,str(R/'dataset-build/stage3-bandgap'))
    if which=='B1':
        import bias_bm as M; deck=M.deck(1.8,27,3)
    else:
        import bgr as M; deck=M.deck(M.DESIGN['nB'],1.8,27,lb=M.DESIGN['lb'],**M.GEO)
    b0=deck.index('* --- DUT BEGIN ---'); b1=deck.index('* --- DUT END ---')
    dut_text=deck[b0+len('* --- DUT BEGIN ---\n'):b1]
    head=deck[:b0]; tail=deck[b1+len('* --- DUT END ---\n'):]
    tail=re.sub(r'(?s)\.control.*?\.endc\n','.control\n'+FLAT_CONTROL[which]+'.endc\n',tail)
    tail=re.sub(r'(?im)^\.options temp=-?[\d.]+ tnom=27\s*$','.options temp=__TEMP__ tnom=27',tail)
    head=re.sub(r'(?im)^(vsup|Vdd)\s+vdd\s+(gnd|0)\s+(dc\s+)?[\d.]+[ \t]*$',lambda m:f'{m.group(1)} vdd {m.group(2)} DC __VDD__',head)
    tail=re.sub(r'(?im)^(vsup|Vdd)\s+vdd\s+(gnd|0)\s+(dc\s+)?[\d.]+[ \t]*$',lambda m:f'{m.group(1)} vdd {m.group(2)} DC __VDD__',tail)
    tb=head+'.include ./dut.spice\n'+tail
    assert '__VDD__' in tb and '__TEMP__' in tb, f'{cid}: supply/temperature placeholders not substituted'
    out=HERE/'references'/cid; out.mkdir(parents=True,exist_ok=True)
    (out/'dut.spice').write_text(dut_text)
    (out/'params.cir').write_text('* no separate sizing file: values are inline in dut.spice\n')
    (out/'testbench.cir').write_text(tb)
    (out/'.spiceinit').write_text('set ngbehavior=hsa\nset skywaterpdk\noption sparse\n')
    ev=(HERE/'evaluator_flat.py').read_text().replace('__KIND__',repr(which)).replace('__SUPPLIES__',repr(tuple(c['supplies'])))
    (out/'evaluator.py').write_text(ev)
    spec=dict(circuit_id=cid,subckt=f'{which} flat deck',family=c['family'],split=c['split'],
      source=dict(dataset='project-authored',
        design_basis=('self-biased beta-multiplier current reference' if which=='B1'
                      else 'bandgap voltage reference, corrected from the Sizing Suite sky130_bgr topology')),
      simulator='ngspice 45.2',pdk='pinned SKY130 open_pdks 54435919',
      conditions=dict(supply_V=c['supplies'],temperature_C=TEMPS,corner='tt'),
      visible_specs=FLAT_SPECS[which],
      spec_note=('Bands frozen in stage 3 before any fault was generated. Startup is deliberately '
                 'not a visible metric: it belongs to the hidden suite.'),
      mutable_files=['dut.spice'],
      protected_files=['testbench.cir','evaluator.py','spec.json','.spiceinit','the PDK tree'])
    (out/'spec.json').write_text(json.dumps(spec,indent=1))
    return out,spec['subckt']
BUILDERS={'loadbench':build_loadbench,'fan_smc':build_fan_smc,'filter':build_filter,'flat':build_flat}
def build(cid):
    c=CIRCUITS[cid]; out,sub=BUILDERS[c['kind']](cid,c)
    print(f'  built {cid:16s} subckt={sub}')
    return out
if __name__=='__main__':
    for cid in (sys.argv[1:] or list(CIRCUITS)): build(cid)
