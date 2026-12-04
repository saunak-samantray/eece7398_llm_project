"""Offline checks for the team-supplied model experiment configuration."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

PIN_FIELDS = {'model','cli_version','effort','thinking'}
FLAGS = ('--bare','--restricted','--setting-sources','--settings','--no-session-persistence',
         '--disable-slash-commands','--strict-mcp-config','--mcp-config','--allowedTools','--tools',
         '--output-format','--model','--effort','--permission-mode')


def config(path):
    if not path:
        raise ValueError('real-agent run requires --experiment-config with approved pins')
    record = json.loads(Path(path).read_text())
    if (not isinstance(record, dict) or set(record) != PIN_FIELDS
            or not isinstance(record['model'], str)
            or not re.fullmatch(r'claude-[a-z0-9.-]*[0-9][a-z0-9.-]*', record['model'])
            or 'latest' in record['model'] or not isinstance(record['cli_version'], str)
            or not re.fullmatch(r'\d+\.\d+\.\d+', record['cli_version'])
            or record['effort'] not in ('low','medium','high','xhigh','max')
            or type(record['thinking']) is not bool):
        raise ValueError('expected explicit versioned model, CLI version, effort and Boolean thinking')
    return record


def outside_project(directory):
    base = Path(directory).resolve()
    for parent in (base, *base.parents):
        git = parent/'.git'
        if git.is_file() or (git/'HEAD').is_file() or any(
                (parent/name).exists() for name in ('CLAUDE.md','.claude','CLAUDE.local.md')):
            raise ValueError(f'agent context root inherits project or Claude settings at {parent}')
    return base


def clean_env(home, credentials=False):
    env = dict(PATH=os.defpath, HOME=str(home), CLAUDE_CONFIG_DIR=str(home/'.config'),
               CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1', LANG='C.UTF-8')
    if credentials and os.environ.get('ANTHROPIC_API_KEY'):
        env['ANTHROPIC_API_KEY'] = os.environ['ANTHROPIC_API_KEY']
    return env


def preflight(binary, pins, live_root):
    root = outside_project(live_root)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        def inspect(*args):
            return subprocess.run([binary,*args],cwd=tmp,env=clean_env(Path(tmp)),
                                  text=True,capture_output=True,timeout=30,check=True).stdout
        version = inspect('--version').strip()
        if version.split()[:1] != [pins['cli_version']]:
            raise ValueError(f'CLI version mismatch: {version}')
        help_text = inspect('--help')
        missing = [flag for flag in FLAGS if not re.search(re.escape(flag)+r'(?=[ ,\n=])', help_text)]
        if missing:
            raise ValueError(f'CLI flags missing: {missing}')
        # max-turns is accepted but hidden from help in some builds. A subcommand
        # parser check terminates at version without entering print/model mode.
        from agents import claude_cmd
        command = claude_cmd('C', model=pins['model'], work=Path(tmp), pins=pins)
        if inspect(*command[3:], '--version').strip() != version:
            raise ValueError('configured CLI flags failed the version-only parser check')
    from broker_probe import permissions
    permissions(root)
    digest=hashlib.sha256()
    with open(binary,'rb') as stream:
        for block in iter(lambda: stream.read(1024*1024),b''):
            digest.update(block)
    return dict(pins=pins, cli_version=version, binary_sha256=digest.hexdigest(),
                public_tools={'A':['read_task','submit_candidate'],'BC':['read_task','submit_candidate','simulate']},
                context='external cwd, ephemeral HOME/config, bare, restricted, empty setting sources',
                host_acceptance='managed policy, client negotiation and effective runtime context require host verification')


if __name__=='__main__':
    from agents import CLAUDE
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--experiment-config',required=True)
    parser.add_argument('--live-root',required=True)
    args=parser.parse_args()
    print(json.dumps(preflight(CLAUDE,config(args.experiment_config),args.live_root),indent=2))
