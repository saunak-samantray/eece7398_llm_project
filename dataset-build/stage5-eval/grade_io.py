"""Strict evaluator input and atomically published harness evidence."""
import json
import math
import os
import tempfile
from pathlib import Path


def finite(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON key: {key}')
        result[key] = value
    return result


def read_result(path):
    return json.loads(Path(path).read_text(), object_pairs_hook=unique_keys)


def validate_grid(circuit, payload):
    if not isinstance(payload, dict) or type(payload.get('simulation_ok')) is not bool:
        raise ValueError('invalid simulation_ok')
    grid = payload.get('conditions')
    if not isinstance(grid, dict):
        raise ValueError('missing measurement grid')
    missing = circuit.grid - grid.keys()
    extra = grid.keys() - circuit.grid
    if missing or extra:
        raise ValueError(f'grid mismatch: missing={sorted(missing)}, extra={sorted(extra)}')
    if 'points' in payload and (type(payload['points']) is not int or payload['points'] != len(grid)):
        raise ValueError('inconsistent measurement point count')
    for key, point in grid.items():
        if not isinstance(point, dict) or type(point.get('ok')) is not bool:
            raise ValueError(f'{key}: invalid point status')
        metrics = point.get('metrics', {})
        if not isinstance(metrics, dict) or (point['ok'] and not circuit.vis.keys() <= metrics.keys()):
            raise ValueError(f'{key}: incomplete metric record')
        if any(v is not None and not finite(v) for v in metrics.values()):
            raise ValueError(f'{key}: invalid numeric measurement')
    if payload['simulation_ok'] != all(p['ok'] for p in grid.values()):
        raise ValueError('inconsistent simulator and point status')


def save_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as tmp:
        try:
            json.dump(value, tmp, allow_nan=False, indent=1)
            tmp.flush()
            os.fsync(tmp.fileno())
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
