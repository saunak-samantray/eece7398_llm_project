"""Prepare blind packets, reveal the coordinator key, or summarize two independent ratings."""
import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FINAL = ROOT / "dataset-build/stage5-eval/trial1-complete-2026-12-01.json"
RELEASE = ROOT / "dataset-release"
LABELS = ("correct", "partial", "incorrect")
COLUMNS = ("packet", "item_id", "known_injection", "failing_specs", "suspected", "stated_category",
           "explanation", "intended_edit", "rating", "rationale")


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def sample():
    data = FINAL.read_bytes()
    if hashlib.sha256(data).hexdigest() != "8af00d78e11f0b8530c1699fdaad4c5ffe2ec5a440272d10fbf76dacaa6a82bc":
        raise ValueError("Trial 1 source digest differs from the reviewed release.")
    records = json.loads(data)["rows"]
    catalog = {(r["circuit"], r["name"]): r for r in json.loads((RELEASE / "dataset.json").read_bytes())["instances"]}
    items, key = {}, []
    for group in "ABC":
        eligible = [r for r in records if r["condition"] == group and r["diagnosis_records"]
                    and r["diagnosis_records"][0]["explanation"].strip()]
        def rank(r):
            return digest("|".join(("jingshu-qa-v1", r["circuit"], r["instance"], group)))
        for r in sorted(eligible, key=rank)[:10]:
            cid, task = r["circuit"], r["instance"]
            item = "D-" + digest("blind|" + rank(r))[:10].upper()
            if item in items:
                raise ValueError("Duplicate item ID")
            fault = catalog[cid, task]
            patch = json.loads((RELEASE / "circuits" / cid / "faults" / task / "patch.json").read_bytes())
            changes = [f"Healthy: {p['old_line'].strip()} | Injected: {p['new_line'].strip()}"
                       for p in patch.get("parts", [patch])]
            d = r["diagnosis_records"][0]
            items[item] = dict(item_id=item, known_injection=" || ".join(changes),
                               failing_specs=", ".join(fault["failing_specs"]),
                               suspected=", ".join(d["suspected"]), stated_category=d["category"],
                               explanation=d["explanation"], intended_edit=d["intended_edit"])
            key.append((item, cid, task, group, 1))
    if len(items) != 30:
        raise ValueError("Unexpected sample coverage")
    return items, key


def prepare(folder, items):
    folder.mkdir(parents=True, exist_ok=False)
    for packet in ("R1", "R2"):
        order = sorted(items, key=lambda i: digest(packet + "|" + i))
        with (folder / (packet + ".csv")).open("x", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
            writer.writeheader()
            for index in order:
                writer.writerow(dict(packet=packet, **items[index], rating="", rationale=""))


def read_ratings(path, packet, items):
    ratings = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != list(COLUMNS):
            raise ValueError(f"{packet}: unexpected columns")
        for row in reader:
            item = row["item_id"]
            if item not in items or item in ratings or row["packet"] != packet:
                raise ValueError(f"{packet}: unknown/duplicate ID or wrong packet")
            if None in row or None in row.values() or any(row[k] != v for k, v in items[item].items()):
                raise ValueError(f"{packet} {item}: item text or row shape changed")
            value = row["rating"].strip().lower()
            if value not in (*LABELS, "", "unratable"):
                raise ValueError(f"{packet} {item}: invalid rating")
            if value and not row["rationale"].strip():
                raise ValueError(f"{packet} {item}: missing rationale")
            ratings[item] = value
    if set(ratings) != set(items):
        raise ValueError(f"{packet}: missing item rows; leave unscored cells blank")
    return ratings


def agreement(matrix):
    n = sum(sum(row) for row in matrix)
    if not n:
        return None, None, None
    sums1 = list(map(sum, matrix))
    sums2 = list(map(sum, zip(*matrix)))
    diagonal = sum(row[i] for i, row in enumerate(matrix))
    marginal_product = sum(a*b for a, b in zip(sums1, sums2))
    denom = n*n - marginal_product
    kappa = (diagonal*n - marginal_product) / denom if denom else None
    return diagonal/n, marginal_product/(n*n), kappa


def score(items, first, second):
    ratings = [read_ratings(path, packet, items) for path, packet in ((first, "R1"), (second, "R2"))]
    matrix = [[0 for _ in LABELS] for _ in LABELS]
    omitted = []
    for item in sorted(items):
        a, b = (r[item] for r in ratings)
        if a not in LABELS or b not in LABELS:
            omitted.append(dict(item_id=item, R1=a or "pending", R2=b or "pending"))
        else:
            matrix[LABELS.index(a)][LABELS.index(b)] += 1
    observed, expected, k = agreement(matrix)
    reason = "no paired ratings" if observed is None else "expected agreement equals one" if k is None else None
    return dict(assigned=len(items), paired=len(items)-len(omitted), excluded=omitted,
                rater_counts=[dict(Counter(v or "pending" for v in r.values())) for r in ratings],
                category_order=LABELS, matrix_R1_rows_R2_columns=matrix, observed_agreement=observed,
                expected_agreement=expected, unweighted_cohens_kappa=k, undefined_reason=reason)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("prepare").add_argument("new_directory", type=Path)
    sub.add_parser("key")
    scorer = sub.add_parser("score")
    scorer.add_argument("r1", type=Path)
    scorer.add_argument("r2", type=Path)
    args = parser.parse_args()
    items, key = sample()
    if args.command == "prepare":
        prepare(args.new_directory, items)
    elif args.command == "key":
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("item_id", "circuit", "instance", "condition", "diagnosis_number"))
        writer.writerows(sorted(key))
    else:
        print(json.dumps(score(items, args.r1, args.r2), indent=2))


if __name__ == "__main__":
    main()
