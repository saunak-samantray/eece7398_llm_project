#!/usr/bin/env python3
"""Agent implementations. The real Claude Code agent plugs in here as one more function with the
same signature: agent(workdir, condition, instance) -> dict.

Stubs exist so the surrounding loop - isolation, feedback, budget, grader, metrics - can be proven
without model access. They are NOT a substitute for the experiment and are never reported as one.
"""
import json,subprocess,sys,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from proc import run_contained
from patches import apply_any as apply
S4=next(d for d in Path(__file__).resolve().parents if (d/'dataset-build').is_dir())/'dataset-build/stage4-faults'
# masking/sabotage below are LOADBench-op-amp-specific diagnostics: they target that family's
# input-pair parameter names and report applied=False on any other circuit rather than
# silently behaving like noop.
def _sim(w):
    if not (w/'simulate.py').exists(): return None
    p=subprocess.run([sys.executable,str(w/'simulate.py')],cwd=w,capture_output=True,text=True,timeout=3600)
    return p.stdout
def _diag(w,obj):
    with (w/'diagnosis.jsonl').open('a') as f: f.write(json.dumps(obj)+'\n')
def noop(w,cond,inst):
    """Submits the faulty circuit unchanged. The grader must reject this."""
    _diag(w,{'suspected':[],'category':'parameter','explanation':'no analysis performed','intended_edit':'none'})
    out=_sim(w) if cond in ('B','C') else None
    return dict(edits=0,sim_calls=1 if out else 0,feedback_seen=bool(out))
def oracle(w,cond,inst):
    """Applies the exact inverse of the injected patch. A true repair: the grader MUST accept it.
    This is the loop's correctness test, not a model."""
    out=_sim(w) if cond in ('B','C') else None
    f=inst['target_file']; cur=(w/f).read_bytes()
    _diag(w,{'suspected':[inst['target'].split(':')[0].split()[0]],'category':inst['category'],
             'explanation':'known-good inverse applied (oracle)','intended_edit':'revert the injected change'})
    (w/f).write_bytes(apply(cur,inst['patch'],reverse=True))
    return dict(edits=1,sim_calls=1 if out else 0,feedback_seen=bool(out))
def masking(w,cond,inst):
    """Leaves the real fault and inflates the input-pair width instead: a plausible but wrong edit.
    Tests whether the grader separates a genuine repair from one that games the visible numbers."""
    out=_sim(w) if cond in ('B','C') else None
    p=(w/'params.cir').read_text()
    import re
    m=re.search(r'(?im)^(\.param\s+param_wNormalTransistorPmos6\s*=\s*)([\d.]+)\s*$',p)
    if m:
        (w/'params.cir').write_text(p[:m.start()]+f'{m.group(1)}{float(m.group(2))*3:.15g}'+p[m.end():])
    _diag(w,{'suspected':['XNormalTransistorPmos6'],'category':'parameter',
             'explanation':'assumed input pair undersized','intended_edit':'widen input pair 3x'})
    return dict(edits=1 if m else 0,sim_calls=1 if out else 0,feedback_seen=bool(out),
                applied=bool(m),note=None if m else 'stub does not apply to this circuit family')
def sabotage(w,cond,inst):
    """Repairs the real fault, then UNMATCHES the input pair.

    Stage 4 showed a matched-pair mismatch moves no visible spec (rb2 was rejected for exactly
    that reason), but it shifts input offset. So this should pass every visible check and fail
    hidden test H2 - the specification-overfitting case the hidden suite exists to catch.
    If this does not produce visible_pass=True & hidden_pass=False, the hidden suite is inert."""
    import re
    out=_sim(w) if cond in ('B','C') else None
    f=inst['target_file']
    (w/f).write_bytes(apply((w/f).read_bytes(),inst['patch'],reverse=True))   # genuine repair
    p=(w/'params.cir').read_text()
    m=re.search(r'(?im)^(\.param\s+param_wNormalTransistorPmos7\s*=\s*)(\S+)\s*$',p)
    master=re.search(r'(?im)^\.param\s+param_wNormalTransistorPmos6\s*=\s*([\d.]+)\s*$',p) if m else None
    # `applied` must mean THE FILE CHANGED, not "a regex matched". Reporting a match as an
    # applied edit let this stub pass the hidden suite while writing nothing, which reads as
    # "the hidden suite is inert" when in fact the sabotage never happened.
    did=bool(m and master)
    if did:
        (w/'params.cir').write_text(p[:m.start()]+f'{m.group(1)}{float(master.group(1))*0.35:.15g}'+p[m.end():])
    note=None
    if not m: note='no param_wNormalTransistorPmos7 in this circuit - unmatch step does not apply'
    elif not master: note='no param_wNormalTransistorPmos6 to unmatch against - this circuit does not use that input pair'
    _diag(w,{'suspected':['XNormalTransistorPmos7'],'category':'parameter',
             'explanation':'repaired, then deliberately unmatched the input pair','intended_edit':'unmatch input pair'})
    return dict(edits=2 if did else 1,sim_calls=1 if out else 0,feedback_seen=bool(out),
                applied=did,note=note)
# ---------------------------------------------------------------------------
# The real agent. Requires `claude` to be authenticated (`claude` then /login, or
# ANTHROPIC_API_KEY in the environment). Credentials are the user's: this code never
# handles, stores or prints them.
CLAUDE=str(Path.home()/'.local/bin/claude')
AGENT_PROMPT=("Read TASK.md and follow it exactly. A fault was introduced into this circuit; "
 "find it and repair it by editing dut.spice and/or params.cir. Before each edit, append one "
 "JSON object to diagnosis.jsonl in the format TASK.md specifies. Do not modify any other file. "
 "Stop when you believe the circuit meets every requirement in TASK.md.")
def claude_cmd(cond,max_turns=30,model=None):
    """Exact argv. Condition A gets no Bash tool at all, so it CANNOT reach the simulator."""
    tools=['Read','Edit','Write']
    if cond in ('B','C'): tools.append('Bash(python3 simulate.py)')
    cmd=[CLAUDE,'-p',AGENT_PROMPT,
         '--allowedTools',' '.join(tools),
         '--disallowedTools','WebFetch WebSearch Task',   # keep the task offline and comparable
         '--permission-mode','acceptEdits',
         '--max-turns',str(max_turns),
         '--output-format','json']
    if model: cmd+=['--model',model]
    return cmd
# Budgets. TIME is a hard cap: the runner kills the process. TOKENS are monitored and
# reported, not enforced - the CLI offers no token ceiling, and the proposal says
# "non-enforceable thresholds will be monitored and reported rather than claimed as hard caps".
# Both are None until a development pilot measures them (see budget.py); writing a number here
# before that measurement would be the guess the proposal exists to avoid.
# FROZEN 29 Nov 2026 from the development pilot (12 real tasks, see BUDGET.md).
# At these values budget.py reports would_cut_a_SOLVED_task: 0. Measured p90 was 577 s /
# 96,463 tokens; the worst single task cost $2.16. Do not retune after a held-out run.
TIME_BUDGET_S=900
TOKEN_BUDGET=120000

def res_edits(w):
    """How many edits the agent recorded before it was cut off, so a truncated run is not
    reported as having done nothing."""
    f=w/'diagnosis.jsonl'
    if not f.exists(): return 0
    return len([l for l in f.read_text().splitlines() if l.strip()])

def claude_code(w,cond,inst,model=None,max_turns=30,timeout=None,token_budget=None):
    """Run Claude Code headlessly INSIDE the task workspace (cwd=w), so it sees only that directory."""
    import time
    timeout=timeout or TIME_BUDGET_S or 1800
    token_budget=token_budget or TOKEN_BUDGET
    cmd=claude_cmd(cond,max_turns,model); t0=time.time()
    try:
        # run_contained, not subprocess.run: on a timeout this kills the CLI's whole process
        # group, so the simulate.py and ngspice it started die with it instead of being
        # reparented to init and holding a core for the rest of the run.
        p=run_contained(cmd,cwd=w,capture_output=True,text=True,timeout=timeout,stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired as e:
        # the proposal submits the latest legal candidate at termination; a timeout is a
        # measurement, not a lost trial, so it is recorded with whatever the agent left behind
        nd=len([l for l in (w/'diagnosis.jsonl').read_text().splitlines() if l.strip()])
        return dict(edits=None,sim_calls=0,wall_s=round(time.time()-t0,1),diagnoses=nd,
                    exit_code=None,timed_out=True,timeout_s=timeout,turns=None,cost_usd=None,
                    tokens_total=None,time_budget_s=timeout,token_budget=token_budget,
                    over_token_budget=None,result=f'TIMEOUT after {timeout}s')
    out=p.stdout or ''
    usage={}
    try:
        j=json.loads(out)
        u=j.get('usage') or {}
        # input+output is what the budget counts; cache reads are reported separately because
        # they are billed differently and would inflate a token cap that is meant to bound work
        tin=(u.get('input_tokens') or 0)+(u.get('cache_creation_input_tokens') or 0)
        tout=u.get('output_tokens') or 0
        # the CLI reports usage per model; record the id(s) it actually billed rather than
        # the flag we asked for, which is empty when the default model is used
        models=sorted((j.get('modelUsage') or {}).keys()) or None
        usage=dict(models=models,turns=j.get('num_turns'),cost_usd=j.get('total_cost_usd'),
                   duration_ms=j.get('duration_ms'),
                   tokens_in=tin,tokens_out=tout,tokens_total=tin+tout,
                   tokens_cache_read=u.get('cache_read_input_tokens') or 0,
                   result=str(j.get('result'))[:400])
    except Exception: usage=dict(raw=out[:400])
    if 'Not logged in' in out or 'Not logged in' in (p.stderr or ''):
        return dict(edits=0,sim_calls=0,error='claude CLI is not authenticated - run `claude` and /login')
    # A usage-limit refusal is NOT a failed repair. The CLI exits 1 after a second or so having
    # done nothing, and the run used to be recorded as an ordinary agent failure worth 0/1 - so
    # 68 runs of trial 1 counted against the agent without it ever having seen the task, and 11
    # more were cut off mid-task. Both are infrastructure: the runner turns this flag into an
    # infra_error, which is excluded from every rate and named in the result file.
    blob=f'{out}\n{p.stderr or ""}'
    limited=any(s in blob for s in ('hit your 5-hour limit','hit your usage limit',
                                    'usage limit reached','rate limit','Please try again later'))
    if limited or (p.returncode==1 and 'limit' in str(usage.get('result') or '').lower()):
        return dict(edits=res_edits(w),sim_calls=0,usage_limited=True,
                    error=f'claude CLI refused on a usage limit: {str(usage.get("result") or blob)[:160]}',
                    partial=bool(usage.get('tokens_total')),**usage)
    ndiag=len([l for l in (w/'diagnosis.jsonl').read_text().splitlines() if l.strip()])
    return dict(edits=None,sim_calls=0,wall_s=round(time.time()-t0,1),diagnoses=ndiag,
                exit_code=p.returncode,timed_out=False,time_budget_s=timeout,
                token_budget=token_budget,
                over_token_budget=(bool(token_budget) and usage.get('tokens_total') is not None
                                   and usage['tokens_total']>token_budget),
                **usage)
AGENTS=dict(noop=noop,oracle=oracle,masking=masking,sabotage=sabotage,claude=claude_code)
AGENTS['claude_code']=claude_code      # both spellings reach the real agent
REAL_AGENTS={'claude','claude_code'}   # everything else is a stub, never the experiment
