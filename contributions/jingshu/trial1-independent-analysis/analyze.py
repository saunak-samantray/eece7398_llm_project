"""Rebuild the Trial 1 tables, figures and report from three pinned JSON snapshots."""
import csv
import hashlib
import itertools
import json
import math
import operator
import statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[2] / "dataset-build" / "stage5-eval"
FILES = {
    "original": ("trial1-held-out-2026-12-01.json", "be28a19c9185879ed455e15166086d5cddd45ac6f59304b5851661b8296ce7f0"),
    "regraded": ("trial1-regraded-2026-12-01.json", "dad5ff2a867df72f5c659efc599bca4183383eb0df1dd58d830e00025af3a2eb"),
    "final": ("trial1-complete-2026-12-01.json", "8af00d78e11f0b8530c1699fdaad4c5ffe2ec5a440272d10fbf76dacaa6a82bc"),
}
GROUPS = ("A", "B", "C")
KEY = ("circuit", "instance", "agent", "trial", "condition")
USAGE = ("tokens_in", "tokens_out", "tokens_cache_read", "tokens_total", "cost_usd")
METRICS = ("sim_calls", "edits", "wall_seconds", *USAGE)
GRADED = {"legal", "visible_pass", "hidden_pass", "verified_repair", "visible_detail",
          "hidden_detail", "regraded"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rescore(row):
    """Reconstruct visible and applicable H1–H5 decisions from saved evidence."""
    key = tuple(row[k] for k in KEY)
    vis = row["visible_detail"]
    h = row["hidden_detail"]
    h1 = h["H1_corners"]
    corners = h1["detail"]
    require(len(vis) == 9 and len(corners) == h1["points"] == 8, f"Grid size: {key}")
    require(all(vis[k] == v for k, v in corners.items()), f"Corner details: {key}")
    checks = {"H1_corners": not any(corners.values())}
    require(checks["H1_corners"] == h1["passed"], f"H1: {key}")

    probes = {k: h[k] for k in ("H2_offset", "H3_supply_current", "H5_grid_spread")}
    probes.update({f"H4_{k}": p for k, p in h["H4_probes"].items()})
    for name, probe in probes.items():
        if probe["applicable"]:
            compare = {"<": operator.lt, ">": operator.gt}[probe.get("op", "<")]
            value = probe["value"]
            checks[name] = value is not None and compare(value, probe["limit"])
            require(checks[name] == probe["passed"], f"{name}: {key}")
    require(len(checks) == h["checks_applied"], f"Hidden coverage: {key}")
    visible = row["legal"] and not any(vis.values())
    hidden = all(checks.values())
    result = visible and hidden
    require((visible, hidden, hidden, result) ==
            (row["visible_pass"], row["hidden_pass"], h["all_passed"], row["verified_repair"]),
            f"Verdict mismatch: {key}")
    return int(result), [k for k, passed in checks.items() if not passed]


def load(stage):
    filename, expected = FILES[stage]
    data = (SOURCE / filename).read_bytes()
    require(hashlib.sha256(data).hexdigest() == expected, f"Unexpected snapshot: {filename}")
    snapshot = json.loads(data)
    rows = {}
    scores = {}
    hidden_failures = {}
    for row in snapshot["rows"]:
        key = tuple(row[k] for k in KEY)
        require(key not in rows and row["split"] == "held_out" and
                key[2:4] == ("claude", 1), f"Unexpected record: {key}")
        rows[key] = row
        scores[key], hidden_failures[key] = rescore(row)
    tasks = {k[:-1] for k in rows}
    require(len(tasks) == 52 and set(rows) == {t + (g,) for t in tasks for g in GROUPS},
            f"Incomplete task matching: {stage}")
    # The published aggregates are independent consistency checks, never analysis inputs.
    for dimension, strata in snapshot["aggregate"].items():
        observed = defaultdict(list)
        for k, r in rows.items():
            observed[r[dimension], k[-1]].append(scores[k])
        for (label, group), values in observed.items():
            cell = strata[label][group]
            require((sum(values), len(values)) == (cell["verified"], cell["tasks"]),
                    f"Aggregate mismatch: {stage}/{dimension}/{label}/{group}")
    return rows, scores, hidden_failures


def build_records():
    raw, s0, _ = load("original")
    graded, s1, _ = load("regraded")
    final, s2, failed_checks = load("final")
    require(raw.keys() == graded.keys() == final.keys(), "Snapshot keys differ")
    records, flips, exceptions = [], [], []
    for k in sorted(final):
        old, mid, row = raw[k], graded[k], final[k]
        ids = dict(zip(KEY, k))
        changed = {f for f in old.keys() | mid.keys() if old.get(f) != mid.get(f)}
        require(changed <= GRADED, f"Regrade changed agent data: {k}")
        old_meta = old["agent_meta"]
        limited = old_meta["exit_code"] == 1 and "limit" in old_meta["result"].lower()
        replaced = mid != row
        require(limited == replaced, f"Rerun selection mismatch: {k}")
        meta = row["agent_meta"]
        usage = {f: meta.get(f) for f in USAGE}
        if usage["tokens_total"] is not None:
            require(usage["tokens_in"] + usage["tokens_out"] == usage["tokens_total"],
                    f"Token reconciliation: {k}")
        require(row["edits"] == row["diagnoses"] == len(row["diagnosis_records"]),
                f"Edit accounting: {k}")
        timeout = meta["timed_out"]
        outcome = ("timeout_" if timeout else "completed_") + ("pass" if s2[k] else "fail")
        record = dict(**ids, family=row["family"], fault_category=row["fault_category"],
                      difficulty=row["difficulty"], original=s0[k], regraded=s1[k], final=s2[k],
                      regrade_applied=int(bool(mid.get("regraded"))),
                      regrade_delta=s1[k]-s0[k], rerun=int(replaced), rerun_delta=s2[k]-s1[k],
                      original_exit_code=old_meta["exit_code"], original_tokens=old_meta["tokens_total"],
                      original_cost_usd=old_meta["cost_usd"], legal=int(row["legal"]),
                      visible_pass=int(row["visible_pass"]), hidden_pass=int(row["hidden_pass"]),
                      timed_out=int(timeout), outcome=outcome, infra_error=row["infra_error"],
                      agent_error=row["agent_error"], sim_calls=row["sim_calls"], edits=row["edits"],
                      wall_seconds=row["wall_seconds"], **usage)
        records.append(record)
        if s0[k] != s1[k]:
            before = old["hidden_detail"]
            after = mid["hidden_detail"]
            current = "H3_supply_current"
            other = set(before) - {current, "all_passed"}
            require(all(before[f] == after[f] for f in other)
                    and old["visible_detail"] == mid["visible_detail"]
                    and before[current]["value"] == after[current]["value"], f"Regrade attribution: {k}")
            flips.append(dict(**ids, current_A=before[current]["value"],
                              old_limit_A=before[current]["limit"], new_limit_A=after[current]["limit"],
                              old_h3=int(before[current]["passed"]), new_h3=int(after[current]["passed"]),
                              original=s0[k], regraded=s1[k], rerun=int(replaced), final=s2[k]))
        if timeout or not s2[k]:
            visible = sorted({metric for point in row["visible_detail"].values() for metric in point})
            exceptions.append(dict(**ids, outcome=outcome, timeout_s=meta.get("timeout_s"),
                                   wall_seconds=row["wall_seconds"], edits=row["edits"],
                                   visible_failures="|".join(visible),
                                   hidden_failures="|".join(failed_checks[k])))
    return records, flips, exceptions


def group_summaries(records):
    stages, resources = [], []
    for g in GROUPS:
        group = [r for r in records if r["condition"] == g]
        n = len(group)
        reruns = [r for r in group if r["rerun"]]
        counts = {stage: sum(r[stage] for r in group) for stage in FILES}
        transitions = Counter((r["regraded"], r["final"]) for r in reruns)
        outcomes = Counter(r["outcome"] for r in group)
        stages.append(dict(condition=g, tasks=n, **counts, final_rate=counts["final"]/n,
                           regraded_rows=sum(r["regrade_applied"] for r in group),
                           regrade_flips=sum(r["regrade_delta"] != 0 for r in group),
                           replaced=len(reruns), retained=n-len(reruns),
                           rerun_fail_pass=transitions[0, 1], rerun_pass_pass=transitions[1, 1],
                           rerun_fail_fail=transitions[0, 0], rerun_pass_fail=transitions[1, 0],
                           infra_errors=sum(bool(r["infra_error"]) for r in group),
                           agent_errors=sum(bool(r["agent_error"]) for r in group),
                           **{o: outcomes[o] for o in ("completed_pass", "completed_fail",
                                                       "timeout_pass", "timeout_fail")}))
        for metric in METRICS:
            values = [r[metric] for r in group if r[metric] is not None]
            total = sum(values) if all(isinstance(v, int) for v in values) else math.fsum(values)
            resources.append(dict(condition=g, metric=metric, observed=len(values), missing=n-len(values),
                                  total=total, mean=statistics.mean(values), median=statistics.median(values),
                                  minimum=min(values), maximum=max(values)))
    return stages, resources


def pair_tasks(records):
    by_task = defaultdict(dict)
    for r in records:
        by_task[r["circuit"], r["instance"]][r["condition"]] = r["final"]
    tasks = [dict(circuit=c, instance=i, **scores) for (c, i), scores in by_task.items()]
    pairs = []
    for left, right in itertools.combinations(GROUPS, 2):
        counts = Counter((t[left], t[right]) for t in tasks)
        pairs.append(dict(left=left, right=right, tasks=len(tasks), both_pass=counts[1, 1],
                          left_only=counts[1, 0], right_only=counts[0, 1], both_fail=counts[0, 0],
                          left_minus_right_pp=100*(counts[1, 0]-counts[0, 1])/len(tasks)))
    return tasks, pairs


def write_table(name, rows):
    with (HERE / "tables" / (name + ".csv")).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def draw_figures(stages, records):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = ("#22558a", "#b85c22", "#167463")
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    for i, (row, color) in enumerate(zip(stages, colors)):
        x = [j + (i-1)*0.24 for j in range(3)]
        bars = ax.bar(x, [row[s] for s in FILES], width=0.22, color=color, label=row["condition"])
        ax.bar_label(bars, padding=3)
    ax.set(xticks=range(3), xticklabels=["Original", "After regrade", "Final merge"],
           ylabel="Verified runs (52 per condition)", ylim=(0, 57))
    ax.set_title("Trial 1 scores across the three snapshots", loc="left")
    ax.legend(ncols=3, loc="upper left", frameon=False)
    fig.savefig(HERE / "figures" / "scores.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(10, 4.3), layout="constrained")
    for ax, metric, title in zip(axes, ("wall_seconds", "tokens_total", "cost_usd"),
                                  ("Elapsed seconds", "Tokens (thousands)", "Recorded USD")):
        for i, (g, color) in enumerate(zip(GROUPS, colors)):
            values = sorted(r[metric] for r in records if r["condition"] == g and r[metric] is not None)
            if metric == "tokens_total":
                values = [v/1000 for v in values]
            # Deterministic horizontal offsets expose repeated/nearby observations.
            x = [i + 0.21 * ((j * 7 % 17) - 8)/8 for j in range(len(values))]
            ax.scatter(x, values, color=color, alpha=0.56, s=12, linewidths=0)
            ax.hlines(statistics.median(values), i-0.30, i+0.30, color="#17212d", linewidth=2)
        ax.set(xticks=range(3), xticklabels=GROUPS, xlim=(-0.55, 2.55), title=title)
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", alpha=0.2)
    fig.suptitle("Final runs  •  each point is one recorded value, bars mark medians")
    fig.savefig(HERE / "figures" / "resources.png", dpi=160)
    plt.close(fig)


def markdown_table(headers, rows):
    def line(values):
        return "| " + " | ".join(map(str, values)) + " |"
    return "\n".join([line(headers), line(["---"] * len(headers)), *(line(r) for r in rows)])


def write_report(stages, resources, pairs, tasks):
    template = (HERE / "report-template.md.in").read_text(encoding="utf-8")
    metrics = {(r["condition"], r["metric"]): r for r in resources}
    patterns = Counter(tuple(t[g] for g in GROUPS) for t in tasks)
    tables = {
        "stages": markdown_table(["Group", "Original / 52", "Regraded / 52", "Replaced",
                                  "Net rerun gain", "Final / 52", "Final rate"],
                                 [[r["condition"], r["original"], r["regraded"], r["replaced"],
                                   r["final"]-r["regraded"], r["final"], f'{r["final_rate"]:.2%}']
                                  for r in stages]),
        "pairs": markdown_table(["Pair", "Both pass", "Left only", "Right only", "Both fail",
                                 "Left − right (pp)"],
                                [[r["left"]+" / "+r["right"], r["both_pass"], r["left_only"],
                                  r["right_only"], r["both_fail"], f'{r["left_minus_right_pp"]:+.2f}']
                                 for r in pairs]),
        "patterns": markdown_table(["A", "B", "C", "Tasks"],
                                   [[*("Pass" if v else "Fail" for v in pattern), n]
                                    for pattern, n in patterns.most_common()]),
        "resources": markdown_table(["Final resource", *GROUPS], [
            [label, *(f'{metrics[g, metric]["total"]:,.{digits}f} / {metrics[g, metric]["median"]:,.{med}f}'
                      for g in GROUPS)]
            for metric, label, digits, med in (
                ("sim_calls", "Simulator calls", 0, 0), ("edits", "Candidate edits", 0, 0),
                ("wall_seconds", "Agent wall time (s)", 2, 2), ("tokens_total", "Tokens", 0, 1),
                ("cost_usd", "Recorded cost (USD)", 2, 2))]),
        "sources": markdown_table(["Snapshot", "Source file", "SHA-256"],
                                 [[s, f"[{name}](../../../dataset-build/stage5-eval/{name})", f"`{digest}`"]
                                  for s, (name, digest) in FILES.items()]),
    }
    for key, table in tables.items():
        template = template.replace("{{" + key + "}}", table)
    (HERE / "REPORT.md").write_text(template, encoding="utf-8")


def main():
    records, flips, exceptions = build_records()
    stages, resources = group_summaries(records)
    tasks, pairs = pair_tasks(records)
    (HERE / "tables").mkdir(exist_ok=True)
    (HERE / "figures").mkdir(exist_ok=True)
    for name, rows in (("records", records), ("stage_summary", stages), ("resource_summary", resources),
                       ("paired_tasks", tasks), ("paired_comparisons", pairs),
                       ("threshold_changes", flips), ("failures_and_timeouts", exceptions)):
        write_table(name, rows)
    draw_figures(stages, records)
    write_report(stages, resources, pairs, tasks)
    print(f"{len(records)} matched runs, {len(tasks)} tasks, {len(flips)} regrade flips, "
          f"{sum(r['rerun'] for r in records)} replacements, {sum(r['final'] for r in records)} final passes.")


if __name__ == "__main__":
    main()
