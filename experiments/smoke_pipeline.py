
"""Проверка сквозного конвейера на всех шести классах NEU-DET."""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from defectdiag.pipeline import Diagnostics  # noqa: E402

FILES = ["crazing/crazing_1.jpg", "inclusion/inclusion_1.jpg", "patches/patches_1.jpg",
         "pitted_surface/pitted_surface_1.jpg", "rolled-in_scale/rolled-in_scale_1.jpg",
         "scratches/scratches_1.jpg"]


def main() -> None:
    diag = Diagnostics(ROOT)
    for f in FILES:
        path = os.path.join(ROOT, "data", "images", f)
        if not os.path.exists(path):
            print("нет файла:", path)
            continue
        r = diag.analyze(path)
        print("%-36s -> %-20s риск=%5.1f  %-14s рекомендаций=%d" % (
            f, r["defect_ru"], r["risk"], r["grade_ru"], len(r["recommendations"])))
        assert r["causes"] and r["recommendations"] and r["grade_actions"]
    print("OK: конвейер работает для всех классов")


if __name__ == "__main__":
    main()
