"""Ask the pinned CLI one trivial question. Exit 0 only if it answers.

Used as a gate before launching a batch: an aborted batch permanently locks one row per
attempted circuit (runner.py:141 marker guard, runner.py:357-385 real-agent guard), so a
refusing CLI must stop the launch rather than be discovered one cell at a time.
"""
import sys, json, subprocess, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agents, experiment

with tempfile.TemporaryDirectory(prefix='cli-probe-') as tmp:
    cmd = [agents.CLAUDE, '-p', 'Reply with the single word ok.', '--output-format', 'json',
           '--model', 'claude-opus-5', '--max-turns', '1',
           '--effort', 'high', '--settings', json.dumps({'alwaysThinkingEnabled': True})]
    p = subprocess.run(cmd, env=experiment.clean_env(pathlib.Path(tmp), credentials=True),
                       capture_output=True, text=True, timeout=180,
                       stdin=subprocess.DEVNULL)
try:
    j = json.loads(p.stdout or '')
except Exception:
    print('PROBE FAIL: unparseable output; exit=%s stderr=%s' % (p.returncode, (p.stderr or '')[:200]))
    sys.exit(1)
ok = (not j.get('is_error')) and j.get('subtype') == 'success'
print('PROBE %s: subtype=%s is_error=%s api_error_status=%s result=%r'
      % ('PASS' if ok else 'FAIL', j.get('subtype'), j.get('is_error'),
         j.get('api_error_status'), str(j.get('result'))[:160]))
sys.exit(0 if ok else 1)
