
"""Сквозной конвейер диагностики: изображение -> признаки -> тип -> риск -> объяснение."""
from __future__ import annotations

import json
import os

import cv2
import joblib
import numpy as np

from .fuzzy import HierarchicalFIS, DEFAULT_PARAMS, Z_INIT
from .io import imread
from .labels import NEU_TO_ONTOLOGY, ru
from .ontology import load as load_kb
from .rubric import BASE_WEIGHT_ONT, grade_of
from .features import extract_features


class Diagnostics:
    def __init__(self, root: str):
        self.root = root
        self.kb = load_kb(root)
        clf_path = os.path.join(root, "models", "classifier.joblib")
        self.clf = joblib.load(clf_path) if os.path.exists(clf_path) else None
        self.fis = HierarchicalFIS()
        try:
            res = json.load(open(os.path.join(root, "results", "results.json"), encoding="utf-8"))
            if "E4_ga_lse" in res:
                self.fis = HierarchicalFIS(np.array(res["E4_ga_lse"]["params"]))
                self.fis.coef = np.array(res["E4_ga_lse"]["coef"])
                self.metrics = res.get("E4_ga_lse", {}).get("test")
        except Exception:
            self.metrics = None

    # ---------- признаки и тип дефекта ----------
    def features_from_image(self, path: str) -> dict:
        img = imread(path)
        if img is None:
            raise FileNotFoundError(path)
        return extract_features(img)

    def predict_class(self, ft: dict) -> tuple:
        x = np.array([[ft["S"], ft["K"], ft["E"], ft["N"], ft["G"]]])
        if self.clf is None:
            return None, 0.0
        proba = self.clf.predict_proba(x)[0]
        i = int(np.argmax(proba))
        name = self.clf.classes_[i]
        return NEU_TO_ONTOLOGY[name], float(proba[i])

    # ---------- оценка риска и объяснение ----------
    def assess(self, ft: dict, defect_class: str) -> dict:
        X = np.array([[ft["S"], ft["K"], ft["E"], ft["N"], ft["G"],
                       BASE_WEIGHT_ONT[defect_class]]])
        ex = self.fis.explain(X[0])
        risk = float(ex["R"])
        expl = self.kb.explain(defect_class, risk)
        return {
            "features": {k: round(float(v), 4) for k, v in ft.items()},
            "defect": defect_class,
            "defect_ru": ru(defect_class),
            "risk": round(risk, 1),
            "grade": expl["grade"],
            "grade_ru": expl["grade_ru"],
            "u1": round(float(ex["u1"]), 3),
            "u2": round(float(ex["u2"]), 3),
            "mu": {k: np.round(ex["mu"][i], 3).tolist()
                   for i, k in enumerate(["S", "K", "E", "N", "G", "B"])},
            "top_rules": [{"terms": r["terms"], "weight": round(r["w"], 3),
                           "z": round(float(self._rule_out(r["idx"])), 1)}
                          for r in ex["top_rules"]],
            "causes": expl["causes"],
            "recommendations": expl["recommendations"],
            "grade_actions": expl["grade_actions"],
            "equipment": expl["equipment"],
        }

    def _rule_out(self, idx: tuple) -> float:
        if self.fis.coef is None:
            return float(self.fis.consequents[int(np.ravel_multi_index(idx, (3, 3, 3, 3)))])
        return float(self.fis.coef[int(np.ravel_multi_index(idx, (3, 3, 3, 3)))][0])

    def analyze(self, image_path: str, defect_class: str | None = None) -> dict:
        ft = self.features_from_image(image_path)
        confidence = 1.0
        if defect_class is None:
            defect_class, confidence = self.predict_class(ft)
        out = self.assess(ft, defect_class)
        out["classifier_confidence"] = round(confidence, 3)
        out["image"] = image_path
        return out

    def report(self, diag: dict) -> str:
        L = []
        L.append("ДИАГНОСТИКА ДЕФЕКТА ПОВЕРХНОСТИ")
        L.append("=" * 46)
        L.append("Тип дефекта: %s (уверенность %.0f %%)" % (diag["defect_ru"], 100 * diag["classifier_confidence"]))
        L.append("Признаки: S=%.2f %%  K=%.3f  E=%.2f  N=%.2f  G=%.3f" % (
            diag["features"]["S"], diag["features"]["K"], diag["features"]["E"],
            diag["features"]["N"], diag["features"]["G"]))
        L.append("Индекс риска: %.1f / 100  ->  %s" % (diag["risk"], diag["grade_ru"].upper()))
        L.append("Промежуточные оценки: u1=%.2f (геометрия), u2=%.2f (текстура)" % (diag["u1"], diag["u2"]))
        L.append("")
        L.append("Причины:")
        for c in diag["causes"]:
            L.append("  - " + c["ru"])
        L.append("Рекомендации:")
        for r in diag["recommendations"]:
            L.append("  - %s  (причина: %s)" % (r["action_ru"], r["cause"]))
        L.append("Действие по классу годности: %s" % ", ".join(a["ru"] for a in diag["grade_actions"]))
        L.append("Затронутое оборудование: %s" % ", ".join(e["ru"] for e in diag["equipment"]))
        return "\n".join(L)