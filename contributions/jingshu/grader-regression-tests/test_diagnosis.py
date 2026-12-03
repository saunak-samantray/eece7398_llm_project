"""Scoring, CLI baseline selection, and agreement on synthetic human-rating pairs."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fixtures import StageFixture, PARAMS, REPAIRED
import diagnosis
import task_ctx


class Diagnosis(StageFixture):
    def test_combined_second_part_and_category(self):
        parts = [dict(target="M2:gate", category="connectivity", old_line="M2 out g 0 0 nf",
                      new_line="M2 out bad 0 0 nf"),
                 dict(target="R14", category="parameter", old_line="R14 in 0 2k", new_line="R14 in 0 9k")]
        inst = dict(self.inst, target="M2 + R14", category="combined", patch=dict(kind="chain", parts=parts))
        s = diagnosis.score_record({"suspected": ["r14"], "category": "combined"}, inst)
        self.assertEqual((s["localization"], s["category_correct"]), ("exact", True))
        miss = diagnosis.score_record({"suspected": ["unrelated"], "category": "parameter"}, inst)
        self.assertEqual((miss["localization"], miss["category_correct"]), ("miss", False))

    def test_combined_category_available_in_task_schema(self):
        # A combined task built through the real builder should offer the scorer's accepted label.
        self.inst.update(category="combined", patch=dict(kind="chain", parts=[self.inst["patch"], dict(
            target="R2", category="parameter", old_line="R2 in 0 10k",
            new_line="R2 in 0 2k", reference_sha256=self.inst["patch"]["reference_sha256"])]))
        self.build()
        schema = next(line for line in (self.work / "TASK.md").read_text().splitlines() if '"category":' in line)
        self.assertIn("combined", schema)

    def test_consistency_on_faulty_to_final_diff(self):
        changed = diagnosis.changed_elements((self.case / "dut.spice").read_text(), REPAIRED, PARAMS, PARAMS)
        for suspected, expected in ((["R1"], True), (["R2"], False), ([], None)):
            result = diagnosis.score_record({"suspected": suspected}, self.inst, changed)
            self.assertIs(result["edit_consistent"], expected)

    def test_parameter_change_survives_following_param_line(self):
        changed = diagnosis.changed_elements(REPAIRED, REPAIRED, PARAMS, PARAMS.replace("wM1=1", "wM1=8"))
        self.assertTrue({"M1", "wM1"} & changed, f"changed elements = {sorted(changed)}")

    def test_cli_exact_repair_is_edit_consistent(self):
        def repair(w):
            (w / "dut.spice").write_text(REPAIRED)
            record = dict(suspected=["R1"], category="parameter", intended_edit="restore R1")
            (w / "diagnosis.jsonl").write_text(json.dumps(record)+"\n")
        row = self.job(repair)
        data = self.root / "fixture.json"
        data.write_text(json.dumps({"rows": [row], "circuits": [row["circuit"]]}))
        with patch.object(diagnosis, "HERE", self.root), patch.object(sys, "argv", ["diagnosis", "score", str(data)]):
            with patch.object(task_ctx.Circuit, "instances", return_value=[self.inst]), contextlib.redirect_stdout(io.StringIO()):
                diagnosis.main()
        saved = json.loads((self.root / "fixture-diagnosis.json").read_text())
        self.assertTrue(saved["scores"][0]["edit_consistent"], "CLI compared an exact repair to the good reference")


class Kappa(unittest.TestCase):
    def score(self, pairs):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ratings.json"
            path.write_text(json.dumps({"items": [dict(rater_A=a, rater_B=b) for a, b in pairs]}))
            return diagnosis.cohens_kappa(path)

    def test_empty_and_unpaired_ratings(self):
        for pairs in ([], [("correct", ""), ("", "incorrect")]):
            result = self.score(pairs)
            self.assertEqual((result["rated"], result["total"]), (0, len(pairs)))
            self.assertNotIn("cohens_kappa", result)

    def test_regular_agreement_with_incomplete_pair(self):
        result = self.score([("correct", "correct"), ("correct", "partial"),
                             ("partial", "partial"), ("partial", "partial"), ("correct", "")])
        self.assertEqual((result["rated"], result["total"], result["observed_agreement"],
                          result["expected_agreement"], result["cohens_kappa"]), (4, 5, .75, .5, .5))

    def test_perfect_agreement_multiple_labels(self):
        self.assertEqual(self.score([("correct", "correct"), ("partial", "partial")])["cohens_kappa"], 1.0)

    def test_constant_single_label_kappa_is_undefined(self):
        result = self.score([("correct", "correct")]*3)
        self.assertEqual((result["observed_agreement"], result["expected_agreement"]), (1, 1))
        self.assertIsNone(result.get("cohens_kappa"), "expected agreement = 1 makes kappa undefined")
