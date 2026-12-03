"""A temporary stage-4 tree and mocked process boundaries for the real stage-5 code."""
import contextlib
import hashlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
STAGE = ROOT / "dataset-build/stage5-eval"
sys.path.insert(0, str(STAGE))
import agents
import grader
import runner
import task_builder
import task_ctx

CID = "lb_opamp_47_9"  # select the real per-circuit H3 override
FAULTY = "R1 out 0 9k\nR2 in 0 2k\n"
REPAIRED = "R1 out 0 1k\nR2 in 0 2k\n"
PARAMS = ".param wM1=1\n.param wM2=2\n"


class StageFixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.case = self.root / "case"
        self.case.mkdir()
        (self.case / "dut.spice").write_text(FAULTY)
        (self.case / "params.cir").write_text(PARAMS)
        self.ref = self.root / "references" / CID
        self.ref.mkdir(parents=True)
        self.supplies = [1.8, 1.89, 1.98]
        self.temps = [-40, 27, 125]
        spec = dict(visible_specs={"gain": dict(op=">", limit=5, analysis="mock")},
                    conditions=dict(supply_V=self.supplies, temperature_C=self.temps, corner="tt"),
                    pdk="fixture", simulator="fixture")
        (self.ref / "spec.json").write_text(json.dumps(spec))
        (self.ref / "dut.spice").write_text(REPAIRED)
        (self.ref / "params.cir").write_text(PARAMS)
        self.inst = dict(circuit_id=CID, name="fixture", family="fixture", split="held_out",
                         category="parameter", generation_method="rule_based", difficulty="easy",
                         target="R1", case=str(self.case), patch=dict(
                             target="R1", old_line=REPAIRED.splitlines()[0],
                             new_line=FAULTY.splitlines()[0],
                             reference_sha256=hashlib.sha256(REPAIRED.encode()).hexdigest()))
        self.replace(task_ctx, "S4", self.root)
        self.replace(runner, "HERE", self.root)
        self.replace(runner, "ROWFILE", [self.root / "rows.jsonl"])
        self.replace(runner, "DONE", [0])
        self.replace(runner, "LIMIT_RUN", [0])
        self.replace(runner, "STOPPED", threading.Event())
        self.replace(grader, "_COST", [{CID: {"ref_seconds": 800}}])
        self.circuit = task_ctx.Circuit(CID)
        self.replace(agents, "run_contained", side_effect=AssertionError("Unexpected agent launch"))
        self.evaluator = self.replace(grader, "run_contained", side_effect=self.emit_measurements)
        self.replace(subprocess, "Popen", side_effect=AssertionError("External processes disabled"))
        self.payload = dict(simulation_ok=True, conditions={
            f"{v}_{t}": dict(ok=True, metrics={"gain": 6}) for v in self.supplies for t in self.temps})
        self.current = 0.01
        self.work = self.root / "standalone"
        self.build()

    def replace(self, module, name, *args, **kwargs):
        p = patch.object(module, name, *args, **kwargs)
        self.addCleanup(p.stop)
        return p.start()

    def build(self, group="A"):
        return task_builder.build(self.inst, group, self.work, self.circuit)

    def emit_measurements(self, argv, **kwargs):
        _, _, dut, result, case, params = argv
        # Validate that grading opens a fresh copy, outside the candidate workspace.
        self.assertEqual(Path(dut).parent, Path(result).parent)
        self.assertEqual(Path(params).parent, Path(result).parent)
        log_dir = Path(case) / "v1.89_T27"
        log_dir.mkdir(parents=True)
        lines = ["Calculate Offset***", " 0.001 = offset", "slew_pos: 1e9", "slew_neg: -1e9"]
        if self.current is not None:
            lines.append(f"v.xtb_tran.vdd#branch {-self.current!r}")
        (log_dir / "run.log").write_text("\n".join(lines))
        Path(result).write_text(json.dumps(self.payload))
        return subprocess.CompletedProcess(argv, 0)

    def grade(self):
        return grader.grade(self.work, self.root / "graded", self.circuit)

    def job(self, action=None, group="A", trial=1):
        def fake_agent(w, cond, inst):
            if action is not None:
                value = action(w)
                if isinstance(value, dict):
                    return value
            return {"timed_out": False}
        with patch.dict(agents.AGENTS, {"fixture": fake_agent}), contextlib.redirect_stdout(io.StringIO()):
            return runner.one((self.inst, group, "fixture", trial))

    @staticmethod
    def totals(rows):
        return runner.aggregate(rows, keys=("family",))["family"].get("fixture", {}).get("A", {})

    def wrapper(self):
        self.build("B")
        spec = importlib.util.spec_from_file_location("fixture_simulate", self.work / "simulate.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        def evaluate(argv, **kwargs):
            Path(argv[3]).write_text(json.dumps(self.payload))
            return subprocess.CompletedProcess(argv, 0)
        self.replace(module.subprocess, "run", side_effect=evaluate)
        return module

    @staticmethod
    def call(wrapper):
        with contextlib.redirect_stdout(io.StringIO()):
            return wrapper.main()
