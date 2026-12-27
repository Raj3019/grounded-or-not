"""Reproduce the evaluation table from hand-labelled, single-claim examples."""
import csv
from collections import Counter
from pathlib import Path

from checker import check


def report():
    with Path(__file__).with_name("cases.psv").open(encoding="utf8") as file:
        rows = list(csv.DictReader(file, delimiter="|"))
    counts = Counter()
    misses = []
    for case in rows:
        results = check(case["reference"], case["claim"])
        actual = results[0].verdict if len(results) == 1 else "split error"
        expected = case["expected"]
        counts[expected, actual] += 1
        if actual != expected:
            misses.append(f"| {case['topic']} | {case['claim']} | {expected} | {actual} |")
    labels = ["supported", "contradicted", "unsupported", "split error"]
    lines = [
        "# Evaluation", "",
        f"**{len(rows)-len(misses)} of {len(rows)} correct** on [hand-labelled cases](cases.psv).",
        "These examples guided development. They measure these specific rules, not accuracy on unseen answers.",
        "Each row tests one claim. The unit tests cover splitting and omissions separately.", "",
        "| Expected / predicted | Supported | Contradicted | Unsupported | Split error |",
        "|---|---:|---:|---:|---:|",
    ]
    for label in labels[:-1]:
        lines.append(f"| {label} | " + " | ".join(str(counts[label, a]) for a in labels) + " |")
    lines.extend(["", "## Errors", "", "| Topic | Claim | Expected | Actual |",
                  "|---|---|---|---|", *misses, "", "Reproduce with `python evaluate.py`.", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    print(report(), end="")
