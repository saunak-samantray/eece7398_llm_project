"""Model-free stdio client for checking the actual broker in a disposable workspace."""
import json
from pathlib import Path
import sys


def requests(work, calls, timeout=60):
    script = Path(__file__).with_name('candidate_tools.py')
    messages = [dict(id=1,method='initialize',params=dict(protocolVersion='2024-11-05',
                capabilities={},clientInfo={'name':'preflight','version':'1'})),
                dict(method='notifications/initialized'),dict(id=2,method='tools/list')]
    for i, name in enumerate(calls, 3):
        messages.append(dict(id=i,method='tools/call',params={'name':name,'arguments':{}}))
    data = ''.join(json.dumps({'jsonrpc':'2.0',**m})+'\n' for m in messages)
    from proc import run_contained
    result = run_contained([sys.executable,'-I',str(script.resolve()),str(work.resolve())],
                           input=data,capture_output=True,text=True,cwd=work,timeout=timeout)
    if result.returncode:
        raise RuntimeError(f'broker exited {result.returncode}: {result.stderr[-1000:]}')
    replies = [json.loads(line) for line in result.stdout.splitlines()]
    if [r.get('id') for r in replies] != list(range(1,len(calls)+3)) or any('error' in r for r in replies):
        raise ValueError('broker returned incomplete responses or a protocol error')
    if replies[0]['result']['protocolVersion']!='2024-11-05':
        raise ValueError('broker protocol mismatch')
    return [r['result'] for r in replies[1:]]


def permissions(root):
    import candidates
    import tempfile
    for condition in 'ABC':
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            work=Path(tmp)/'public'
            work.mkdir()
            (work/'dut.spice').write_text('R1 a 0 1k\n')
            (work/'params.cir').write_text('.param x=1\n')
            (work/'TASK.md').write_text('fixture')
            (work/'spec.json').write_text('{}')
            candidates.initialize(work,condition,5,'fixture')
            listing, read, *rest = requests(work,['read_task']+(['simulate'] if condition=='A' else []))
            expected={'read_task','submit_candidate'} | ({'simulate'} if condition!='A' else set())
            if {t['name'] for t in listing['tools']}!=expected or read.get('isError'):
                raise ValueError('broker capability mismatch')
            if set(json.loads(read['content'][0]['text']))!={'dut.spice','params.cir','spec.json','TASK.md'}:
                raise ValueError('unexpected broker read surface')
            if condition=='A' and not rest[0]['isError']:
                raise ValueError('condition A granted a simulation')
