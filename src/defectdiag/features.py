
"""Извлечение признаков дефектов из изображений NEU-DET.

Признаки (все интерпретируемы):
  S - относительная площадь дефектной области, %
  K - контраст дефект/фон (средний |остаток| по маске)
  E - вытянутость (по главным осям компонент)
  N - плотность дефектных областей на 10^4 пикселей
  G - средняя величина градиента (шероховатость текстуры)
"""
from __future__ import annotations

import cv2
import numpy as np


def _elongation(points: np.ndarray) -> float:
    if len(points) < 5:
        return 1.0
    pts = points.astype(np.float64)
    pts -= pts.mean(axis=0)
    cov = np.cov(pts.T)
    ev = np.linalg.eigvalsh(cov)
    ev = np.sort(np.maximum(ev, 1e-6))
    return float(np.sqrt(ev[1] / ev[0]))


def extract_features(gray: np.ndarray) -> dict:
    if gray.ndim == 3:
        gray = cv2.cvtColor(gray, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    I = gray.astype(np.float32) / 255.0
    bg = cv2.GaussianBlur(I, (0, 0), sigmaX=25)
    R = I - bg
    sigma = 1.4826 * float(np.median(np.abs(R - np.median(R))))
    thr = max(2.5 * sigma, 0.018)
    mask = (np.abs(R) > thr).astype(np.uint8)
    k = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)

    area = int(mask.sum())
    S = 100.0 * area / (h * w)
    K = float(np.abs(R)[mask.astype(bool)].mean()) if area else 0.0

    n_lab, lab, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    comps = [i for i in range(1, n_lab) if stats[i, cv2.CC_STAT_AREA] >= 30]
    N = len(comps) * 1e4 / (h * w)
    el = []
    for i in comps:
        ys, xs = np.nonzero(lab == i)
        el.append((_elongation(np.column_stack([xs, ys])), stats[i, cv2.CC_STAT_AREA]))
    if el:
        el.sort(key=lambda t: t[1], reverse=True)
        top = el[:3]
        wsum = sum(a for _, a in top)
        E = float(sum(e * a for e, a in top) / wsum)
    else:
        E = 1.0

    gx = cv2.Sobel(I, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(I, cv2.CV_32F, 0, 1, ksize=3)
    G = float(np.sqrt(gx * gx + gy * gy).mean())

    return {
        "S": round(S, 4),
        "K": round(K, 4),
        "E": round(min(E, 25.0), 4),
        "N": round(N, 4),
        "G": round(G, 4),
    }
