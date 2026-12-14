"""Offline final-integration checks. External process replies and measurements are fixtures."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

STAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(STAGE.parents[1]/'docs/harness-fixes'))
import agents
import candidate_tools
import candidates
import check_oracle
import hidden_tests
import grader
import proc
import runner
import simulate
import task_builder
from task_ctx import Circuit


class DeliveryQA(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)/'workspace'
        self.circuit = Circuit('lb_opamp_47_9')
        self.instance = self.circuit.instances()[0]

    def build(self, condition='B', cap=5):
        task_builder.build(self.instance, condition, self.work, self.circuit, max_cand=cap)
        return candidates.files(self.work)

    def test_broker_read_surface_and_edit_capacity_in_all_conditions(self):
        for cond in 'ABC':
            dut, params = self.build(cond)
            def call(name, args):
                return candidate_tools.handle(self.work, 'tools/call', {'name':name,'arguments':args})
            public = json.loads(call('read_task', {})['content'][0]['text'])
            self.assertEqual(set(public), {'TASK.md', 'spec.json', *candidates.FILES})
            for i in range(1, 7):
                text = dut.decode() + f'\n* candidate {i}\n'
                reply = call('submit_candidate', {'dut':text,'params':params.decode(),
                                                  'diagnosis':{'suspected':[], 'category':'parameter'}})
                self.assertIs(reply['isError'], i > 5)
                if i == 5:
                    accepted = text
            # Committed pairs are readable without writing into the live workspace.
            self.assertEqual((self.work/'dut.spice').read_bytes(), dut)
            self.assertEqual(json.loads(call('read_task', {})['content'][0]['text'])['dut.spice'], accepted)
            candidates.close_task(self.work)
            self.assertEqual(candidates.final_submission(self.work)[0], 5)
            self.assertEqual((self.work/'dut.spice').read_text(), accepted)
            self.assertEqual(len((self.work/'diagnosis.jsonl').read_text().splitlines()), 5)

    def test_rejected_simulation_does_not_consume_an_edit(self):
        dut, params = self.build('B', cap=1)
        candidates.reserve(self.work)
        (self.work/'dut.spice').write_bytes(dut+b'\n* pending\n')
        with self.assertRaises(candidates.Denied):
            candidates.reserve(self.work)
        self.assertEqual(candidates.snapshot(self.work)[0], 0)
        self.assertEqual(candidates.submit(self.work, candidates.files(self.work))[0], 1)

    def feedback(self, status, rc, duplicate=False):
        def emit(cmd, **kw):
            body = json.dumps({'simulation_ok':status, 'conditions':{
                self.circuit.nominal:{'ok':True,'metrics':{'gain_dB':1}}}})
            if duplicate:
                body = body.replace('"ok": true', '"ok": false, "ok": true')
            Path(cmd[3]).write_text(body)
            return subprocess.CompletedProcess(cmd, rc)
        with patch.object(subprocess, 'run', side_effect=emit), contextlib.redirect_stdout(io.StringIO()):
            return simulate.feedback(self.work, submitted=True)

    def test_feedback_rejects_abnormal_and_contradictory_output(self):
        for status, rc, duplicate in [(True,2,False),(False,0,False),(True,0,True)]:
            self.build()
            self.assertEqual(self.feedback(status, rc, duplicate), 1)
            call, = candidates.close_task(self.work)['calls']
            self.assertEqual(call['state'], 'failed')

    def test_feedback_uses_ledger_circuit_and_protected_spec(self):
        self.build('C')
        (self.work/'.task.json').write_text('{}')
        (self.work/'spec.json').write_text('{}')
        self.assertEqual(self.feedback(True, 0), 0)
        result = candidates.close_task(self.work)['calls'][0]['result']
        self.assertEqual(result['nominal'], self.circuit.nominal)
        self.assertEqual(result['metrics'].keys(), self.circuit.vis.keys())

    def test_unsimulatable_grid_and_process_exit_are_consistent(self):
        self.build()
        payload = {'simulation_ok':False, 'conditions':{key:{'ok':False,'metrics':{}}
                                                      for key in self.circuit.grid}}
        for rc, status in [(1,'electrical_failure'), (0,'infrastructure_failure')]:
            def evaluate(cmd, **kwargs):
                Path(cmd[3]).write_text(json.dumps(payload))
                return subprocess.CompletedProcess(cmd, rc, '', '')
            with patch.object(grader, 'run_contained', side_effect=evaluate):
                result = grader.grade(self.work, self.work.parent/'grade', self.circuit)
            self.assertEqual(result['status'], status)
            self.assertIs(result['verified_repair'], False if rc else None)

    def test_partial_probe_number_is_never_a_measurement(self):
        point = self.work/'v1.89_T27'
        point.mkdir(parents=True)
        (point/'run.log').write_text('slew_pos: 200e+\nslew_neg: -300\nv.xtb_tran.vdd#branch 0.01oops\n')
        measured = hidden_tests._probe_log(self.work, point.name, {point.name})
        self.assertNotIn('slew_min_Vs', measured)
        self.assertNotIn('idd_abs_A', measured)

    def test_process_cleanup_uses_owned_group_id(self):
        child = Mock(pid=123)
        with patch.object(proc.os, 'killpg') as kill:
            proc._killtree(child)
        self.assertEqual([args.args for args in kill.call_args_list],
                         [(123, signal.SIGTERM), (123, signal.SIGKILL)])

    def test_unknown_token_usage_stays_unknown(self):
        p = subprocess.CompletedProcess([], 0, '{"result":"done"}', '')
        with patch.object(agents.stream_run, 'run_streaming',
                          return_value=agents.stream_run.from_completed(p)):
            meta = agents.claude_code(self.work, 'A', self.instance)
        self.assertIsNone(meta['tokens_total'])
        self.assertIsNone(meta['over_token_budget'])

    def test_auth_refusal_is_a_launch_failure(self):
        reply = subprocess.CompletedProcess([], 1, 'Not logged in', '')
        with patch.object(agents.stream_run, 'run_streaming',
                          return_value=agents.stream_run.from_completed(reply)):
            result = agents.claude_code(self.work, 'A', self.instance)
        self.assertIs(result['launch_failure'], True)

    def test_oracle_compares_values_and_missingness(self):
        check_oracle.compare_feedback({'gain':1.0,'pm':None},{'gain':1+1e-12,'pm':None},'fixture')
        for value in (None, 1.1, True, float('nan')):
            with self.assertRaises(ValueError):
                check_oracle.compare_feedback({'gain':1.0},{'gain':value},'fixture')

    def replay_oracle(self, smoke):
        # Exercise the runner and acceptance CLI contract with archived clean-reference
        # outputs. The nominal fixture is synthetic on ID 0 and has no electrical meaning.
        tmp = self.work.parent
        batch = tmp/'batch.json'
        args = ['runner', '--agents','oracle','--split','held_out','--faults','blatant',
                '--workers','1','--grade-workers','1','--conditions','B,C' if smoke else 'A',
                '--out', str(batch), '--run-root', str(tmp/'runs')]
        if smoke:
            args += ['--instances','rb1-param-input-width','--circuit','lb_opamp_47_9,lb_opamp_43_9']
        def archived(cmd, **kw):
            cid = Path(cmd[1]).parent.name
            source = STAGE.parents[1]/'audit/results/work-circuits'/cid/'ref'
            shutil.copyfile(source/'result.json', cmd[3])
            for point in source.glob('v*_T*'):
                shutil.copytree(point, Path(cmd[4])/point.name)
            return subprocess.CompletedProcess(cmd, 0, '', '')
        def nominal(work):
            _, _, _, ticket = candidates.reserve(work)
            _, _, cid = candidates.claim(work, ticket)
            circuit = Circuit(cid)
            candidates.finish(work, ticket, 'completed', dict(nominal=circuit.nominal,
                              metrics={m:1.0 for m in circuit.vis}, ok=True))
            return 'synthetic feedback'
        with patch.object(runner, 'HERE', tmp), patch.object(runner, 'RUN_ROOT', None), \
             patch.object(sys, 'argv', args), patch.object(grader, 'run_contained', side_effect=archived), \
             patch.object(agents, '_sim', side_effect=nominal), patch.object(runner, 'environment', return_value={}), \
             contextlib.redirect_stdout(io.StringIO()):
            runner.main()
            check_oracle.check(batch, smoke)

    def test_oracle_smoke_checker_with_synthetic_feedback(self):
        self.replay_oracle(True)

    def test_oracle_full_checker_with_archived_reference_grids(self):
        self.replay_oracle(False)

    def test_optimized_interpreter_preserves_workspace_checks(self):
        self.build('A')
        (self.work/'grader.py').touch()
        cmd = [sys.executable, '-B', '-O', '-c',
               "import sys; import task_builder; task_builder.leak_check(sys.argv[1],circuit=sys.argv[2])",
               str(self.work), self.circuit.cid]
        result = subprocess.run(cmd, cwd=STAGE, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('LeakError: LEAK: grader.py', result.stderr)
