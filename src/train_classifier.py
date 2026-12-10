
"""Обучение классификатора типа дефекта (случайный лес) на признаках NEU-DET."""
from __future__ import annotations

import os
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import cross_val_predict, StratifiedKFold

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))


def main() -> None:
    df = pd.read_csv(os.path.join(ROOT, "data", "cases.csv"))
    X = df[["S", "K", "E", "N", "G"]].values
    y = df["class"].values
    clf = RandomForestClassifier(n_estimators=400, random_state=0, n_jobs=-1)
    pred = cross_val_predict(clf, X, y, cv=StratifiedKFold(5, shuffle=True, random_state=0))
    print("5-fold accuracy: %.3f" % accuracy_score(y, pred))
    print(classification_report(y, pred, digits=3))
    clf.fit(X, y)
    os.makedirs(os.path.join(ROOT, "models"), exist_ok=True)
    out = os.path.join(ROOT, "models", "classifier.joblib")
    joblib.dump(clf, out)
    print("модель сохранена:", out)


if __name__ == "__main__":
    main()
