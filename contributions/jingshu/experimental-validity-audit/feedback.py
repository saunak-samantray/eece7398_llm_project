"""Exercise the shipped B/C wrapper in disposable directories with identical evaluator bytes."""
import contextlib
import importlib.util
import io
import json
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
S5 = ROOT / "dataset-build/stage5-eval"
SPECS = {
    "gain_dB": {"op": ">", "limit": 10},
    "swing_V": {"op": "between", "lo": 0.8, "hi": 1.2},
    "iq_A": {"op": "<", "limit": 0.005},
}


def module_at(path):
    spec = importlib.util.spec_from_file_location("audit_target", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(condition, message):
    if not condition:
        raise ValueError(message)


def render_pair(spec, payload, exhausted=False):
    """Only the evaluator subprocess is substituted. Capture the real wrapper's stdout."""
    outputs = {}
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        shutil.copyfile(S5 / "simulate.py", w / "simulate.py")
        (w / "spec.json").write_text(json.dumps(spec))
        (w / ".task.json").write_text(json.dumps({"evaluator": "mock_evaluator"}))
        wrapper = module_at(w / "simulate.py")

        def deliver(argv, **kwargs):
            check(argv[1] == "mock_evaluator" and argv[-1] == "--quick", "Evaluator invocation")
            if payload is not None:
                Path(argv[3]).write_text(json.dumps(payload))
            return None

        for group in ("B", "C"):
            budget = w / ".budget.json"
            budget.write_text(json.dumps(dict(condition=group, max=5, calls=5 if exhausted else 0)))
            capture = io.StringIO()
            with patch.object(wrapper.subprocess, "run", side_effect=deliver) as mock:
                with contextlib.redirect_stdout(capture):
                    rc = wrapper.main()
            check(mock.call_count == int(not exhausted), "Unequal evaluator call count")
            check(json.loads(budget.read_text())["calls"] == (5 if exhausted else 1), "Budget counter")
            check(rc == (2 if exhausted else 0), "Wrapper return code")
            outputs[group] = capture.getvalue().strip()
    return outputs


def fixture_cases():
    spec = {"visible_specs": SPECS, "conditions": {"supply_V": [1.62, 1.8, 1.98]}}
    # Expected fragments check output independently of the wrapper's rendering helpers.
    cases = [
        ("precision_and_extra", True, "", {"gain_dB": 10.0000412345, "swing_V": 0.8,
                                          "iq_A": 0.005, "extra_Hz": 37.5},
         ("10.0000412345", "extra_Hz = 37.5"), ("10 > 10 +0.0% PASS", "0.8 between 0.8 and 1.2 -20.0% PASS", "0.005 < 0.005 +0.0% FAIL")),
        ("edges_and_missing", True, "", {"gain_dB": 10, "swing_V": 1.2, "iq_A": None},
         ("iq_A = (no value)",), ("10 > 10 +0.0% FAIL", "1.2 between 0.8 and 1.2 +20.0% PASS", "iq_A not measurable")),
        ("out_of_range", True, "", {"gain_dB": 9, "swing_V": 1.5},
         ("swing_V = 1.5",), ("9 > 10 -10.0% FAIL", "1.5 between 0.8 and 1.2 +25.0% FAIL", "iq_A not measurable")),
        ("failed_with_partial", False, "fixture convergence failure", {"gain_dB": 12},
         ("ngspice status: FAILED", "note: fixture convergence failure"), ("12 > 10 +20.0% PASS", "swing_V not measurable")),
        ("no_result_file", False, "", {}, ("ngspice status: FAILED",), ("gain_dB not measurable",)),
        ("budget_exhausted", False, "", {}, ("BUDGET EXHAUSTED: 5/5",), ("BUDGET EXHAUSTED: 5/5",)),
    ]
    rows = []
    for name, ok, reason, metrics, b_expect, c_expect in cases:
        payload = {"conditions": {"1.8_27": {"ok": ok, "metrics": metrics, "reason": reason}}}
        if name == "no_result_file":
            payload = None
        outputs = render_pair(spec, payload, exhausted=name == "budget_exhausted")
        for g, tokens in (("B", b_expect), ("C", c_expect)):
            flat = " ".join(outputs[g].split())
            check(all(token in flat for token in tokens), f"{name} {g}: {flat}")
        check("extra_Hz" not in outputs["C"] and "convergence failure" not in outputs["C"], name)
        check("deviation" not in outputs["B"] and "target" not in outputs["B"], name)
        rows.append(dict(fixture=name, evaluator_json=json.dumps(payload), checked=1, **outputs))
    return rows


def replay_quick(circuit, reference, spec):
    """Use the actual evaluator's point selection. Replace electrical simulation with archived data."""
    path = ROOT / "dataset-build/stage4-faults/references" / circuit / "evaluator.py"
    evaluator = module_at(path)
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        result = w / "result.json"
        argv = [str(path), "mock_dut", str(result), str(w / "case"), "mock_params", "--quick"]

        def point(case, dut, params, volts, temp):
            return reference["conditions"][f"{volts}_{temp}"]

        with patch.object(evaluator, "run_point", side_effect=point) as mock:
            with patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()):
                check(evaluator.main() == 0, f"Archived reference failed: {circuit}")
        check(mock.call_count == 1, circuit)
        data = json.loads(result.read_text())
    emitted, = data["conditions"]
    supplies = spec["conditions"]["supply_V"]
    lookup = f"{supplies[len(supplies)//2]}_27"
    outputs = render_pair(spec, data)
    matches = emitted == lookup
    check(("ngspice status: completed" in outputs["B"]) == matches, circuit)
    check(outputs["C"].count("not measurable") == (0 if matches else len(spec["visible_specs"])), circuit)
    return emitted, lookup, outputs
