
"""Демонстрация сквозного заключения по изображению (командная строка)."""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from defectdiag.pipeline import Diagnostics  # noqa: E402


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        ROOT, "data", "images", "crazing", "crazing_1.jpg")
    diag = Diagnostics(ROOT)
    res = diag.analyze(path)
    print(diag.report(res))


if __name__ == "__main__":
    main()
