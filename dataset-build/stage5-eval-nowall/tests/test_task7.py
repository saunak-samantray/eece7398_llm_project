"""Task 7 offline tests. No agent service or SPICE process runs in this suite."""
import copy
import contextlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import threading
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

STAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STAGE))
import agents
import candidates
import candidate_tools
import grader
import hidden_tests
import nominal_feedback
import runner
import task_builder
from task_ctx import Circuit, all_circuits


class Robustness(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.work = self.root/'public'
        self.circ = Circuit('lb_opamp_47_9')
        self.inst = self.circ.instances()[0]
        self.build()
        self.payload = {'simulation_ok':True, 'points':len(self.circ.grid), 'conditions':{
            k:{'ok':True,'metrics':{m:s['limit'] + 1 for m,s in self.circ.vis.items()}}
            for k in self.circ.grid}}
        self.log = 'Calculate Offset***\n 0.001 = offset\nv.xtb_tran.vdd#branch -0.005\nslew_pos: 1e9\nslew_neg: -1e9\n'

    def build(self, cond='B'):
        task_builder.build(self.inst,cond,self.work,self.circ)
        return candidates.files(self.work)

    def fake_grid(self, argv, **kwargs):
        _, _, _, result, case, _ = argv
        for key in self.circ.grid:
            folder = Path(case)/('v'+key.replace('_','_T'))
            folder.mkdir(parents=True)
            (folder/'run.log').write_text(self.log)
        Path(result).write_text(json.dumps(self.payload))
        return subprocess.CompletedProcess(argv, 0, 'fixture stdout','fixture stderr')

    def grade(self, mock=None):
        with patch.object(grader,'run_contained',side_effect=mock or self.fake_grid):
            g = grader.grade(self.work,self.root/'graded',self.circ)
        self.assertEqual(g,json.loads((self.root/'graded/electrical-grade.json').read_text()))
        return g

    def test_full_grid_and_checkpoint(self):
        g = self.grade()
        self.assertTrue(g['verified_repair'])
        self.assertEqual(g['hidden_detail']['H1_corners']['points'],8)
        self.assertEqual((self.root/'graded/evaluator.stderr').read_text(),'fixture stderr')

    def test_missing_extra_empty_and_point_count(self):
        original = self.payload
        for mode in ('missing','extra','empty','count'):
            with self.subTest(mode=mode):
                self.payload = copy.deepcopy(original)
                points = self.payload['conditions']
                if mode=='missing': points.pop(self.circ.nominal)
                if mode=='extra': points['7_99']=points[self.circ.nominal]
                if mode=='empty': points.clear()
                if mode=='count': self.payload['points']=1
                g=self.grade()
                self.assertEqual(g['status'],'infrastructure_failure')
                self.assertIsNone(g['verified_repair'])
                self.assertFalse(hidden_tests.run(None,None,self.root/'hidden',self.circ,
                                                  precomputed=self.payload)['all_passed'])

    def test_duplicate_json_key(self):
        def duplicate(argv, **kwargs):
            p=self.fake_grid(argv)
            f=Path(argv[3])
            f.write_text(f.read_text().replace('"conditions": {','"conditions": {"1.89_27": {},',1))
            return p
        self.assertIn('duplicate JSON key', self.grade(duplicate)['reason'])

    def test_nonfinite_values_and_invalid_types(self):
        point=self.payload['conditions'][self.circ.nominal]
        for value in (float('nan'),float('inf'),float('-inf'),True,'12'):
            point['metrics']['gain_dB']=value
            self.assertIsNone(self.grade()['verified_repair'])
        point['metrics']['gain_dB']=None  # simulator ran but could not measure this quantity
        self.assertIs(self.grade()['verified_repair'],False)

    def test_malformed_output_and_abnormal_exit(self):
        def failed(argv, **kwargs):
            self.fake_grid(argv)
            return subprocess.CompletedProcess(argv, 2, '', 'fixture crash')
        self.assertEqual(self.grade(failed)['status'],'infrastructure_failure')
        self.payload['simulation_ok']='true'
        self.assertIsNone(self.grade()['legal'])

    def test_applicable_hidden_probes_require_every_point(self):
        def incomplete(argv, **kwargs):
            result=self.fake_grid(argv)
            (Path(argv[4])/'v1.8_T-40/run.log').unlink()
            return result
        g=self.grade(incomplete)
        self.assertTrue(g['visible_pass'])
        self.assertFalse(g['hidden_pass'])
        self.assertFalse(g['verified_repair'])
        self.circ.probes=()
        g=self.grade(incomplete)
        self.assertTrue(g['verified_repair'])
        self.assertFalse(g['hidden_detail']['H2_offset']['applicable'])
        self.assertNotIn('passed',g['hidden_detail']['H2_offset'])

    def test_h3_uses_nominal_and_strict_threshold_with_full_probes(self):
        for current, accepted in ((0.005,True),(0.0184,False)):
            def measurements(argv, **kwargs):
                result=self.fake_grid(argv)
                for directory in Path(argv[4]).iterdir():
                    amperes=current if directory.name=='v1.89_T27' else 0.1
                    (directory/'run.log').write_text(self.log.replace('-0.005',str(-amperes)))
                return result
            g=self.grade(measurements)
            self.assertEqual(g['hidden_detail']['H3_supply_current']['value'],current)
            self.assertIs(g['verified_repair'],accepted)

    def test_point_timeout_is_unresolved(self):
        self.payload['conditions'][self.circ.nominal]={'ok':False,'reason':'timeout'}
        self.payload['simulation_ok']=False
        g=self.grade()
        self.assertEqual(g['status'],'grader_timeout')
        self.assertIsNone(g['verified_repair'])

    def test_archive_replay_all_ten_hidden_suites(self):
        for cid in all_circuits():
            with self.subTest(circuit=cid):
                case=STAGE.parents[1]/'audit/results/work-circuits'/cid/'ref'
                g=hidden_tests.run(None,None,self.root/'replay',Circuit(cid),
                                   precomputed=json.loads((case/'result.json').read_text()),case_dir=case)
                self.assertTrue(g['all_passed'])
                self.assertEqual(g['H1_corners']['points'],8)

    def test_timeout_and_invalid_submission_field_contract(self):
        def timeout(*args,**kwargs):
            raise subprocess.TimeoutExpired('fixture',2,stderr=b'partial log')
        g=self.grade(timeout)
        self.assertEqual(g['status'],'grader_timeout')
        self.assertIsNone(g['verified_repair'])
        self.assertEqual((self.root/'graded/evaluator.stderr').read_bytes(),b'partial log')
        (self.work/'dut.spice').unlink()
        invalid=self.grade()
        self.assertEqual(invalid['status'],'invalid_submission')
        self.assertEqual(set(invalid),set(g))
        self.assertFalse(invalid['hidden_pass'])

    def job(self, action):
        with patch.object(runner,'HERE',self.root), patch.object(runner,'RUN_ROOT',None), \
             patch.dict(agents.AGENTS,{'fixture':action}), patch.object(grader,'run_contained',side_effect=self.fake_grid):
            return runner._one((self.inst,'A','fixture',1))

    def test_grade_precedes_diagnosis_and_survives_corrupt_lines(self):
        rec=dict(suspected=['R1'],category='parameter',explanation='fixture',intended_edit='fixture')
        def edit(w,*_):
            (w/'diagnosis.jsonl').write_bytes(json.dumps(rec).encode()+b'\n{broken\n[]\n\xff\n')
            return {}
        real=runner.diagnoses
        def after(path):
            self.assertTrue(json.loads((path.parents[1]/'graded/electrical-grade.json').read_text())['verified_repair'])
            return real(path)
        with patch.object(runner,'diagnoses',side_effect=after):
            row=self.job(edit)
        self.assertTrue(row['verified_repair'])
        self.assertEqual(row['diagnosis_records'],[rec])
        self.assertEqual(len(row['diagnosis_errors']),3)

    def test_missing_diagnosis_and_agent_timeout(self):
        def edit(w,*_):
            (w/'diagnosis.jsonl').unlink()
            return {'timed_out':True}
        row=self.job(edit)
        self.assertTrue(row['verified_repair'])
        self.assertTrue(row['diagnosis_errors'])
        self.assertEqual(row['agent_status'],'agent_timeout')

    def test_agent_launch_failure_is_unresolved(self):
        def missing(*_):
            raise FileNotFoundError('fixture service unavailable')
        row=self.job(missing)
        self.assertEqual(row['agent_status'],'agent_failure')
        self.assertIsNone(row['verified_repair'])
        self.assertEqual(runner.accounting([row])['infrastructure_failure'],1)

    def test_five_candidates_each_condition_and_sixth_rejected(self):
        for cond in 'ABC':
            before=self.build(cond)
            for n in range(1,6):
                pair=(before[0]+f'\n* fixture {n}\n'.encode(),before[1])
                self.assertEqual(candidates.submit(self.work,pair)[0],n)
            with self.assertRaises(candidates.Denied):
                candidates.submit(self.work,(before[0]+b'\n* sixth\n',before[1]))
            self.assertEqual(candidates.final_submission(self.work)[2],pair)
            history=candidates.close_task(self.work)
            self.assertEqual(len(history['candidates']),6)
            self.assertEqual(history['events'][-1]['action'],'denied')

    def test_distinct_submissions_compete_for_last_slot(self):
        original=candidates.files(self.work)
        def submit(n):
            try:
                return candidates.submit(self.work,(original[0]+f'\n* {n}\n'.encode(),original[1]))[0]
            except candidates.Denied:
                return 0
        with ThreadPoolExecutor(8) as pool:
            accepted=list(pool.map(submit,range(12)))
        self.assertEqual(sorted(filter(None,accepted)),[1,2,3,4,5])
        self.assertEqual(candidates.final_submission(self.work)[0],5)

    def test_ticket_cannot_be_replayed_or_redirected(self):
        original=candidates.files(self.work)
        *_,ticket=candidates.reserve(self.work)
        changed=(original[0]+b'\n* new submission\n',original[1])
        candidates.submit(self.work,changed)
        self.assertEqual(candidates.claim(self.work,ticket)[:2],original)
        with self.assertRaises(candidates.Denied):
            candidates.claim(self.work,ticket)

    def test_concurrent_reservation_tampered_counter_and_task_cap(self):
        original=candidates.files(self.work)
        def reserve(_):
            try:
                return candidates.reserve(self.work)[-1]
            except candidates.Denied:
                return None
        with ThreadPoolExecutor(8) as pool:
            result=list(pool.map(reserve,range(12)))
        self.assertEqual(sum(bool(t) for t in result),1)
        (self.work/'.budget.json').write_text('{"condition":"A","max":400,"calls":0}')
        self.assertIsNone(reserve(0))
        for i in range(1,6):
            candidates.submit(self.work,(original[0]+f'\n* {i}\n'.encode(),original[1]))
            self.assertEqual(bool(reserve(0)),i < 5)
        self.assertEqual(candidates.snapshot(self.work)[3],5)
        history=candidates.close_task(self.work)
        self.assertTrue(all(row['state']=='interrupted' for row in history['calls']))
        with self.assertRaises(candidates.Denied):
            candidates.claim(self.work,next(filter(None,result)))

    def test_condition_a_and_direct_entry_fail_closed(self):
        self.build('A')
        args={'name':'simulate','arguments':{}}
        self.assertTrue(candidate_tools.handle(self.work,'tools/call',args)['isError'])
        argv=['feedback',str(self.work/'dut.spice'),str(self.root/'out'),str(self.root/'case'),str(self.work/'params.cir')]
        with patch.object(sys,'argv',argv), patch.object(nominal_feedback,'measure') as measure:
            with self.assertRaises(candidates.Denied):
                nominal_feedback.main()
            measure.assert_not_called()
        self.assertEqual(candidates.snapshot(self.work)[3],0)
        self.assertEqual(len(candidates.close_task(self.work)['events']),2)

    def test_ledger_is_independent_of_log_and_unsubmitted_bytes(self):
        def edit(w,*_):
            (w/'diagnosis.jsonl').write_text('')
            with (w/'dut.spice').open('a') as f: f.write('\n* unsubmitted\n')
            return {'edits':1,'sim_calls':0}
        row=self.job(edit)
        self.assertEqual(row['status'],'invalid_submission')
        self.assertFalse(row['verified_repair'])
        self.assertEqual(row['edits'],0)

    def test_stdio_tools_and_real_agent_command_surface(self):
        for cond in 'ABC':
            self.build(cond)
            request={'jsonrpc':'2.0','id':1,'method':'tools/list'}
            p=subprocess.run([sys.executable,'-I',str(STAGE/'candidate_tools.py'),str(self.work)],
                             input=json.dumps(request)+'\n',capture_output=True,text=True,check=True)
            names={t['name'] for t in json.loads(p.stdout)['result']['tools']}
            self.assertEqual(names,{'read_task','submit_candidate'} | ({'simulate'} if cond!='A' else set()))
            cmd=agents.claude_cmd(cond,work=self.work)
            self.assertEqual(cmd[cmd.index('--tools')+1],'')
            self.assertIn('--strict-mcp-config',cmd)
            self.assertIn('--restricted',cmd)
            self.assertEqual({x for x in cmd if x.startswith('mcp__')},{'mcp__circuit__'+n for n in names})
            # This directory deliberately retunes the wall; stage5-eval still asserts 900.
            # Assert the CEILING, not TIME_BUDGET_S: runner.main() writes TIME_BUDGET_S as a
            # module global, so by the time the whole suite has run it reflects whatever the
            # last runner invocation set, and this test then measures test order rather than
            # the configuration. WALL_CEILING_S is never written at run time.
            self.assertEqual((agents.WALL_CEILING_S,agents.TOKEN_BUDGET),(2700,120000))
            self.assertIn('--max-budget-usd',cmd)
            self.assertEqual(cmd[cmd.index('--max-budget-usd')+1],str(agents.MAX_BUDGET_USD))

    def test_broker_submission_and_final_grade_match(self):
        starting=candidates.files(self.work)
        data={'dut':starting[0].decode()+'\n* submitted\n','params':starting[1].decode(),
              'diagnosis':dict(suspected=['R1'],category='parameter',explanation='fixture',intended_edit='fixture')}
        def edit(w,*_):
            result=candidate_tools.handle(w,'tools/call',dict(name='submit_candidate',arguments=data))
            self.assertFalse(result['isError'])
            result=candidate_tools.handle(w,'tools/call',dict(name='read_task',arguments={}))
            self.assertEqual(json.loads(result['content'][0]['text'])['dut.spice'],data['dut'])
            return {}
        row=self.job(edit)
        self.assertEqual((row['candidate_id'],row['edits'],row['sim_calls']),(1,1,0))
        self.assertTrue(row['verified_repair'])
        self.assertEqual(row['diagnosis_records'],[data['diagnosis']])
        stored,=self.root.glob('runs/*/graded/dut.spice')
        self.assertEqual(stored.read_text(),data['dut'])

    def test_invalid_card_never_reaches_evaluator(self):
        (self.work/'dut.spice').write_text('.end\n')
        with patch.object(grader,'run_contained') as boundary:
            result=grader.grade(self.work,self.root/'bad',self.circ)
        self.assertEqual(result['status'],'invalid_submission')
        boundary.assert_not_called()

    def test_schedule_aborts_and_resumes_all_slots(self):
        # Real scheduler and checkpoints; the agent, electrical measurements and environment are fixtures.
        def abort(*_):
            raise task_builder.LeakError('fixture build refusal')
        argv=['runner','--agents','fixture','--conditions','A,B,C','--workers','1','--circuit',self.circ.cid,
              '--instances',self.inst['name'],'--out','batch.json','--run-root',str(self.root/'archive')]
        with patch.object(runner,'HERE',self.root), patch.object(runner,'RUN_ROOT',None), \
             patch.dict(agents.AGENTS,{'fixture':lambda *_: {}}), patch.object(runner,'environment',return_value={}), \
             patch.object(runner,'ROWFILE',[None]), patch.object(runner,'STOPPED',threading.Event()), \
             patch.object(grader,'run_contained',side_effect=self.fake_grid), contextlib.redirect_stdout(io.StringIO()):
            with patch.object(task_builder,'build',side_effect=abort),patch.object(sys,'argv',argv):
                with self.assertRaises(SystemExit):
                    runner.main()
            first=json.loads((self.root/'batch.json').read_text())
            self.assertEqual(first['accounting']['scheduled'],3)
            self.assertEqual(first['accounting']['unresolved'],3)
            self.assertEqual({r['status'] for r in first['rows']},{'infrastructure_failure','unresolved'})
            with (self.root/'batch.json.jsonl').open('ab') as journal:
                journal.write(b'{"torn"')
            with patch.object(sys,'argv',argv+['--resume']):
                runner.main()
            final=json.loads((self.root/'batch.json').read_text())
            partial,=self.root.glob('batch.json.jsonl.partial-*')
            self.assertEqual(partial.read_bytes(),b'{"torn"')
            self.assertEqual(final['accounting']['verified_repair'],3)
            self.assertEqual(final['accounting']['unresolved'],0)
            with patch.object(sys,'argv',argv+['--resume']),patch.object(task_builder,'build') as unused:
                runner.main()
                unused.assert_not_called()
            self.assertEqual(len((self.root/'batch.json.jsonl').read_text().splitlines()),6)

    def test_scheduled_accounting_and_recovery_keys(self):
        job=(self.inst,'A','fixture',1)
        rows=[dict(verified_repair=True, status='verified'),grader.failure('invalid_submission','missing'),
              runner.unresolved(job,'infrastructure_failure','grader failed'),
              runner.unresolved(job,'unresolved','batch stopped')]
        counts=runner.accounting(rows)
        self.assertEqual([counts[k] for k in ('scheduled','evaluable','infrastructure_failure',
                                               'unresolved','verified_repair')],[4,2,1,2,1])
        self.assertEqual((counts['rate_scheduled'],counts['rate_evaluable']),(.25,.5))
        self.assertTrue(runner._compromised(rows[3]))


if __name__=='__main__':
    unittest.main()
