"""Offline input, feedback and scorer-contract regressions for Stage 5."""
import collections
import contextlib
import importlib.util
import io
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

STAGE = Path(__file__).resolve().parents[1]
ROOT = STAGE.parents[1]
sys.path.insert(0, str(STAGE))
import agents
import diagnosis
import nominal_feedback
import runner
import task_builder
import task_ctx


def wrapper_at(work):
    spec = importlib.util.spec_from_file_location('agent_simulate', work / 'simulate.py')
    wrapper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(wrapper)
    return wrapper


def capture(wrapper):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        return wrapper.main(), out.getvalue()


def electrical_lines(data):
    return [line for line in data.splitlines(keepends=True)
            if line.strip() and not line.lstrip().startswith(b'*')]


class HarnessInputs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.work = self.root / 'workspace'

    def test_all_retained_workspaces(self):
        counts = collections.Counter()
        marked = collections.Counter()
        templates = {}
        schema = '"category": "connectivity|structural|parameter|combined"'
        for cid in task_ctx.all_circuits():
            circ = task_ctx.Circuit(cid)
            for source in ('blatant', 'subtle', 'blatant3'):
                for inst in circ.instances(source=source):
                    counts[source, inst['split']] += 1
                    original = {}
                    for file in ('dut.spice', 'params.cir'):
                        if source == 'blatant':
                            ref = ROOT / 'dataset-release/circuits' / cid
                            path = (ref / 'faults' / inst['name'] / ('faulty_' + file)
                                    if file == inst['target_file'] else ref / 'reference' / file)
                        else:
                            path = ROOT / inst['case'] / file
                        original[file] = path.read_bytes()
                    if any(re.search(rb'^\s*\*\s*removed\b', data, re.I | re.M)
                           for data in original.values()):
                        marked[source, inst['split']] += 1
                    titles = set()
                    for cond in 'ABC':
                        with self.subTest(cid=cid, task=inst['name'], cond=cond):
                            w = task_builder.build(inst, cond, self.work, circ)
                            expected = {'dut.spice', 'params.cir', 'spec.json', 'TASK.md', 'diagnosis.jsonl'}
                            if cond in 'BC':
                                expected.update({'.task.json', '.budget.json', 'simulate.py'})
                                meta = json.loads((w / '.task.json').read_text())
                                self.assertEqual(meta, dict(circuit=cid, nominal=circ.nominal,
                                                           evaluator=str(STAGE/'nominal_feedback.py')))
                            self.assertEqual({f.name for f in w.iterdir()}, expected)
                            for file, raw in original.items():
                                clean = (w / file).read_bytes()
                                self.assertEqual(electrical_lines(raw), electrical_lines(clean))
                                # Only full-line injection annotations may disappear.
                                self.assertEqual(clean, b''.join(line for line in raw.splitlines(True)
                                    if not re.fullmatch(rb'\s*\*\s*removed\s+\S+\s*', line, re.I)))
                            for f in w.iterdir():
                                self.assertNotIn(inst['name'], f.read_text())
                            heading, body = (w/'TASK.md').read_text().split('\n', 1)
                            self.assertRegex(heading, r'^# Circuit repair task [a-f0-9]{32}$')
                            titles.add(heading)
                            self.assertIn(schema, body)
                            self.assertEqual(templates.setdefault((cid, cond), body), body)
                    self.assertEqual(len(titles), 1)
        self.assertEqual(counts, {('blatant', 'held_out'): 52, ('blatant', 'development'): 32,
                                  ('subtle', 'held_out'): 29, ('subtle', 'development'): 16,
                                  ('blatant3', 'held_out'): 16, ('blatant3', 'development'): 8})
        self.assertEqual(marked['blatant', 'held_out'], 24)

    def test_full_line_cleanup_preserves_other_bytes(self):
        data = b'* design note\r\nR1 n 0 1k\r\n\t* ReMoVeD C0\r\n+ tc=0\r\n* layout note\n'
        self.assertEqual(task_builder.public_netlist(data), data.replace(b'\t* ReMoVeD C0\r\n', b''))

    def test_runner_hides_live_path_and_preserves_scoring_key(self):
        circ = task_ctx.Circuit('lb_opamp_47_9')
        inst = next(i for i in circ.instances() if i['category'] == 'combined')
        def observe(w, cond, instance):
            self.assertNotIn(inst['name'], str(w.resolve()))
            self.assertNotIn('runs', w.relative_to(self.root).parts)
            self.assertNotIn(inst['name'], agents.AGENT_PROMPT)
            (w/'diagnosis.jsonl').write_text(json.dumps({'suspected': [instance['patch']['parts'][0]['target']],
                                                        'category': 'combined'}) + '\n')
            return {}
        grade = dict.fromkeys(('legal', 'visible_pass', 'hidden_pass', 'verified_repair'), True)
        with patch.object(runner, 'HERE', self.root), patch.dict(agents.AGENTS, {'fixture': observe}), \
             patch.object(runner.grader, 'grade', return_value=grade):
            row = runner._one((inst, 'C', 'fixture', 1))
        self.assertIsNone(row['agent_error'])
        self.assertEqual(row['instance'], inst['name'])
        tag = f"{circ.cid}__{inst['name']}__C__fixture"
        self.assertTrue((self.root/'runs'/tag/'workspace'/'diagnosis.jsonl').is_file())
        self.assertTrue(diagnosis.score_record(row['diagnosis_records'][0], inst)['category_correct'])

        results = self.root / 'test-run.json'
        results.write_text(json.dumps({'circuits': [circ.cid], 'rows': [row]}))
        with patch.object(diagnosis, 'HERE', self.root), \
             patch.object(sys, 'argv', ['diagnosis.py', 'score', str(results)]), \
             contextlib.redirect_stdout(io.StringIO()):
            diagnosis.main()
        score, = json.loads((self.root/'test-run-diagnosis.json').read_text())['scores']
        self.assertTrue(score['category_correct'])
        if 'start_source' in score:  # Additional provenance recorded by Pratosh's scorer.
            self.assertTrue(score['workspace_found'])
            self.assertIn(score['start_source'], {'case', 'release-verified'})

    def test_inverse_patch_uses_original_bytes(self):
        circ = task_ctx.Circuit('lb_opamp_47_9')
        for name in ('rb4-struct-remove-diode-load', 'cb3-combined'):
            inst = next(i for i in circ.instances() if i['name'] == name)
            task_builder.build(inst, 'A', self.work, circ)
            agents._reverse_starting_patch(self.work, inst)
            for file in ('params.cir', 'dut.spice'):
                self.assertEqual((self.work/file).read_bytes(), (circ.ref/file).read_bytes())

    def test_nominal_replay_all_circuits_and_both_formats(self):
        for cid in task_ctx.all_circuits():
            circ = task_ctx.Circuit(cid)
            ref = ROOT / 'audit/results/work-circuits' / cid / 'ref'
            voltage, temp = circ.nominal_point
            archived_point = ref / f'v{voltage}_T{temp}'
            expected = json.loads((ref/'result.json').read_text())['conditions'][circ.nominal]['metrics']
            calls = []
            def dispatch(argv, **kwargs):
                if argv[0] == sys.executable:
                    self.assertEqual(Path(argv[1]), STAGE/'nominal_feedback.py')
                    with patch.object(sys, 'argv', argv[1:]):
                        self.assertEqual(nominal_feedback.main(), 0)
                    return subprocess.CompletedProcess(argv, 0, '', '')
                else:
                    self.assertEqual(Path(argv[0]).name, 'ngspice')
                    case = kwargs['cwd']
                    self.assertEqual(case.name, archived_point.name)
                    self.assertEqual((case/'testbench.cir').read_bytes(),
                                     (archived_point/'testbench.cir').read_bytes())
                    if (archived_point/'ac_out.txt').exists():
                        shutil.copyfile(archived_point/'ac_out.txt', case/'ac_out.txt')
                    calls.append(case.name)
                    return subprocess.CompletedProcess(argv, 0, (archived_point/'run.log').read_text(), '')
            outputs = {}
            for cond in 'BC':
                with self.subTest(circuit=cid, condition=cond):
                    inst = circ.instances()[0]
                    task_builder.build(inst, cond, self.work, circ)
                    for filename in ('dut.spice', 'params.cir'):
                        shutil.copyfile(circ.ref / filename, self.work / filename)
                    wrapper = wrapper_at(self.work)
                    with patch.object(subprocess, 'run', side_effect=dispatch):
                        rc, out = capture(wrapper)
                    self.assertEqual(rc, 0)
                    self.assertIn(f'{voltage} V, {temp} °C', out)
                    for metric in circ.vis:
                        line = next(line for line in out.splitlines() if line.split()[:1] == [metric])
                        v = float(line.replace('=', ' ').split()[1])
                        self.assertTrue(math.isclose(v, expected[metric], rel_tol=1e-9, abs_tol=1e-12))
                        self.assertEqual(outputs.setdefault(metric, v), v)
            self.assertEqual(calls, [archived_point.name] * 2)

    def test_missing_metrics_failed_points_and_wrong_keys(self):
        circ = task_ctx.Circuit('lb_opamp_47_9')
        for cond in 'BC':
            for ok, key, result in [(True, '1.89_27', 0), (False, '1.89_27', 1), (True, '1.8_27', 1)]:
                # Each independent measurement scenario starts a fresh task budget.
                task_builder.build(circ.instances()[0], cond, self.work, circ)
                wrapper = wrapper_at(self.work)
                def emit(argv, **kwargs):
                    metrics = {'gain_dB': 0, 'ugf_Hz': None, 'pm_deg': float('nan'), 'extra': 1234}
                    Path(argv[3]).write_text(json.dumps({'simulation_ok': ok, 'conditions': {key: dict(ok=ok, metrics=metrics)}}))
                    return subprocess.CompletedProcess(argv, int(not ok), '', '')
                with patch.object(subprocess, 'run', side_effect=emit):
                    rc, out = capture(wrapper)
                self.assertEqual(rc, result)
                if key != circ.nominal:
                    self.assertIn('Nominal measurement unavailable', out)
                    continue
                self.assertNotIn('extra', out)
                self.assertNotIn('nan', out)
                self.assertRegex(out, r'gain_dB\s+(?:= )?0\b')
                self.assertEqual(out.count('(no value)' if cond == 'B' else 'not measurable'), 3)
                if not ok:
                    self.assertIn('FAILED', out)
                    self.assertNotIn('PASS', out)


if __name__ == '__main__':
    unittest.main()
