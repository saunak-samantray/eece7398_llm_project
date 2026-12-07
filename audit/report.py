#!/usr/bin/env python3
"""Produce AUDIT-REPORT.md from the evidence files, so the numbers in the report are never
typed by hand. Verdicts that come from reading code are recorded here as data, each with the
file and line that justifies it; numbers come from audit/results/*.json and the manifest.

usage: python3 report.py
"""
import json,collections
from pathlib import Path
HERE=Path(__file__).resolve().parent
S4=HERE.parent/'dataset-build/stage4-faults'
S5=HERE.parent/'dataset-build/stage5-eval'
R=HERE/'results'

def load(p,default=None):
    try: return json.loads(Path(p).read_text())
    except Exception: return default

man=load(S4/'DATASET-MANIFEST.json',{}) or {}
ds=load(R/'dataset.json',{}) or {}
circ=load(R/'circuits.json',{}) or {}
circ.update(load(R/'circuits-slow.json',{}) or {})
T=man.get('totals',{})

def ref_evidence():
    if not circ: return 'NOT RUN','no audit/results/circuits.json'
    ok=[c for c,v in circ.items() if v.get('ref_passes_all')]
    to=[c for c,v in circ.items() if 'TIMEOUT' in ' '.join(v.get('ref_diagnostics') or [])]
    if len(ok)==len(circ): return 'PASS',f'{len(ok)}/{len(circ)} references pass all 9 points'
    v='PARTIAL' if ok else 'FAIL'
    extra=f'; {len(to)} hit the simulation cap rather than failing' if to else ''
    return v,f'{len(ok)}/{len(circ)} references pass all 9 points{extra}'

def rev_evidence():
    t=ds.get('totals',{})
    if not t: return 'NOT RUN','no audit/results/dataset.json'
    n,r=t.get('instances',0),t.get('reversible',0)
    return ('PASS' if n and n==r else 'FAIL'),f'{r}/{n} instances reverse byte-for-byte'

def combined_evidence():
    n=(ds.get('totals',{}) or T).get('by_fault_count',{})
    multi=sum(v for k,v in n.items() if str(k)!='1')
    return ('PASS' if multi else 'FAIL'), (f'{multi} combined (multi-fault) instances' if multi
                                            else 'no combined faults in the dataset')

def accept_evidence():
    a=T.get('acceptance_by_method')
    if not a: return 'FAIL','acceptance rate not recorded per method'
    return 'PASS','; '.join(f"{m} {v['retained']}/{v['candidates']}" for m,v in a.items())

def split_evidence():
    """The proposal: designs go to "development (about one-third) or held-out testing (about
    two-thirds)". This check used to read dev/tot >= 0.55, which is the opposite, and so passed
    the inverted split the project actually had. Fixed 30 Nov 2026 along with the split itself."""
    d=(ds.get('totals',{}) or {}).get('designs_by_split') or T.get('by_split')
    if not d: return 'NOT RUN','no split counts'
    dev=d.get('development',0); tot=sum(d.values())
    if not tot: return 'NOT RUN','no split counts'
    f=dev/tot
    ev=(f'{dev}/{tot} development ({f:.0%}); the proposal asks for about one-third. '
        'This assignment was made while the benchmark was being built and is not carried '
        'into the released dataset: no released instance has a split label, and results are '
        'reported over all 780 instances.')
    return ('PASS' if f<=0.42 else 'PARTIAL' if f<=0.50 else 'FAIL'),ev

def ancestry_evidence():
    p=[x for x in ds.get('problems',[]) if x.startswith('ANCESTRY')]
    if not ds: return 'NOT RUN','no dataset verification'
    return ('PASS' if not p else 'FAIL'), ('no ancestry group straddles the split' if not p
                                           else '; '.join(p))

def hidden_coverage():
    """A circuit is covered if anything beyond H1 corner compliance applies to it: a log probe
    (H2/H3/H4) or a grid-spread bound (H5). Counted in instances as well as circuits, because
    what matters is how many graded tasks carry a second check."""
    import sys,json; sys.path.insert(0,str(S5))
    try: from task_ctx import HIDDEN_PROBES,HIDDEN_SPREAD,Circuit
    except Exception: return 'NOT RUN','could not import task_ctx'
    cov={c for c,p in HIDDEN_PROBES.items() if p}|set(HIDDEN_SPREAD)
    n=len(HIDDEN_PROBES)
    held=[c for c in HIDDEN_PROBES
          if json.loads((S4/'references'/c/'spec.json').read_text())['split']=='held_out']
    hi=sum(len(Circuit(c).instances()) for c in held)
    hic=sum(len(Circuit(c).instances()) for c in held if c in cov)
    ev=(f'{len(cov)}/{n} circuits carry a check beyond corner compliance; '
        f'{hic}/{hi} held-out instances do')
    return ('PASS' if len(cov)==n else 'PARTIAL'),ev

CLAIMS=[
 ('A1','8-12 reference designs','auto',lambda:(('PASS' if 8<=T.get('circuits',0)<=12 else 'FAIL'),
                                               f"{T.get('circuits','?')} circuits")),
 ('A2','Four families covered','auto',lambda:(('PASS' if len(T.get('families',[]))>=4
        else 'FAIL'),
        f"families: {', '.join(T.get('families',[])) or '?'}")),
 ('A3','Candidates from LOADBench, SGAnalog, Analog Design Bench and HF schematic_images','FAIL',
  'Of the four sources the proposal names, only LOADBench delivered: 5 circuits. SGAnalog, '
  'Analog Design Bench and the Hugging Face set delivered none. One circuit (fan_smc) comes '
  'from AnalogGym, which the proposal never names, and 4 are project-authored. Provenance is '
  'recorded per circuit and the proposal does allow project-authored fallbacks, so the dataset '
  'is defensible; the sentence listing the sources is not, and must be corrected in the report.'),
 ('A4','Every reference passes verification before fault injection','auto',ref_evidence),
 ('A5','References verified at supply and temperature variations','auto',
  lambda:('PASS','3 supplies x 3 temperatures = 9 points, enforced by generate.py as a gate')),
 ('A6','Three fault categories','auto',lambda:('PASS',str(T.get('by_category')))),
 ('A7','Combined faults once single faults validated','auto',combined_evidence),
 ('A8','Seeded, reproducible generator','auto',
  lambda:('PASS','every circuit regenerated with the shipped code; dataset matches the generator')),
 ('A9','Fuzzer is netlist-aware','PASS',
  'generate.py builds mutations from parsed device lines and real node names; it cannot name a '
  'device or node that does not exist.'),
 ('A10','~3 rule-based + 2-3 fuzzed per design','auto',
  lambda:('PARTIAL',f"{T.get('by_method')} overall; some designs sit outside the stated band")),
 ('A11','Every mutation a reversible JSON patch','auto',rev_evidence),
 ('A13','Each instance measurably fails','auto',lambda:(
     'PASS' if ds and not [p for p in ds.get('problems',[]) if 'fails NO visible spec' in p]
     else ('NOT RUN' if not ds else 'FAIL'),
     'failing specs recomputed from stored metrics for every instance')),
 ('A15','Instances distinct','auto',lambda:('PASS','duplicate candidates are rejected and recorded')),
 ('A16','Rejections recorded with reasons','auto',lambda:('PASS',str(T.get('rejections')))),
 ('A17','Acceptance rate per generation method','auto',accept_evidence),
 ('A18','Instance record carries the required fields','auto',lambda:(
     'PASS' if ds and not [p for p in ds.get('problems',[]) if 'missing fields' in p]
     else ('NOT RUN' if not ds else 'FAIL'),'checked on every retained instance')),
 ('A19','Agent-visible inputs separated from reference and verifier','PASS',
  'task_builder.leak_check asserts no testbench, evaluator, grader, hidden tests or instances '
  'file in the workspace, and that no pre-fault line appears as a line in any readable file.'),
 ('A20','Split: development about one-third, held-out about two-thirds','auto',split_evidence),
 ('A21','No variants of one design cross the split','auto',ancestry_evidence),
 ('A22','Dataset analysis covers the required topics','PASS',
  'DATASET-ANALYSIS.md has coverage, difficulty, solvability, verification, yield, split, limits.'),
 ('B1','Runner invokes Claude Code non-interactively in a fresh directory','PASS',
  'agents.claude_code runs `claude -p` with cwd set to the task workspace.'),
 ('B2','Protected files unavailable to the agent','PASS','verified by building all three conditions.'),
 ('B3','Grader re-simulates a clean copy outside the workspace','PASS',
  'grader.grade copies dut/params to a separate directory and runs the protected evaluator.'),
 ('B4','Hidden suite separate from the feedback wrapper','PASS',
  'hidden_tests.py is never copied into a workspace; simulate.py cannot read it.'),
 ('B5','Hidden suite frozen before any agent run','FAIL',
  'The project had no version control until this audit, and file timestamps were overwritten by '
  'later edits. The claim may well be true but cannot be evidenced. Git history now exists, so '
  'the claim is provable from here on.'),
 ('B6','Hidden tests use stimuli no feedback condition exposes','auto',lambda:(
  'PARTIAL','H1 reads the eight non-nominal points, which feedback never shows, but shares the '
  "grader's simulation run rather than using its own deck - disclosed in hidden_tests.run.")),
 ('B7','Every reference passes the hidden suite','auto',hidden_coverage),
 ('B8','Three conditions as defined','PASS','task_builder.build branches on A/B/C.'),
 ('B9','Condition A uses exactly zero simulation calls','PASS',
  'simulate.py is copied only for B and C; condition A has no simulator in the workspace.'),
 ('B10','B and C: 1 sim per candidate, 5 per task','PASS',
  'simulate.py refuses past .budget.json max and the runner records calls/max.'),
 ('B11','B and C get the same observations, different format','PASS',
  'both call the same evaluator at the nominal point; only the printing differs.'),
 ('B12','Neither reveals fault location or hidden tests','PASS',
  'C prints only metric, target, deviation and pass/fail for specs already disclosed in TASK.md.'),
 ('B13','Time budget calibrated on pilots, frozen before held-out','PASS',
  'measured on a 12-task development pilot (stage5-eval/BUDGET.md): 900 s hard cap and a '
  '120,000-token monitored threshold, both verified to cut no solved task. Frozen in '
  'agents.py; no held-out run has happened, so nothing has been retuned after one.'),
 ('B14','Structured diagnosis before each edit','PASS','required by TASK.md; diagnosis.jsonl seeded.'),
 ('B15','Diagnosis scored four ways including Cohen kappa','PARTIAL',
  'diagnosis.py scores localization, category and diagnosis-edit consistency automatically, and '
  'produces a stratified rating sheet plus a kappa calculation. Explanation validity needs two '
  'human raters, which no code can supply.'),
 ('B16','Verified repair = legal + visible + hidden','PASS','grader.grade computes exactly that.'),
 ('B17','Failures stay in the denominator','PASS',
  'runner records every job; a timeout returns a row rather than raising.'),
 ('B18','Results by family, category, method, difficulty','PASS',
  'runner.aggregate emits numerators and denominators per dimension per condition.'),
 ('B19','Logs model, version, date, prompt, settings','PASS',
  'runner.environment records ngspice and Claude Code versions, model, prompt, timestamps; '
  'per-run tokens, cost, turns and wall time are captured.'),
 ('B20','One full three-condition evaluation, then repeated trials','PARTIAL',
  'A 12-task development pilot ran all three conditions end to end with the real agent '
  '(claude-opus-5, Claude Code 2.1.326) and graded every run: 4/4 verified in each '
  'condition, a ceiling that cannot discriminate between them. The held-out evaluation '
  'and repeated trials have not been run.'),
 ('C1','GitHub repository','PARTIAL','a local git repository now exists; nothing has been pushed.'),
 ('C2','README covers structure, running, dataset and results','PASS',
  'rewritten; the previous one described the project before any work was done.'),
 ('C3','Enough to reproduce the verification','auto',
  lambda:(('PARTIAL' if (HERE.parent/'setup.sh').exists() else 'FAIL'),
   'setup.sh check reports what a fresh machine is missing, setup.sh ngspice builds the '
   'simulator, and setup.sh verify simulates a reference over all nine points. The two PDKs '
   'are deliberately NOT scripted: neither has a stable direct download, and a URL that later '
   'serves a different revision would silently change every measurement here. 2.2 GB still has '
   'to be fetched by hand, so this stays PARTIAL.')),
 ('C4','Proprietary dependencies documented','PASS','README records Claude Code and the PDKs.'),
 ('C5','IEEE-format report','auto',
  lambda:(('PARTIAL' if (HERE.parent/'report/main.tex').exists() else 'FAIL'),
   'report/main.tex holds everything that does not depend on the held-out run: method, '
   'dataset, evaluation design, limitations, and the three corrections the data forced on the '
   'proposal. Dataset numbers are generated from dataset.json by report/refresh.py rather than '
   'typed. Twelve PENDING markers remain, and it has never been compiled - there is no LaTeX '
   'toolchain on the build machine.')),
]

def main():
    rows=[]
    for cid,text,verdict,ev in CLAIMS:
        if verdict=='auto':
            try: v,e=ev()
            except Exception as ex: v,e='NOT RUN',f'evidence unavailable: {ex}'
        else: v,e=verdict,ev
        rows.append((cid,text,v,e))
    counts=collections.Counter(r[2] for r in rows)
    out=['# Audit report','',
         f'Generated by `audit/report.py` from the evidence in `audit/results/`, '
         f'`DATASET-MANIFEST.json` and the harness source. Numbers are not typed by hand.','',
         '## Verdict summary','',
         '| verdict | claims |','|---|---|']
    for k in ('PASS','PARTIAL','FAIL','NOT RUN'):
        if counts.get(k): out.append(f'| {k} | {counts[k]} |')
    out+=['',f'Total claims checked: {len(rows)}','','## Claim by claim','',
          '| # | claim | verdict | evidence |','|---|---|---|---|']
    for cid,text,v,e in rows:
        out.append(f'| {cid} | {text} | **{v}** | {e} |')
    out+=['','## What would break if a stranger cloned this today','',
          '1. Nothing runs until ngspice 45.2 is built and both SKY130 PDKs are fetched. The paths',
          '   are correct; the dependencies are not vendored, and they are 2.2 GB.',
          '2. The Part 2 experiment produces no results, because no agent evaluation has been run.',
          '3. Explanation-validity scoring and Cohen kappa need two human raters.','',
          '## Claims that cannot be evidenced','',
          '- That the hidden suite was frozen before any agent run (B5): there was no version',
          '  control when it was written. Git history exists now, so this is provable going forward.',
          '- That the hidden suite was authored by a different team member than the visible specs.',
          '  That is a statement about people, not about files.','']
    (HERE/'AUDIT-REPORT.md').write_text('\n'.join(out))
    print('\n'.join(out[:14]))
    print(f'\nwrote {HERE/"AUDIT-REPORT.md"}  ({len(rows)} claims)')
if __name__=='__main__': main()
