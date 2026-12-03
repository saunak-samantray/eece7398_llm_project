"""Read-only exposure checks on recorded Trial 1 rows. No grading or simulation."""
import json
import unittest
from collections import Counter

from fixtures import STAGE, runner
from task_ctx import Circuit


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((STAGE / "trial1-complete-2026-12-01.json").read_text())
        cls.rows = cls.data["rows"]

    def test_matched_denominators_and_timeouts(self):
        keys = {(r["circuit"], r["instance"], r["condition"], r["trial"]) for r in self.rows}
        self.assertEqual(len(keys), len(self.rows))
        self.assertEqual({k[-1] for k in keys}, {1})
        self.assertEqual(len({k[:2] for k in keys}), 52)
        for group, count in zip("ABC", (50, 51, 50)):
            rows = [r for r in self.rows if r["condition"] == group]
            self.assertEqual(len(rows), 52)
            self.assertFalse(any(r["infra_error"] for r in rows))
            cells = runner.aggregate(rows, keys=("family",))["family"]
            self.assertEqual(sum(v[group]["tasks"] for v in cells.values()), 52)
            self.assertEqual(sum(v[group]["verified"] for v in cells.values()), count)
        timed = [r for r in self.rows if r["agent_meta"]["timed_out"]]
        self.assertEqual((len(timed), sum(r["verified_repair"] for r in timed)), (4, 1))
        self.assertTrue(all(r["agent_meta"]["timeout_s"] == 900 for r in timed))

    def test_recorded_grids_and_verdict_schema(self):
        circuits = {cid: Circuit(cid) for cid in self.data["circuits"]}
        for row in self.rows:
            circ = circuits[row["circuit"]]
            conditions = circ.spec["conditions"]
            grid = {f"{v}_{t}" for v in conditions["supply_V"] for t in conditions["temperature_C"]}
            self.assertEqual(set(row["visible_detail"]), grid)
            self.assertEqual(set(row["hidden_detail"]["H1_corners"]["detail"]), grid - {circ.nominal})
            self.assertIsInstance(row["hidden_pass"], bool)
            self.assertEqual(row["legal"] and row["visible_pass"] and row["hidden_pass"], row["verified_repair"])

    def test_recorded_edit_and_call_counts(self):
        self.assertEqual(self.data["budgets"]["candidate_edits"], 5)
        self.assertEqual(max(r["edits"] for r in self.rows), 3)
        self.assertEqual(max(r["sim_calls"] for r in self.rows), 3)
        self.assertTrue(all(r["sim_calls"] == 0 for r in self.rows if r["condition"] == "A"))
        self.assertTrue(all(len(r["diagnosis_records"]) == r["edits"] for r in self.rows))
        excess = Counter(r["condition"] for r in self.rows if r["sim_calls"] > r["edits"])
        self.assertEqual(excess, {"B": 11, "C": 7})

    def test_recorded_token_coverage_and_excess(self):
        self.assertEqual(self.data["budgets"]["token_budget"], 120000)
        self.assertIs(self.data["budgets"]["token_budget_enforced"], False)
        totals = [(r["condition"], r["agent_meta"]["tokens_total"]) for r in self.rows
                  if r["agent_meta"].get("tokens_total") is not None]
        self.assertEqual(len(totals), 152)
        self.assertEqual([(g, n) for g, n in totals if n > 120000], [("B", 166268)])

    def test_combined_label_coverage(self):
        combined = [r for r in self.rows if r["fault_category"] == "combined"]
        labels = Counter(d.get("category") for r in combined for d in r["diagnosis_records"])
        self.assertEqual(len(combined), 30)
        self.assertEqual(labels, {"structural": 28, "connectivity": 21, "parameter": 11})
