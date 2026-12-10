
"""Чтение/запись изображений с поддержкой Unicode-путей (Windows)."""
from __future__ import annotations

import cv2
import numpy as np


def imread(path: str, flags: int = cv2.IMREAD_GRAYSCALE) -> np.ndarray | None:
    data = np.fromfile(path, dtype=np.uint8)
    if data.size == 0:
        return None
    return cv2.imdecode(data, flags)


def imwrite(path: str, img: np.ndarray) -> bool:
    ext = "." + path.rsplit(".", 1)[-1].lower()
    ok, buf = cv2.imencode(ext, img)
    if ok:
        buf.tofile(path)
    return bool(ok)
