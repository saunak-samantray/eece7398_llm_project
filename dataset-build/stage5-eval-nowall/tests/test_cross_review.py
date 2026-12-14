"""Final cross-review regressions. CLI replies and electrical measurements are fixtures."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

STAGE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(STAGE))
sys.path.insert(0,str(STAGE.parents[1]/'docs/harness-fixes'))
import agents
import broker_probe
import candidates
import check_oracle
import experiment
import grader
import proc
import regrade
import runner
import task_builder
import task_ctx


class CrossReview(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.work=self.root/'public'
        self.circuit=task_ctx.Circuit('lb_opamp_47_9')
        self.inst=self.circuit.instances()[0]
        task_builder.build(self.inst,'B',self.work,self.circuit)

    def reply(self,rc,message,stderr=''):
        result=subprocess.CompletedProcess([],rc,json.dumps(message),stderr)
        with patch.object(agents.stream_run,'run_streaming',
                          return_value=agents.stream_run.from_completed(result)):
            return agents.claude_code(self.work,'B',self.inst)

    def test_model_prose_never_sets_usage_or_auth_refusal(self):
        for rc in (0,1):
            for answer in ('slew-rate limited','output is slew rate limited','rate limit','Not logged in'):
                r=self.reply(rc,{'result':answer,'subtype':'success'})
                self.assertFalse(r.get('usage_limited') or r.get('launch_failure'))
                self.assertEqual(bool(r.get('error')),bool(rc))

    def test_structured_limit_uses_ledger_and_max_turns_stays_agent_failure(self):
        dut,params=candidates.files(self.work)
        candidates.submit_from_broker(self.work,(dut+b'\n* change',params),{})
        r=self.reply(1,{'is_error':True,'api_error_status':429})
        self.assertTrue(r['usage_limited'])
        self.assertEqual(r['edits'],1)
        r=self.reply(0,{'subtype':'error_max_turns','result':'limit reached'})
        self.assertEqual(r['subtype'],'error_max_turns')
        self.assertTrue(r['error'])
        self.assertFalse(r.get('usage_limited'))
        self.assertIsNone(r['tokens_cache_read'])

    def test_recovery_ignores_model_words_and_post_attempt_errors(self):
        for status in ('agent_failure','grader_timeout','invalid_submission','verified','infrastructure_failure'):
            self.assertFalse(runner._compromised(dict(agent='claude',status=status,agent_error='rate limit',
                                                     agent_meta={'exit_code':1,'result':'limit'})))
        self.assertTrue(runner._compromised(dict(agent='claude',status='unresolved',agent_status='not_completed')))

    def test_finalization_failure_preserves_exact_pair_ledger_and_response(self):
        with patch.object(runner,'HERE',self.root),patch.object(runner,'RUN_ROOT',None), \
             patch.dict(agents.AGENTS,{'fixture':lambda *_:{'result':'fixture result'}}), \
             patch.object(candidates,'close_task',side_effect=sqlite3.OperationalError('fixture')):
            with self.assertRaises(sqlite3.OperationalError):
                runner._one((self.inst,'A','fixture',1))
        archive,=list((self.root/'runs').iterdir())
        failure,=archive.glob('failed-task-*')
        self.assertEqual(candidates.snapshot(failure/'workspace')[2],candidates.files(self.work))
        self.assertTrue(list(archive.glob('failure-*.json')))
        self.assertEqual(json.loads((archive/'agent.json').read_text())['result'],'fixture result')

    def test_interrupted_attempt_marker_prevents_relaunch(self):
        archive=self.root/f"{self.circuit.cid}__{self.inst['name']}__A__claude"
        archive.mkdir()
        (archive/'model-attempt.started').touch()
        with patch.object(runner,'RUN_ROOT',self.root),patch.object(runner,'LIVE_ROOT',self.root), \
             patch.object(runner,'EXPERIMENT',{'pins':{}}),patch.dict(agents.AGENTS,{'claude':None}):
            with self.assertRaisesRegex(runner.FatalRunError,'attempt already recorded'):
                runner._one((self.inst,'A','claude',1))

    def test_context_model_version_and_settings_require_explicit_pins(self):
        f=self.root/'pins.json'
        pins=dict(model='claude-fixture-0',cli_version='2.1.336',effort='low',thinking=False)
        f.write_text(json.dumps(pins))
        self.assertEqual(experiment.config(f),pins)
        cmd=agents.claude_cmd('C',model=pins['model'],pins=pins,work=self.work)
        self.assertEqual(cmd[cmd.index('--model')+1],pins['model'])
        self.assertEqual(json.loads(cmd[cmd.index('--settings')+1]),{'alwaysThinkingEnabled':False})
        self.assertIn('--bare',cmd)
        with patch.dict(os.environ,{'CLAUDE_CODE_PROJECT_SETTINGS':'not inherited','ANTHROPIC_API_KEY':'fixture'}):
            env=experiment.clean_env(self.root)
            self.assertNotIn('CLAUDE_CODE_PROJECT_SETTINGS',env)
            self.assertNotIn('ANTHROPIC_API_KEY',env)
        (self.root/'CLAUDE.md').touch()
        with self.assertRaises(ValueError): experiment.outside_project(self.work)
        for change in ({'model':'opus'},{'thinking':None},{'cli_version':'latest'}):
            f.write_text(json.dumps(pins|change))
            with self.assertRaises(ValueError): experiment.config(f)

    def test_failed_preflight_rejects_version_or_missing_flags(self):
        pins={'cli_version':'2.2.2'}
        for outputs in [('2.1.0',),('2.2.2','--model')]:
            replies=[subprocess.CompletedProcess([],0,v,'') for v in outputs]
            with patch.object(experiment,'outside_project',return_value=self.root), \
                 patch.object(experiment.subprocess,'run',side_effect=replies), \
                 self.assertRaisesRegex(ValueError,'version mismatch|flags missing'):
                experiment.preflight('/unused',pins,self.root)

    def test_starting_pair_requires_same_card_contract(self):
        path=self.root/'bad'
        path.mkdir()
        (path/'dut.spice').write_text('.end\n')
        (path/'params.cir').write_text('.param x=1')
        with self.assertRaises(candidates.Denied): candidates.initialize(path,'C',5,'fixture')
        self.assertFalse(candidates.db_path(path).exists())

    def test_invalid_comparison_axes_and_float_nominal(self):
        ref=self.root/'references/fixture'
        ref.mkdir(parents=True)
        spec=json.loads((self.circuit.ref/'spec.json').read_text())
        with patch.object(task_ctx,'S4',self.root):
            for supplies,op in [([1,2],'>'),([2,1,3],'>'),([1,2,3],'>=')]:
                spec['conditions'].update(supply_V=supplies,temperature_C=[0,27.0,50])
                next(iter(spec['visible_specs'].values()))['op']=op
                (ref/'spec.json').write_text(json.dumps(spec))
                with self.assertRaises(ValueError): task_ctx.Circuit('fixture')
            next(iter(spec['visible_specs'].values()))['op']='>'
            (ref/'spec.json').write_text(json.dumps(spec))
            circuit=task_ctx.Circuit('fixture')
            self.assertEqual(circuit.nominal,'2_27.0')
            self.assertIn(circuit.nominal,circuit.grid)

    def test_broker_survives_storage_error_and_returns_private_trace(self):
        missing=self.root/'missing'
        missing.mkdir()
        messages=[{'id':1,'method':'tools/list'},{'id':2,'method':'ping'}]
        p=subprocess.run([sys.executable,'-I',str(STAGE/'candidate_tools.py'),str(missing)],
                         input=''.join(json.dumps(m)+'\n' for m in messages),capture_output=True,text=True,check=True)
        first,second=map(json.loads,p.stdout.splitlines())
        self.assertEqual(first['error']['code'],-32603)
        self.assertEqual(second['result'],{})
        self.assertNotIn(str(self.root),p.stdout)
        self.assertIn('OperationalError',(self.root/'broker-errors.log').read_text())

    def test_real_stdio_nominal_both_formats_with_synthetic_evaluator(self):
        # Copy only Python entry points. A local synthetic evaluator runs in the actual
        # -I feedback subprocess, without a PDK, ngspice or model invocation.
        stage=self.root/'dataset-build/stage5-eval'
        stage.mkdir(parents=True)
        for name in ('candidate_tools','candidates','grade_io','simulate','task_ctx','nominal_feedback'):
            shutil.copyfile(STAGE/(name+'.py'),stage/(name+'.py'))
        ref=stage.parent/'stage4-faults/references/fixture'
        ref.mkdir(parents=True)
        (ref/'spec.json').write_text(json.dumps(dict(conditions=dict(supply_V=[1,2,3],temperature_C=[27]),
                                                      visible_specs={'gain':{'op':'>','limit':1}})))
        (ref/'evaluator.py').write_text("FULL=[(2,27)]\ndef run_point(*args): return {'ok':True,'metrics':{'gain':2.75}}\n")
        results={}
        for cond in 'BC':
            candidates.initialize(self.work,cond,5,'fixture')
            with patch.object(broker_probe,'__file__',str(stage/'broker_probe.py')):
                listing,reply,repeat=broker_probe.requests(self.work,['simulate','simulate'])
            self.assertFalse(reply['isError'])
            self.assertTrue(repeat['isError'])
            observed=check_oracle.printed_metrics(reply['content'][0]['text'],{'gain'},cond)
            call,=candidates.close_task(self.work)['calls']
            self.assertIn('candidate 0 ('+candidates.digest(candidates.files(self.work)),reply['content'][0]['text'])
            self.assertEqual(observed,call['result']['metrics'])
            results[cond]=observed
        self.assertEqual(results,{'B':{'gain':2.75},'C':{'gain':2.75}})

    def test_infra_sim_failure_is_auditable_and_still_charged(self):
        import simulate
        with patch.object(subprocess,'run',side_effect=OSError('fixture unavailable')),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(simulate.feedback(self.work,submitted=True),1)
        history=candidates.close_task(self.work)
        self.assertEqual(len(history['calls']),1)
        self.assertEqual(history['calls'][0]['result']['failure_kind'],'infrastructure')

    def test_real_process_group_is_cleaned_on_normal_leader_exit(self):
        # The harmless sleeper closes its output pipes so the leader exits normally.
        child="import time; time.sleep(30)"
        leader="import subprocess,sys; p=subprocess.Popen([sys.executable,'-c',sys.argv[1]],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); print(p.pid)"
        p=proc.run_contained([sys.executable,'-c',leader,child],capture_output=True,text=True,timeout=5)
        pid=int(p.stdout)
        import time
        for _ in range(50):
            stat=Path(f'/proc/{pid}/stat')
            try:
                state=stat.read_text().split()[2]
            except FileNotFoundError:
                break
            if state=='Z': break
            time.sleep(.02)
        else: self.fail('child still running after normal exit')

    def test_all_catalogues_have_reversible_pairs_and_evaluator_grid(self):
        for source in check_oracle.SOURCES.values():
            with contextlib.redirect_stdout(io.StringIO()): check_oracle.inspect_catalog(source)

    def test_old_results_cannot_be_replaced_by_fresh_batch(self):
        path=self.root/'existing.json'
        path.write_text('original evidence')
        with patch.object(sys,'argv',['runner','--out',str(path),'--run-root',str(self.root/'runs')]), \
             self.assertRaisesRegex(ValueError,'unused output'):
            runner.main()
        self.assertEqual(path.read_text(),'original evidence')

    def test_regrade_marks_archive_corruption_as_infrastructure(self):
        path=self.root/'results.json'
        row=dict(circuit=self.circuit.cid,instance=self.inst['name'],agent='noop',condition='A',
                 verified_repair=False,status='electrical_failure',candidate_sha256='corrupt')
        run_root=self.root/'archive'
        run=run_root/regrade.tag_of(row)
        run.mkdir(parents=True)
        task_builder.build(self.inst,'A',run/'workspace',self.circuit)
        path.write_text(json.dumps({'rows':[row],'conditions':['A'],'run_root':str(run_root)}))
        out=self.root/'new.json'
        argv=['regrade',str(path),'--out',str(out),'--circuit',self.circuit.cid]
        with patch.object(sys,'argv',argv),contextlib.redirect_stdout(io.StringIO()),patch.object(grader,'grade') as grade:
            regrade.main()
            grade.assert_not_called()
        self.assertEqual(json.loads(out.read_text())['rows'][0]['status'],'infrastructure_failure')

    def test_positive_and_negative_oracle_acceptance_on_one_manifest(self):
        # Reuse reference logs for the positive control. Substitute one failing public
        # metric only for the synthetic negative control. No simulator or model.
        circ=self.circuit
        ref=STAGE.parents[1]/'audit/results/work-circuits'/circ.cid/'ref'
        def emit(cmd,**kw):
            pair=candidates.files(Path(cmd[2]).parent)
            payload=json.loads((ref/'result.json').read_text())
            if pair!=candidates.files(circ.ref):
                payload['conditions'][circ.nominal]['metrics']['gain_dB']=None
            Path(cmd[3]).write_text(json.dumps(payload))
            for item in ref.glob('v*_T*'):
                shutil.copytree(item,Path(cmd[4])/item.name)
            return subprocess.CompletedProcess(cmd,0,'','')
        output=self.root/'control.json'
        argv=['runner','--conditions','A','--agents','oracle,noop','--split','held_out','--faults','blatant',
              '--instances',self.inst['name'],'--circuit',circ.cid,'--out',str(output),
              '--workers','1','--run-root',str(self.root/'control-runs')]
        with patch.object(sys,'argv',argv),patch.object(runner,'HERE',self.root),patch.object(runner,'RUN_ROOT',None), \
             patch.object(grader,'run_contained',side_effect=emit),patch.object(runner,'environment',return_value={}), \
             patch.object(check_oracle,'catalogue',return_value={(circ.cid,self.inst['name']):self.inst}), \
             contextlib.redirect_stdout(io.StringIO()):
            runner.main()
            check_oracle.check(output,controls=True)
            result=json.loads(output.read_text())
            next(r for r in result['rows'] if r['agent']=='noop')['status']='invalid_submission'
            output.write_text(json.dumps(result))
            with self.assertRaises(ValueError): check_oracle.check(output,controls=True)

    def test_real_agent_entry_pins_and_resume_does_not_reroll_model_failure(self):
        calls=[]
        pins=dict(model='claude-fixture-0',cli_version='2.1.336',effort='low',thinking=False)
        config=self.root/'config.json'
        config.write_text(json.dumps(pins))
        live=self.root/'external'
        out=self.root/'batch.json'
        def fixture(work,cond,inst,**kwargs):
            self.assertTrue(work.is_relative_to(live))
            self.assertEqual(kwargs,dict(model=pins['model'],pins=pins))
            calls.append(cond)
            return {'exit_code':1,'error':'max turns','subtype':'error_max_turns'}
        argv=['runner','--agents','claude','--conditions','A','--split','held_out','--circuit',self.circuit.cid,
              '--instances',self.inst['name'],'--out',str(out),'--run-root',str(self.root/'archive'),
              '--experiment-config',str(config),'--live-root',str(live)]
        with patch.object(runner,'HERE',self.root),patch.object(runner,'RUN_ROOT',None), \
             patch.object(runner,'LIVE_ROOT',None),patch.object(runner,'EXPERIMENT',None), \
             patch.object(experiment,'outside_project',return_value=live), \
             patch.object(experiment,'preflight',return_value={'pins':pins,'cli_version':'mock'}), \
             patch.dict(agents.AGENTS,{'claude':fixture}),patch.object(runner,'environment',return_value={}), \
             patch.object(grader,'grade',return_value=grader.failure('invalid_submission','mock baseline')), \
             contextlib.redirect_stdout(io.StringIO()):
            for args in (argv,argv+['--resume']):
                with patch.object(sys,'argv',args): runner.main()
            self.assertEqual(calls,['A'])
            batch=json.loads(out.read_text())
            row,=batch['rows']
            self.assertEqual((row['status'],row['agent_meta']['subtype']),('agent_failure','error_max_turns'))
            self.assertEqual(row['agent_outcome'],'agent_failure')
            self.assertEqual(batch['accounting']['agent_failure'],1)
            self.assertEqual(batch['accounting']['infrastructure_failure_excluding_grader_timeout'],0)
            self.assertEqual(batch['accounting']['infrastructure_failure'],0)
