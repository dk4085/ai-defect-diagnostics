
"""Построение набора кейсов: признаки из изображений + экспертная оценка риска."""
from __future__ import annotations

import os
import sys
import csv
import json

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from defectdiag.features import extract_features  # noqa: E402
from defectdiag.rubric import expert_severity, grade_of  # noqa: E402
from defectdiag.io import imread  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> None:
    rng = np.random.default_rng(42)
    raw = {r["file"]: r for r in json.load(open(os.path.join(ROOT, "data", "features_raw.json"), encoding="utf-8"))}
    rows = []
    with open(os.path.join(ROOT, "data", "meta.csv"), encoding="utf-8") as f:
        for rec in csv.DictReader(f):
            ft = {k: raw[rec["file"]][k] for k in ["S", "K", "E", "N", "G"]}
            sev = expert_severity(rec["class"], ft, rng)
            rows.append({"file": rec["file"], "class": rec["class"], **ft,
                         "severity": round(sev, 2), "grade": grade_of(sev)})
    out = os.path.join(ROOT, "data", "cases.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    import collections
    cnt = collections.Counter(r["grade"] for r in rows)
    print("cases:", len(rows))
    for g in ["годен", "условный брак", "брак"]:
        print("  %-14s %4d (%.0f%%)" % (g, cnt[g], 100 * cnt[g] / len(rows)))
    for c in sorted({r["class"] for r in rows}):
        sub = [r["severity"] for r in rows if r["class"] == c]
        print("%-16s sev mean=%5.1f sd=%4.1f" % (c, np.mean(sub), np.std(sub)))


if __name__ == "__main__":
    main()
