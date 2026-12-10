
"""Экспертная методика оценки риска дефекта (формализованная процедура ОТК).

Схема (двухступенчатая, как в практике отдела технического контроля):

1) нормирование признаков к шкале 0..1 и их взвешенная свёртка:
       fs = 0.30*S' + 0.20*K' + 0.20*E' + 0.10*N' + 0.20*G'
2) смешивание с базовой опасностью типа дефекта и приведение к 0..100:
       risk = 0.45*base[class] + 0.55*fs
       severity = 100 * clip((risk - 0.18) / 0.52, 0, 1) + N(0, 4)

base[class] - базовая опасность типа дефекта по ГОСТ 21014-88 и практике ОТК;
шум N(0, 4) моделирует расхождение решений разных экспертов.
"""
from __future__ import annotations

import numpy as np

BASE_WEIGHT = {
    "crazing": 0.78,          # сетка трещин
    "inclusion": 0.70,        # включения
    "patches": 0.58,          # пятна
    "pitted_surface": 0.64,   # рябизна (точечные углубления)
    "rolled-in_scale": 0.55,  # вкатанная окалина
    "scratches": 0.38,        # царапины
}

from .labels import NEU_TO_ONTOLOGY  # noqa: E402

# те же веса, но с именами классов онтологии
BASE_WEIGHT_ONT = {NEU_TO_ONTOLOGY[k]: v for k, v in BASE_WEIGHT.items()}

SCALES = {"S": 12.0, "K": 0.45, "E": 9.0, "N": 4.0, "G": 0.40}
WEIGHTS = {"S": 0.30, "K": 0.20, "E": 0.20, "N": 0.10, "G": 0.20}

RISK_LO, RISK_HI = 0.18, 0.70
GRADE_THRESHOLDS = (40.0, 60.0)
GRADES = ["годен", "условный брак", "брак"]


def normalize(ft: dict) -> dict:
    return {
        "S": float(np.clip(ft["S"] / SCALES["S"], 0, 1)),
        "K": float(np.clip(ft["K"] / SCALES["K"], 0, 1)),
        "E": float(np.clip((ft["E"] - 1.0) / SCALES["E"], 0, 1)),
        "N": float(np.clip(ft["N"] / SCALES["N"], 0, 1)),
        "G": float(np.clip(ft["G"] / SCALES["G"], 0, 1)),
    }


def feature_score(ft: dict) -> float:
    n = normalize(ft)
    return float(sum(WEIGHTS[k] * n[k] for k in WEIGHTS))


def risk_norm(defect_class: str, ft: dict) -> float:
    return 0.45 * BASE_WEIGHT[defect_class] + 0.55 * feature_score(ft)


def expert_severity(defect_class: str, ft: dict, rng: np.random.Generator,
                    sigma: float = 4.0) -> float:
    r = risk_norm(defect_class, ft)
    sev = 100.0 * np.clip((r - RISK_LO) / (RISK_HI - RISK_LO), 0.0, 1.0)
    sev = sev + rng.normal(0.0, sigma)
    return float(np.clip(sev, 0.0, 100.0))


def grade_of(sev: float) -> str:
    lo, hi = GRADE_THRESHOLDS
    if sev < lo:
        return "годен"
    if sev < hi:
        return "условный брак"
    return "брак"