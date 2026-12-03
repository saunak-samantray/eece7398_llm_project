"""Electrical decision logic on synthetic measurements and runner error accounting."""
import json
import math
import subprocess
from pathlib import Path
from unittest.mock import patch

from fixtures import REPAIRED, StageFixture, agents, grader, runner
import task_ctx


class Grading(StageFixture):
    def test_legal_visible_hidden_pass(self):
        (self.work / "dut.spice").write_text(REPAIRED)
        verdict = self.grade()
        self.assertEqual([verdict[k] for k in ("legal", "visible_pass", "hidden_pass", "verified_repair")],
                         [True, True, True, True])
        self.assertEqual(verdict["hidden_detail"]["H1_corners"]["points"], 8)
        self.assertEqual((self.root / "graded/dut.spice").read_bytes(), (self.work / "dut.spice").read_bytes())

    def test_visible_pass_hidden_fail(self):
        self.current = 0.020
        row = self.job()
        self.assertEqual((row["visible_pass"], row["hidden_pass"], row["verified_repair"]), (True, False, False))
        self.assertEqual(self.totals([row])["tasks"], 1)

    def test_visible_failure_on_one_corner(self):
        self.payload["conditions"]["1.8_-40"]["metrics"]["gain"] = 5
        verdict = self.grade()
        self.assertFalse(verdict["verified_repair"])
        self.assertEqual(verdict["visible_detail"]["1.8_-40"], ["gain"])
        self.assertFalse(verdict["hidden_detail"]["H1_corners"]["passed"])

    def test_unsimulatable_submission(self):
        self.payload["simulation_ok"] = False
        self.payload["conditions"]["1.89_27"] = {"ok": False}
        row = self.job()
        self.assertEqual([row[k] for k in ("legal", "visible_pass", "hidden_pass", "verified_repair")], [False]*4)
        self.assertEqual(self.totals([row]), dict(verified=0, tasks=1, rate=0.0))

    def test_missing_dut_is_scored_failure(self):
        row = self.job(lambda w: (w / "dut.spice").unlink())
        self.evaluator.assert_not_called()
        self.assertIs(row["verified_repair"], False, row["infra_error"])
        self.assertEqual(self.totals([row])["tasks"], 1)

    def test_missing_params_is_scored_failure(self):
        row = self.job(lambda w: (w / "params.cir").unlink())
        self.evaluator.assert_not_called()
        self.assertIs(row["verified_repair"], False, row["infra_error"])
        self.assertEqual(self.totals([row])["tasks"], 1)

    def test_no_result_file_keeps_evaluator_reason(self):
        self.evaluator.side_effect = lambda *a, **kw: subprocess.CompletedProcess(a, 1)
        row = self.job()
        self.assertFalse(row["verified_repair"])
        self.assertIn("evaluator produced no result", str(row["infra_error"] or row.get("reason")))

    def test_inconsistent_positive_grade_missing_hidden_pass(self):
        incomplete = dict(legal=True, verified_repair=True, visible_pass=True)
        with patch.object(grader, "grade", return_value=incomplete):
            row = self.job()
        self.assertIsNone(row["verified_repair"])
        self.assertIn("hidden_pass", row["infra_error"])

    def test_missing_diagnosis_preserves_electrical_score(self):
        row = self.job(lambda w: (w / "diagnosis.jsonl").unlink())
        self.evaluator.assert_called_once()
        self.assertIs(row["verified_repair"], True, row["infra_error"])
        self.assertEqual(self.totals([row])["tasks"], 1)

    def test_malformed_diagnosis_preserves_electrical_score(self):
        row = self.job(lambda w: (w / "diagnosis.jsonl").write_text('{"suspected":'))
        self.evaluator.assert_called_once()
        self.assertIs(row["verified_repair"], True, row["infra_error"])
        self.assertEqual(self.totals([row])["tasks"], 1)

    def test_empty_diagnosis_log(self):
        row = self.job()
        self.assertEqual((row["verified_repair"], row["diagnoses"], row["diagnosis_records"]), (True, 0, []))

    def test_invalid_evaluator_json_is_infrastructure_failure(self):
        def malformed(argv, **kwargs):
            Path(argv[3]).write_text("{broken")
        self.evaluator.side_effect = malformed
        row = self.job()
        self.assertIn("JSONDecodeError", row["infra_error"])
        self.assertIsNone(row["verified_repair"])

    def test_incomplete_grid_cannot_verify(self):
        self.payload["conditions"] = {"1.8_-40": self.payload["conditions"]["1.8_-40"]}
        row = self.job()
        self.assertIsNot(row["verified_repair"], True, "only one non-nominal point supplied out of nine")

    def test_grader_timeout_is_unresolved_and_recorded(self):
        self.evaluator.side_effect = subprocess.TimeoutExpired("mock evaluator", 4800)
        row = self.job()
        self.assertEqual(self.evaluator.call_args.kwargs["timeout"], 4800)
        self.assertIn("TimeoutExpired", row["infra_error"])
        self.assertIsNone(row["verified_repair"])
        self.assertEqual(json.loads((self.root / "rows.jsonl").read_text()), row)
        self.assertTrue(runner._compromised(row))

    def test_all_scheduled_slots_denominator(self):
        passed = self.job()
        self.evaluator.side_effect = subprocess.TimeoutExpired("mock evaluator", 4800)
        unresolved = self.job(trial=2)
        self.assertEqual(self.totals([passed, unresolved])["tasks"], 2,
                         "all-scheduled denominator requested; runner.aggregate excludes infra_error")

    def test_infrastructure_exception_is_persisted(self):
        self.evaluator.side_effect = OSError("fixture evaluator unavailable")
        row = self.job()
        self.assertIn("OSError: fixture evaluator unavailable", row["infra_error"])
        self.assertIsNone(row["legal"])
        self.assertTrue(runner._compromised(row))
        self.assertEqual(self.totals([row]), {})

    def test_agent_timeout_grades_latest_candidate(self):
        agents.run_contained.side_effect = subprocess.TimeoutExpired("mock agent", 900)
        for trial, (current, expected) in enumerate(((0.010, True), (0.020, False)), 1):
            self.current = current
            row = self.job(lambda w: agents.claude_code(w, "A", self.inst), trial=trial)
            self.assertTrue(row["agent_meta"]["timed_out"])
            self.assertEqual(agents.run_contained.call_args.kwargs["timeout"], 900)
            self.assertIsNone(row["agent_meta"]["tokens_total"])
            self.assertIs(row["verified_repair"], expected)
        saved = [json.loads(line) for line in (self.root / "rows.jsonl").read_text().splitlines()]
        self.assertEqual(self.totals(saved), dict(verified=1, tasks=2, rate=0.5))

    def test_h3_strict_boundary_in_amperes(self):
        for current, expected in ((0.00920212, True), (math.nextafter(0.0184, 0), True),
                                  (0.0184, False), (math.nextafter(0.0184, 1), False)):
            self.current = current
            result = self.grade()
            check = result["hidden_detail"]["H3_supply_current"]
            self.assertEqual((check["value"], check["limit"], check["passed"]), (current, 0.0184, expected))
            self.assertIs(result["verified_repair"], expected)

    def test_applicable_but_missing_probe(self):
        self.current = None
        result = self.grade()
        h3 = result["hidden_detail"]["H3_supply_current"]
        self.assertEqual((h3["applicable"], h3["value"], h3["passed"]), (True, None, False))
        self.assertFalse(result["verified_repair"])

    def test_h3_family_default_without_override(self):
        self.circuit.cid = "fixture_without_override"
        self.circuit.probes = ("idd_abs_A",)
        for self.current, expected in ((0.004999, True), (0.005, False)):
            h3 = self.grade()["hidden_detail"]["H3_supply_current"]
            self.assertEqual((h3["limit"], h3["passed"]), (0.005, expected))

    def test_not_applicable_is_excluded(self):
        self.circuit.probes = ()
        detail = self.grade()["hidden_detail"]
        self.assertTrue(detail["all_passed"])
        self.assertEqual(detail["checks_applied"], 1)
        for name in ("H2_offset", "H3_supply_current", "H5_grid_spread"):
            self.assertFalse(detail[name]["applicable"])
            self.assertNotIn("passed", detail[name])

    def test_task_ctx_numeric_comparators(self):
        for value, spec, expected in ((None, {"op": ">", "limit": 0}, False),
                                      (3, {"op": ">", "limit": 3}, False),
                                      (3, {"op": "<", "limit": 3}, False),
                                      (2, {"op": "between", "lo": 2, "hi": 3}, True),
                                      (3, {"op": "between", "lo": 2, "hi": 3}, True)):
            self.assertIs(task_ctx.spec_ok(value, spec), expected)
