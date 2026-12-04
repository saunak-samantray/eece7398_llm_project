"""Protected Stage 5 entry point for a single measurement on a frozen circuit."""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import candidates

from task_ctx import Circuit


def measure(circuit, dut, params, case):
    spec = importlib.util.spec_from_file_location('circuit_evaluator', circuit.evaluator)
    evaluator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(evaluator)
    if circuit.nominal_point not in evaluator.FULL:
        raise ValueError(f'{circuit.cid}: configured nominal point missing from evaluator grid')
    point = evaluator.run_point(case, dut, params, *circuit.nominal_point)
    return {'simulation_ok': point['ok'], 'conditions': {circuit.nominal: point}}


def main():
    dut, result, case, params = map(Path, sys.argv[1:5])
    if len(sys.argv) != 6:
        with candidates.transaction(dut.parent) as db:
            candidates.deny(db, None, None, 'single-use simulation reservation required')
    dut_bytes, params_bytes, circuit = candidates.claim(dut.parent, sys.argv[5])
    with tempfile.TemporaryDirectory(dir=result.parent) as tmp:
        source = Path(tmp)
        (source/'dut.spice').write_bytes(dut_bytes)
        (source/'params.cir').write_bytes(params_bytes)
        payload = measure(Circuit(circuit), source/'dut.spice', source/'params.cir', case)
    result.write_text(json.dumps(payload))
    return 0 if payload['simulation_ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
