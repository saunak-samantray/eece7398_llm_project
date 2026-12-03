"""Reproduce the evidence tables for the frozen Trial 1 validity audit."""
import csv
import hashlib
import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.dont_write_bytecode = True
from feedback import HERE, ROOT, S5, check, fixture_cases, replay_quick

sys.path.insert(0, str(S5))
import hidden_tests
import task_builder
from task_ctx import Circuit

S4 = ROOT / "dataset-build/stage4-faults"
RELEASE = ROOT / "dataset-release"
ARCHIVE = ROOT / "audit/results/work-circuits"
FINAL = S5 / "trial1-complete-2026-12-01.json"
# Manually coded title cues. Other retained names carry only a category/combined label.
# Region is a functional area or role. Device dimensions give no signed repair direction.
TITLE = {
    "rb1-param-device-width": ("", "device width", ""),
    "rb1-param-input-width": ("input", "input device width", ""),
    "rb2-param-device-length": ("", "device length", ""),
    "rb3-conn-output-gate-drain-swap": ("output", "gate and drain terminals", "undo pin swap"),
    "rb4-struct-remove-diode-load": ("diode load", "diode-connected element", "restore removed element"),
    "rb5-param-passive-cap": ("", "capacitor", ""),
    "rb6-param-passive-res": ("", "resistor", ""),
    "rb7-struct-remove-passive": ("", "passive element", "restore removed element"),
}
CATEGORIES = dict(param="parameter", conn="connectivity", struct="structural")


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cite(path, text):
    lines = path.read_text().splitlines()
    n = next(i for i, item in enumerate(lines, 1) if text in item)
    return f"{path.relative_to(ROOT)}:{n}"


def refs(file, indices):
    return " | ".join(f"{file.relative_to(ROOT)}:{i}" for i in indices)


def indexed(path):
    result = {}
    for r in read(path)["rows"]:
        key = r["circuit"], r["instance"], r["condition"]
        check(r["split"] == "held_out" and r["trial"] == 1 and r["agent"] == "claude" and key not in result, key)
        result[key] = r
    check(len(result) == 156, path.name)
    return result


def task_evidence(final, cohort):
    release = {(r["circuit"], r["name"]): r for r in read(RELEASE / "dataset.json")["instances"]}
    results = []
    descriptions = {}
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        case = base / "case"
        case.mkdir()
        for cid in sorted({c for c, name in cohort}):
            circ = Circuit(cid)
            manifest = S4 / "instances" / cid / "instances.json"
            for inst in circ.instances():
                name = inst["name"]
                rec = release[cid, name]
                check((cid, name) in cohort, (cid, name))
                category = name.split("-")[1]
                check(CATEGORIES.get(category, category) == inst["category"] == rec["category"], name)
                if name.startswith("rb"):
                    check(name in TITLE, name)
                region, component, direction = TITLE.get(name, ("", "", ""))
                folder = RELEASE / "circuits" / cid / "faults" / name
                target = rec["target_file"]
                edited = folder / ("faulty_" + target)
                check(sha(edited) == rec["faulty_sha256"] == inst["patch"]["faulty_sha256"], name)
                metadata = read(manifest)["reference_sha256"]
                for filename, label in (("dut.spice", "dut"), ("params.cir", "params")):
                    original = circ.ref / filename
                    check(sha(original) == metadata[label], name)
                    shutil.copyfile(edited if filename == target else original, case / filename)
                tags, bodies = [], []
                for group in "ABC":
                    check((cid, name, group) in final, name)
                    w = task_builder.build(dict(inst, case=str(case)), group, base / "workspace", circ)
                    contents = (w / "TASK.md").read_text()
                    lines = contents.splitlines(keepends=True)
                    check(lines[0].strip() == f"# Circuit repair task {name}", name)
                    body = "".join(lines[1:])
                    check(descriptions.setdefault((cid, group), body) == body, name)
                    bodies.append(sha(w / "TASK.md"))
                    expected = {"dut.spice", "params.cir", "TASK.md", "spec.json", "diagnosis.jsonl"}
                    if group in "BC":
                        expected.update(("simulate.py", ".task.json", ".budget.json"))
                    check({p.name for p in w.iterdir()} == expected, name)
                    check(read(w / "spec.json")["visible_specs"] == circ.vis, name)
                    check((w / target).read_bytes() == edited.read_bytes(), name)
                    tags.append(lines[0].strip())
                markers = [(i, line.strip(), line.split()[-1]) for i, line in
                           enumerate(edited.read_text().splitlines(), 1)
                           if re.fullmatch(r"\s*\*\s*removed\s+\S+\s*", line, re.I)]
                removed = {t.split(":")[0].lower() for t in rec["targets"] if t.endswith(":removed")}
                check({m[2].lower() for m in markers} == removed, name)
                marked = bool(markers)
                results.append(dict(circuit=cid, task=name, heading=tags[0],
                    description_excerpt=" ".join(line.strip() for line in lines[2:4]),
                    archived_category=rec["category"],
                    category_token=category, title_region=region, title_component_or_attribute=component,
                    title_inverse_action=direction, exact_device_in_title=0,
                    title_source=cite(manifest, f'"name": "{name}"'),
                    title_render="dataset-build/stage5-eval/task_builder.py:20,66",
                    description_render="dataset-build/stage5-eval/task_builder.py:22-47,60-71",
                    body_varies_by_fault_within_circuit_condition=0,
                    task_md_sha256_A=bodies[0], task_md_sha256_B=bodies[1], task_md_sha256_C=bodies[2],
                    visible_marker=" | ".join(m[1] for m in markers),
                    marker_evidence=refs(edited, [m[0] for m in markers]),
                    altered_file_sha256=sha(edited),
                    affected_targets_auditor_only=" | ".join(rec["targets"]),
                    truth_source=cite(folder / "patch.json", '"target":'),
                    category_disclosed=1, location_region_or_line=int(bool(region) or marked),
                    exact_component_named=int(marked), inverse_direction_disclosed=int(bool(direction) or marked)))
    check(len(results) == len(cohort) == 52, "Held-out cohort coverage")
    return sorted(results, key=lambda r: (r["circuit"], r["task"]))


def oracle_controls(cohort):
    old = {}
    for filename in ("oracle-check-2026-12-01.json", "oracle-sweep-2026-12-01.json"):
        for r in read(S5 / filename)["rows"]:
            key = r["circuit"], r["instance"]
            check(r["agent"] == "oracle" and key not in old, key)
            old[key] = r["verified_repair"]
    corrected = old.copy()
    replacements = read(S5 / "oracle-47_9-fixed.json")["rows"]
    check(len({(r["circuit"], r["instance"]) for r in replacements}) == len(replacements) == 11, "Oracle keys")
    for r in replacements:
        key = r["circuit"], r["instance"]
        check(r["agent"] == "oracle" and key in old and key[0] == "lb_opamp_47_9", key)
        corrected[key] = r["verified_repair"]
    check(set(old) == cohort, "Oracle coverage")
    return old, corrected


def circuit_evidence(final, cohort):
    old, fixed = oracle_controls(cohort)
    feedback, references = [], []
    with TemporaryDirectory() as tmp:
        for p in sorted((S4 / "references").iterdir()):
            if not p.is_dir():
                continue
            circ = Circuit(p.name)
            folder = ARCHIVE / p.name / "ref"
            d = read(folder / "result.json")
            stored = sorted(folder.glob("v*_T*"))
            check(len(stored) == len(d["conditions"]) == 9, p.name)
            for point in stored:
                for file in ("dut.spice", "params.cir"):
                    check(sha(point / file) == sha(p / file), f"{p.name}/{point.name}/{file}")
            visible = d["simulation_ok"] and all(point["ok"] and all(
                not hidden_tests._fails(point["metrics"].get(k), rule) for k, rule in circ.vis.items())
                for point in d["conditions"].values())
            # Forbid fresh simulation during the archived-reference replay.
            with patch.object(hidden_tests, "_run", side_effect=RuntimeError("Expected cached measurements")):
                h = hidden_tests.run(None, None, tmp, circ, precomputed=d, case_dir=folder)
            tasks = [k for k in cohort if k[0] == p.name]
            current = h["H3_supply_current"]
            current_source = ""
            nominal_current = None
            if current["applicable"]:
                # Reconstruct the selected 27 C log and compare it to the specified nominal supply.
                pattern = r"v\.xtb_tran\.vdd#branch\s+(-?[\d.]+(?:[eE][-+]?\d+)?)"
                for point in sorted(folder.glob("v*_T27")):
                    log = point / "run.log"
                    match = re.search(pattern, log.read_text())
                    if match:
                        if not current_source:
                            check(abs(float(match[1])) == current["value"], p.name)
                            current_source = cite(log, match[0])
                        if point.name == "v" + circ.nominal.replace("_", "_T"):
                            nominal_current = abs(float(match[1]))
            references.append(dict(circuit=p.name, split=circ.spec["split"], matched_reference_points=len(stored),
                visible_pass=int(visible), hidden_pass=int(h["all_passed"]), applicable_hidden=h["checks_applied"],
                H3_selected_A=current.get("value"), H3_selected_source=current_source,
                declared_nominal_H3_A=nominal_current, H3_limit_A=current.get("limit"),
                oracle_tasks=len(tasks), old_oracle_pass=sum(old[k] for k in tasks) if tasks else None,
                corrected_oracle_pass=sum(fixed[k] for k in tasks) if tasks else None,
                visible_source=cite(folder / "result.json", '"conditions"'),
                hidden_source="dataset-build/stage5-eval/hidden_tests.py:98-158"))
            if tasks:
                emitted, lookup, outputs = replay_quick(p.name, d, circ.spec)
                group_calls = Counter()
                for k, r in final.items():
                    if k[0] == p.name:
                        group_calls[k[-1]] += r["sim_calls"]
                feedback.append(dict(circuit=p.name, tasks=len(tasks), actual_quick_key=emitted,
                    wrapper_key=lookup, key_match=int(emitted == lookup), recorded_B_calls=group_calls["B"],
                    recorded_C_calls=group_calls["C"], evaluator_source=cite(p / "evaluator.py", "pts="),
                    wrapper_source="dataset-build/stage5-eval/simulate.py:36-55",
                    **{f"final_verified_{g}": sum(final[c, n, g]["verified_repair"] for c, n in tasks)
                       for g in "ABC"}, reference_keys=" | ".join(d["conditions"][emitted]["metrics"]),
                    visible_spec_keys=" | ".join(circ.vis), **outputs))
    return feedback, references


def h3_rows(final):
    old = indexed(S5 / "trial1-held-out-2026-12-01.json")
    revised = indexed(S5 / "trial1-regraded-2026-12-01.json")
    check(old.keys() == revised.keys() == final.keys(), "Snapshot keys")
    evidence = []
    for key, a in sorted(old.items()):
        b = revised[key]
        if key[0] != "lb_opamp_47_9":
            check(a == b, key)
            continue
        x, y = (r["hidden_detail"]["H3_supply_current"] for r in (a, b))
        check(x["value"] == y["value"] and a["agent_meta"] == b["agent_meta"] and
              a["visible_detail"] == b["visible_detail"] and b["regraded"] and
              all(a["hidden_detail"][f] == b["hidden_detail"][f] for f in a["hidden_detail"]
                  if f not in ("H3_supply_current", "all_passed")), key)
        for measure in (x, y):
            check((measure["value"] < measure["limit"]) == measure["passed"], key)
        evidence.append(dict(circuit=key[0], task=key[1], condition=key[2], current_A=x["value"],
            original_limit_A=x["limit"], revised_limit_A=y["limit"], original_h3=int(x["passed"]),
            revised_h3=int(y["passed"]), original_verified=int(a["verified_repair"]),
            revised_verified=int(b["verified_repair"]), later_replaced=int(b != final[key]),
            final_verified=int(final[key]["verified_repair"])))
    return evidence


def main():
    final = indexed(FINAL)
    cohort = {(c, name) for c, name, g in final}
    tasks = task_evidence(final, cohort)
    fixtures = fixture_cases()
    quick, references = circuit_evidence(final, cohort)
    thresholds = h3_rows(final)
    for filename, rows in (("task_leakage", tasks), ("feedback_fixtures", fixtures),
                           ("circuit_feedback", quick), ("reference_controls", references),
                           ("h3_regrade", thresholds)):
        with (HERE / (filename + ".csv")).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    print("Tasks:", len(tasks), "reconstructed workspaces:", 3*len(tasks))
    for key in ("category_disclosed", "location_region_or_line", "exact_component_named", "inverse_direction_disclosed"):
        print(key, sum(r[key] for r in tasks))
    print("Mock pairs:", len(fixtures), "circuit replays:", len(quick),
          "quick-key mismatches:", sum(not r["key_match"] for r in quick))
    print("Reference controls passing:", sum(r["visible_pass"] and r["hidden_pass"] for r in references),
          "of", len(references), "H3 verdict flips:",
          sum(r["original_verified"] != r["revised_verified"] for r in thresholds))


if __name__ == "__main__":
    main()
