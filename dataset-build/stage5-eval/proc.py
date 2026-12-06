#!/usr/bin/env python3
"""Run a child process so that a timeout kills its whole tree, not just the child.

subprocess.run kills only the process it started. Everything in this harness spawns further
processes - the agent CLI runs simulate.py which runs ngspice, and the evaluator runs ngspice -
so on a timeout the grandchildren survived, holding a core each. After the held-out attempt of
1 Dec was stopped, an orphaned evaluator and its ngspice were still running, reparented to init.
Over a four-hour run with a 900 s agent cap, those accumulate and steal the cores that grading
needs.

start_new_session puts the child in a new process group so the group can be signalled as a
whole. It is deliberately NOT used inside the agent workspace: simulate.py's children must stay
in the agent's own group, so that killing a timed-out agent kills them with it.
"""
import os,signal,subprocess

def _killtree(p):
    pg = p.pid  # start_new_session sets the group ID, even if its leader exits first.
    try:
        os.killpg(pg, signal.SIGTERM)
        try:
            p.wait(timeout=2)
        except subprocess.TimeoutExpired:
            pass
        # A terminated leader can leave a simulator or tool server in the group.
        os.killpg(pg, signal.SIGKILL)
    except ProcessLookupError:
        pass

def run_contained(cmd,timeout=None,capture_output=False,text=False,**kw):
    """subprocess.run's contract, minus the orphans. Re-raises TimeoutExpired as run() does,
    so callers that already handle a timeout need no change."""
    if capture_output:
        kw.setdefault('stdout',subprocess.PIPE); kw.setdefault('stderr',subprocess.PIPE)
    data=kw.pop('input',None)
    if data is not None:
        if 'stdin' in kw:
            raise ValueError('input and stdin are mutually exclusive')
        kw['stdin']=subprocess.PIPE
    p=subprocess.Popen(cmd,start_new_session=True,text=text,**kw)
    try:
        out,err=p.communicate(timeout=timeout,**({'input':data} if data is not None else {}))
    except BaseException:
        _killtree(p)
        try: p.communicate(timeout=30)
        except Exception: pass
        raise
    else:
        _killtree(p)
    return subprocess.CompletedProcess(cmd,p.returncode,out,err)
