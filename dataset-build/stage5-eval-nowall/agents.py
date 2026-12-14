#!/usr/bin/env python3
"""Agent implementations. The real Claude Code agent plugs in here as one more function with the
same signature: agent(workdir, condition, instance) -> dict.

Stubs exist so the surrounding loop - isolation, feedback, budget, grader, metrics - can be proven
without model access. They are NOT a substitute for the experiment and are never reported as one.
"""
import json,os,subprocess,sys,shutil,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import candidates
import experiment
from proc import run_contained
import stream_run
from patches import apply_any as apply
from task_builder import public_netlist, starting_netlist
from task_ctx import Circuit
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
def _reverse_starting_patch(w, inst):
    filename = inst['target_file']
    original = starting_netlist(inst, Circuit(inst['circuit_id']), filename)
    candidate = w / filename
    if candidate.read_bytes() != public_netlist(original):
        raise ValueError('candidate no longer matches its starting netlist')
    restored = apply(original, inst['patch'], reverse=True)
    candidate.write_bytes(public_netlist(restored))


def oracle(w,cond,inst):
    """Applies the exact inverse of the injected patch. A true repair: the grader MUST accept it.
    This is the loop's correctness test, not a model."""
    out=_sim(w) if cond in ('B','C') else None
    _diag(w,{'suspected':[inst['target'].split(':')[0].split()[0]],'category':inst['category'],
             'explanation':'known-good inverse applied (oracle)','intended_edit':'revert the injected change'})
    _reverse_starting_patch(w, inst)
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
    _reverse_starting_patch(w, inst)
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
AGENT_PROMPT=("Use read_task to read TASK.md, specs and the starting netlists. "
              "Use submit_candidate to submit the complete pair and its diagnosis. "
              "Only the latest accepted candidate is final.")
def claude_cmd(cond,max_turns=30,model=None,work=None,pins=None):
    names=['read_task','submit_candidate']
    if cond in ('B','C'):
        names.append('simulate')
    config={'mcpServers': {'circuit': {'command':sys.executable, 'args':[
        '-I', str(Path(__file__).with_name('candidate_tools.py')), str(Path(work or '.').resolve())]}}}
    # No --bare: under it the CLI reads only an API key, never a sign-in, so the whole
    # team would need paid credits. Everything --bare also switched off is either still
    # off by another flag here (settings, slash commands, foreign MCP config, the tool
    # surface) or checked by the preflight (a CLAUDE.md in the user's config directory).
    cmd=[CLAUDE,'-p',AGENT_PROMPT,'--tools','','--restricted','--setting-sources','','--no-session-persistence','--disable-slash-commands',
         '--strict-mcp-config','--mcp-config',json.dumps(config),
         '--allowedTools',*[f'mcp__circuit__{name}' for name in names],
         '--permission-mode','dontAsk','--max-turns',str(max_turns),
         # A hard cost ceiling per run. The wall kills the CLI and takes its accounting with
         # it; this ends the run cleanly and still prints a result envelope.
         '--max-budget-usd',str(MAX_BUDGET_USD),
         # stream-json, not json: json prints one object when the run ENDS, so a run killed
         # at the wall prints nothing and its tokens, turns and cost are lost. See stream_run.
         '--output-format','stream-json','--verbose']
    if model: cmd+=['--model',model]
    if pins:
        cmd += ['--effort',pins['effort'],'--settings',json.dumps({'alwaysThinkingEnabled':pins['thinking']})]
    return cmd
# Budgets. TIME is a hard cap: the runner kills the process. TOKENS are monitored and
# reported, not enforced - the CLI offers no token ceiling, and the proposal says
# "non-enforceable thresholds will be monitored and reported rather than claimed as hard caps".
# Both are None until a development pilot measures them (see budget.py); writing a number here
# before that measurement would be the guess the proposal exists to avoid.
# FROZEN 29 Nov 2026 from the development pilot (12 real tasks, see BUDGET.md).
# At these values budget.py reports would_cut_a_SOLVED_task: 0. Measured p90 was 577 s /
# 96,463 tokens; the worst single task cost $2.16. Do not retune after a held-out run.
# RETUNED for the no-wall pilot, 9 December 2026. stage5-eval keeps 900 and is untouched.
#
# The frozen 900 s came from a 12-task development pilot whose p90 was 577 s, and budget.py
# reported would_cut_a_SOLVED_task: 0 at that value. The held-out run then produced 25
# timeouts, and on lb_opamp_43_9 all 8 of them landed on exactly the 4 subtle tasks that
# failed - a regime the development pilot never contained. This directory exists to measure
# those tasks again with the wall moved, as a SEPARATE experiment. Its numbers may not be
# pooled with the pre-registered 228.
#
# The wall is raised, not removed. The 4 runs on lb_opamp_43_9 that finished near 900 s used
# 97,900 to 121,086 tokens against a 120,000 budget that is monitored and NOT enforced, and
# 3 to 9 turns of the 30 allowed. With the clock gone, nothing else bounds a run, so a finite
# ceiling is the cost control.
WALL_CEILING_S=2700
# Per-run cost ceiling. At 900 s these tasks reached $1.64-$2.24; three times the clock with
# autocompaction firing can go well past that, and --max-turns 30 will not bind first.
MAX_BUDGET_USD=10.0
TIME_BUDGET_S=2700
TOKEN_BUDGET=120000

def res_edits(w):
    return candidates.snapshot(w)[0]


def claude_code(w,cond,inst,model=None,max_turns=30,timeout=None,token_budget=None,pins=None):
    """Run the CLI in the task directory with the configured broker tool surface."""
    import time
    timeout=min(timeout or TIME_BUDGET_S, TIME_BUDGET_S, WALL_CEILING_S)
    token_budget=token_budget or TOKEN_BUDGET
    cmd=claude_cmd(cond,max_turns,model,w,pins); t0=time.time()
    # stream_run.run_streaming, not run_contained: it keeps the same process-group containment
    # (the CLI spawns simulate.py which spawns ngspice, and an orphan would hold a core for the
    # rest of the batch) but reads stdout line by line and writes each line to disk as it
    # arrives. A run killed at the wall therefore still leaves its turns and its token usage
    # behind, which is the whole reason this directory exists.
    trace=w.parent/'agent-stream.jsonl'
    run=stream_run.run_streaming(cmd, cwd=w,
                                 env=experiment.clean_env(w.parent/'cli-home', credentials=True),
                                 timeout=timeout, trace_path=trace)
    envelope, turn_detail = stream_run.parse_stream(run['stdout'])
    stream_meta=dict(time_budget_s=timeout, wall_ceiling_s=WALL_CEILING_S,
                     turn_count_stream=len(turn_detail),
                     first_turn_at_s=turn_detail[0]['at_s'] if turn_detail else None,
                     last_turn_at_s=turn_detail[-1]['at_s'] if turn_detail else None,
                     stream_trace='agent-stream.jsonl', turns_detail=turn_detail)
    if run['timed_out']:
        # the proposal submits the latest legal candidate at termination; a timeout is a
        # measurement, not a lost trial, so it is recorded with whatever the agent left behind.
        # Unlike stage5-eval, what it left behind now includes its usage, recovered from the
        # assistant turns that reached us before the kill and flagged usage_recovered so it is
        # never mistaken for a figure the CLI itself reported. cost_usd stays None: only the
        # result envelope carries a price, and a killed run never prints one.
        part=stream_run.partial_usage(turn_detail)
        part.pop('turns',None)      # not num_turns; see turn_count_stream
        return dict(edits=None,sim_calls=0,wall_s=run['wall_s'],
                    exit_code=None,timed_out=True,timeout_s=timeout,
                    cost_usd=None,usage_recovered=True,
                    token_budget=token_budget,
                    over_token_budget=(part['tokens_total'] > token_budget
                                       if part['tokens_total'] is not None else None),
                    result=f'TIMEOUT after {timeout}s',
                    **part, **stream_meta)
    # Downstream classification below is stage5-eval's, unchanged. It reads p.stdout, p.stderr
    # and p.returncode, so the stream is handed back in exactly that shape.
    raw='\n'.join(line for _,line in run['stdout'])
    p=types.SimpleNamespace(stdout=json.dumps(envelope) if envelope else raw,
                            stderr=run['stderr'], returncode=run['returncode'])
    out=p.stdout or ''
    usage=dict(stream_meta)
    usage['usage_recovered']=False
    try:
        j=json.loads(out)
        if isinstance(j, dict): envelope=j
        u=j.get('usage') or {}
        # input+output is what the budget counts; cache reads are reported separately because
        # they are billed differently and would inflate a token cap that is meant to bound work
        counts = [u.get('input_tokens'), u.get('cache_creation_input_tokens', 0), u.get('output_tokens')]
        has_counts = all(type(v) is int and v >= 0 for v in counts)
        tin = sum(counts[:2]) if has_counts else None
        tout = counts[2] if has_counts else None
        # the CLI reports usage per model; record the id(s) it actually billed rather than
        # the flag we asked for, which is empty when the default model is used
        models=sorted((j.get('modelUsage') or {}).keys()) or None
        usage.update(models=models,turns=j.get('num_turns'),cost_usd=j.get('total_cost_usd'),
                   duration_ms=j.get('duration_ms'),
                   tokens_in=tin,tokens_out=tout,tokens_total=tin+tout if has_counts else None,
                   tokens_cache_read=u.get('cache_read_input_tokens'),
                   result=str(j.get('result'))[:400])
    except Exception: usage.update(raw=out[:400])
    subtype = envelope.get('subtype')
    is_error = envelope.get('is_error') is True
    status = envelope.get('api_error_status')
    error_type = envelope.get('error')
    if isinstance(error_type, dict):
        error_type = error_type.get('type')
    STDOUT_GUARD='[stdout-guard]'
    stderr = '\n'.join(l.replace(STDOUT_GUARD,'',1).strip() if l.strip().startswith(STDOUT_GUARD) else l
                       for l in (p.stderr or '').splitlines()).strip().lower()
    failed = bool(p.returncode or is_error or (type(status) is int and status >= 400)
                  or (isinstance(subtype,str) and subtype.startswith('error_')))
    usage.update(subtype=subtype, is_error=is_error, api_error_status=status, exit_code=p.returncode)
    if failed and (status in (401,403) or error_type=='authentication_error' or
                   'not logged in' in stderr or
                   (not envelope and out.strip().lower()=='not logged in')):
        return dict(edits=0,sim_calls=0,launch_failure=True,error='CLI authentication refused',**usage)
    if failed and not envelope and stderr.startswith(('error: unknown option','error: required option')):
        return dict(edits=0,sim_calls=0,launch_failure=True,error='CLI rejected the configured options',**usage)
    # A run the account would not pay for is a run the agent never got to attempt, exactly
    # like a usage limit. Classed as an agent failure it would be indistinguishable in the
    # results from a genuine failed repair, and --resume would never retry it - so a balance
    # running dry mid-batch would quietly turn the rest of the batch into zeros.
    billing = any(t in (str(usage.get('result') or '') + ' ' + stderr).lower()
                  for t in ('credit balance is too low', 'credit balance too low',
                            'insufficient credit', 'billing'))
    if failed and (status==429 or error_type in ('rate_limit_error','rate_limit') or billing or
                   stderr.startswith(('api error: 429','usage limit reached',"you've hit your usage limit"))):
        return dict(edits=res_edits(w),sim_calls=0,usage_limited=True,
                    error='CLI reported an account limit',partial=bool(usage.get('tokens_total')),**usage)
    if (failed and (status in (500,502,503,504,529) or error_type in ('api_error','overloaded_error'))) or (not failed and not envelope):
        usage.update(service_failure=True,error='CLI service or output contract failure')
    elif subtype=='error_max_budget_usd':
        usage.update(budget_exhausted=True,
                     error=f'run stopped at the --max-budget-usd ceiling (${MAX_BUDGET_USD})')
    elif failed:
        usage['error'] = f'agent ended with exit {p.returncode}, subtype {subtype}'
    if pins and usage.get('models') and usage['models'] != [model]:
        usage.update(configuration_failure=True,error='served model differs from requested model')
    # time_budget_s now arrives inside **usage (stream_meta); naming it here too is a
    # duplicate keyword and a TypeError.
    return dict(edits=None,sim_calls=0,wall_s=round(time.time()-t0,1),
                timed_out=False,
                token_budget=token_budget,
                over_token_budget=(usage['tokens_total'] > token_budget if usage.get('tokens_total') is not None else None),
                **usage)
AGENTS=dict(noop=noop,oracle=oracle,masking=masking,sabotage=sabotage,claude=claude_code)
AGENTS['claude_code']=claude_code      # both spellings reach the real agent
REAL_AGENTS={'claude','claude_code'}   # everything else is a stub, never the experiment
