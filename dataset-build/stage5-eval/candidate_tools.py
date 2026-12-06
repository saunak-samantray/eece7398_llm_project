"""Stdio task tools. Tool arguments contain data only; all paths come from the harness."""
import contextlib
import io
import json
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import candidates
from simulate import feedback

TOOLS = {
    'read_task': ('Read the instructions, public specs and latest accepted pair.', {}),
    'submit_candidate': ('Submit both complete netlists and the associated diagnosis.',
                         {'dut': 'string', 'params': 'string', 'diagnosis': 'object'}),
    'simulate': ('Measure the latest candidate or starting pair once at nominal.', {}),
}


def handle(work, method, params):
    if method == 'initialize':
        return dict(protocolVersion='2024-11-05', capabilities={'tools': {}},
                    serverInfo={'name':'circuit','version':'1'})
    if method == 'ping':
        return {}
    with candidates.transaction(work) as db:
        condition, = db.execute('SELECT condition FROM task').fetchone()
    if method == 'tools/list':
        return {'tools': [dict(name=name, description=description, inputSchema=dict(
            type='object', properties={k: {'type': v} for k,v in fields.items()},
            required=list(fields), additionalProperties=False)) for name,(description,fields) in TOOLS.items()
            if condition != 'A' or name != 'simulate']}
    if method != 'tools/call':
        raise ValueError('unsupported method')
    name, args = params['name'], params.get('arguments', {})
    try:
        if name not in TOOLS or not isinstance(args, dict) or set(args) != set(TOOLS[name][1]):
            raise candidates.Denied('unknown operation or unexpected arguments')
        if name == 'read_task':
            _, _, pair, _ = candidates.snapshot(work)
            message = json.dumps({'TASK.md': (work/'TASK.md').read_text(),
                                  'spec.json': json.loads((work/'spec.json').read_text()),
                                  **dict(zip(candidates.FILES, (data.decode() for data in pair)))})
        elif name == 'submit_candidate':
            if not isinstance(args['diagnosis'], dict) or not all(isinstance(args[k],str) for k in ('dut','params')):
                raise candidates.Denied('invalid submission fields')
            number,key = candidates.submit_from_broker(work,(args['dut'].encode(),args['params'].encode()),args['diagnosis'])
            message = f'Accepted candidate {number} ({key}).'
        else:
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                rc = feedback(work, submitted=True)
            return dict(content=[dict(type='text', text=output.getvalue())], isError=rc != 0)
        return dict(content=[dict(type='text',text=message)],isError=False)
    except candidates.Denied as exc:
        return dict(content=[dict(type='text',text=str(exc))],isError=True)


def main():
    work = Path(sys.argv[1]).resolve()
    for line in sys.stdin:
        req = {}
        try:
            req = json.loads(line)
            if not isinstance(req, dict):
                raise ValueError('invalid request object')
            if 'id' not in req:
                continue
            if not isinstance(req.get('params',{}),dict) or not isinstance(req.get('method'),str):
                raise ValueError('invalid request envelope')
            result = handle(work, req['method'], req.get('params', {}))
            reply = {'result':result}
        except (ValueError, KeyError, TypeError):
            reply = {'error':{'code':-32602,'message':'invalid request or arguments'}}
        except (Exception, SystemExit):
            with (work.parent/'broker-errors.log').open('a') as stream:
                traceback.print_exc(file=stream)
            reply = {'error':{'code':-32603,'message':'broker operation unavailable'}}
        print(json.dumps({'jsonrpc':'2.0','id':req.get('id') if isinstance(req,dict) else None,**reply}), flush=True)


if __name__ == '__main__':
    main()
