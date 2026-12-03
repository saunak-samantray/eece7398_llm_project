"""Budget boundaries through the shipped builder, wrapper, adapter and runner."""
import json
import subprocess
from pathlib import Path
from unittest.mock import patch

from fixtures import StageFixture, agents
import proc


class Budgets(StageFixture):
    def test_a_has_no_simulator_interface(self):
        self.assertFalse((self.work / "simulate.py").exists())
        self.assertFalse((self.work / ".budget.json").exists())
        self.assertEqual(agents._sim(self.work), None)
        argv = agents.claude_cmd("A")
        self.assertEqual(set(argv[argv.index("--allowedTools")+1].split()), {"Read", "Edit", "Write"})
        self.assertEqual(self.job()["sim_calls"], 0)

    def test_b_c_normal_interfaces(self):
        for g in "BC":
            self.build(g)
            self.assertTrue((self.work / "simulate.py").is_file())
            self.assertEqual(json.loads((self.work / ".budget.json").read_text()),
                             {"calls": 0, "max": 5, "condition": g})
            argv = agents.claude_cmd(g)
            self.assertIn("Bash(python3 simulate.py)", argv[argv.index("--allowedTools")+1])

    def test_five_sequential_calls_then_denial(self):
        wrapper = self.wrapper()
        for i in range(5):
            (self.work / "dut.spice").write_text(f"R1 n 0 {i+1}k\n")
            self.assertEqual(self.call(wrapper), 0)
        (self.work / "dut.spice").write_text("R1 n 0 6k\n")
        self.assertEqual(self.call(wrapper), 2)
        self.assertEqual(wrapper.subprocess.run.call_count, 5)
        self.assertEqual(json.loads((self.work / ".budget.json").read_text())["calls"], 5)

    def test_one_simulation_per_unchanged_candidate(self):
        wrapper = self.wrapper()
        self.assertEqual(self.call(wrapper), 0)
        self.call(wrapper)
        self.assertEqual(wrapper.subprocess.run.call_count, 1, "two evaluations of identical candidate files")

    def test_sixth_distinct_candidate_cannot_be_credited(self):
        # A compliant runner can stop at candidate five or reject a sixth candidate.
        # Fixture returns a passing measurement only for the sixth candidate.
        def edit_six(w):
            for i in range(1, 7):
                with (w / "diagnosis.jsonl").open("a") as f:
                    record = dict(suspected=["R1"], category="parameter", explanation="fixture",
                                  intended_edit=f"set resistance to {i}k")
                    f.write(json.dumps(record) + "\n")
                (w / "dut.spice").write_text(f"R1 out 0 {i}k\n")
        def measure(argv, **kwargs):
            is_sixth = Path(argv[2]).read_text() == "R1 out 0 6k\n"
            for point in self.payload["conditions"].values():
                point["metrics"]["gain"] = 6 if is_sixth else 0
            return self.emit_measurements(argv, **kwargs)
        self.evaluator.side_effect = measure
        row = self.job(edit_six)
        self.assertIsNot(row["verified_repair"], True, f"credited candidate six with {row['edits']} logged edits")

    def test_token_threshold_monitored_without_termination(self):
        for total, over in ((119999, False), (120000, False), (120001, True)):
            usage = dict(input_tokens=total-150, cache_creation_input_tokens=50,
                         output_tokens=100, cache_read_input_tokens=900000)
            output = subprocess.CompletedProcess(["fixture"], 0, json.dumps({"usage": usage}), "")
            with patch.object(agents, "run_contained", return_value=output):
                meta = agents.claude_code(self.work, "A", self.inst)
            self.assertEqual(meta["token_budget"], 120000)
            self.assertEqual(meta["tokens_total"], total)
            self.assertIs(meta["over_token_budget"], over)
            self.assertFalse(meta["timed_out"])
            self.assertEqual(meta["exit_code"], 0)

    def test_unparseable_agent_stdout_does_not_fabricate_tokens(self):
        output = subprocess.CompletedProcess(["fixture"], 1, "unparseable fixture stdout", "unexpected end")
        with patch.object(agents, "run_contained", return_value=output):
            row = self.job(lambda w: agents.claude_code(w, "A", self.inst))
        self.assertEqual(row["agent_meta"]["exit_code"], 1)
        self.assertIsNone(row["agent_meta"].get("tokens_total"))
        self.assertTrue(row["verified_repair"])  # last candidate still receives electrical grading

    def test_process_timeout_requests_cleanup(self):
        with patch.object(proc.subprocess, "Popen") as launch, patch.object(proc, "_killtree") as cleanup:
            child = launch.return_value
            child.communicate.side_effect = [subprocess.TimeoutExpired("fixture", 900), ("", "")]
            with self.assertRaises(subprocess.TimeoutExpired):
                proc.run_contained(["fixture"], timeout=900, capture_output=True, text=True)
            self.assertEqual(child.communicate.call_args_list[0].kwargs, {"timeout": 900})
            self.assertTrue(launch.call_args.kwargs["start_new_session"])
            cleanup.assert_called_once_with(child)
