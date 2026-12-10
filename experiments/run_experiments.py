
"""Полный цикл экспериментов по оценке гибридной нечёткой системы.

E1 - экспертная нечёткая система (без обучения)
E2 - ГА-настройка функций принадлежности (следствия нулевого порядка)
E3 - МНК-настройка линейных следствий (ФП экспертные)
E4 - предложенный метод: ГА (ФП) + МНК (следствия), гибридное обучение
E5 - контроль: случайный поиск с тем же бюджетом вычислений
E6 - классификатор типа дефекта (случайный лес) и сквозная оценка
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from defectdiag.fuzzy import HierarchicalFIS, DEFAULT_PARAMS, Z_INIT, N_RULES  # noqa: E402
from defectdiag.ga import GA, make_bounds  # noqa: E402
from defectdiag.labels import NEU_TO_ONTOLOGY  # noqa: E402
from defectdiag.rubric import BASE_WEIGHT  # noqa: E402

GRADES = ["годен", "условный брак", "брак"]
TH = (40.0, 60.0)
SEED = 7


def load():
    df = pd.read_csv(os.path.join(ROOT, "data", "cases.csv"))
    X = np.column_stack([df[["S", "K", "E", "N", "G"]].values,
                         df["class"].map(BASE_WEIGHT).values])
    return df, X, df["severity"].values


def grade_idx(r):
    r = np.asarray(r)
    return np.where(r < TH[0], 0, np.where(r < TH[1], 1, 2))


def stats(y, p, gi_true):
    gi = grade_idx(p)
    return {
        "MAE": round(float(np.abs(p - y).mean()), 3),
        "RMSE": round(float(np.sqrt(((p - y) ** 2).mean())), 3),
        "R2": round(float(1 - ((p - y) ** 2).sum() / ((y - y.mean()) ** 2).sum()), 3),
        "accuracy": round(float((gi == gi_true).mean()), 3),
        "F1_macro": round(float(f1_score(gi_true, gi, average="macro")), 3),
    }


def run_ga_lse(X_fit, y_fit, X_sub, y_sub, seed_genes, freeze, pop, gens, seed):
    def fitness(genes):
        f = HierarchicalFIS.from_genes(genes)
        f.fit_linear(X_sub, y_sub)
        p = f.infer(X_fit)
        acc = (grade_idx(p) == grade_idx(y_fit)).mean()
        return float(np.abs(p - y_fit).mean() + 5.0 * (1.0 - acc))

    ga = GA(fitness, make_bounds(), pop_size=pop, generations=gens, seed=seed, freeze=freeze)
    res = ga.run(seed_genes, verbose=True)
    return res, fitness


def main() -> None:
    t_start = time.time()
    df, X, y = load()
    idx = np.arange(len(df))
    tr, te = train_test_split(idx, test_size=0.3, random_state=SEED, stratify=df["grade"])
    Xtr, ytr, Xte, yte = X[tr], y[tr], X[te], y[te]
    gi_tr, gi_te = grade_idx(ytr), grade_idx(yte)
    rng = np.random.default_rng(0)
    sub = rng.choice(len(tr), 500, replace=False)

    seed_genes = np.concatenate([DEFAULT_PARAMS.reshape(-1), Z_INIT])
    mf_only = np.zeros(len(seed_genes), bool)
    mf_only[len(DEFAULT_PARAMS.reshape(-1)):] = True
    res = {"split": {"n_train": int(len(tr)), "n_test": int(len(te))},
           "grades": GRADES, "thresholds": TH}

    # ---------- E1 ----------
    fis = HierarchicalFIS()
    p = fis.infer(Xte)
    res["E1_expert"] = {"test": stats(yte, p, gi_te), "train": stats(ytr, fis.infer(Xtr), gi_tr)}
    print("E1 экспертная система:", res["E1_expert"]["test"])

    # ---------- E3 ----------
    fis3 = HierarchicalFIS()
    fis3.fit_linear(Xtr, ytr)
    p3 = fis3.infer(Xte)
    res["E3_lse"] = {"test": stats(yte, p3, gi_te), "train": stats(ytr, fis3.infer(Xtr), gi_tr)}
    print("E3 МНК (ФП экспертные):", res["E3_lse"]["test"])

    # ---------- E2: GA на нулевом порядке ----------
    def fit_zero(genes):
        f = HierarchicalFIS.from_genes(genes)
        p_ = f.infer(Xtr)
        acc = (grade_idx(p_) == gi_tr).mean()
        return float(np.abs(p_ - ytr).mean() + 15.0 * (1.0 - acc))

    print("\nE2 ГА, настройка ФП (следствия нулевого порядка)...")
    ga2 = GA(fit_zero, make_bounds(), pop_size=40, generations=40, seed=1, freeze=mf_only)
    r2 = ga2.run(seed_genes, verbose=True)
    f2 = HierarchicalFIS.from_genes(r2["best"])
    res["E2_ga_zeroth"] = {"test": stats(yte, f2.infer(Xte), gi_te),
                           "train": stats(ytr, f2.infer(Xtr), gi_tr),
                           "history": r2["history"].tolist(),
                           "params": f2.params.tolist()}

    # ---------- E4: GA + МНК (несколько запусков) ----------
    print("\nE4 гибридное обучение: ГА (ФП) + МНК (следствия)...")
    runs = []
    for s in (3, 4, 5):
        print(" запуск, seed=%d" % s)
        r4, _ = run_ga_lse(Xtr, ytr, X[tr][sub], ytr[sub], seed_genes, mf_only,
                           pop=40, gens=30, seed=s)
        f4 = HierarchicalFIS.from_genes(r4["best"])
        f4.fit_linear(Xtr, ytr)
        p4 = f4.infer(Xte)
        tr_m = stats(ytr, f4.infer(Xtr), gi_tr)
        runs.append({"seed": s, "test": stats(yte, p4, gi_te), "train": tr_m,
                     "history": r4["history"].tolist(), "J_train": round(float(r4["fitness"]), 3),
                     "params": f4.params.tolist(), "coef": f4.coef.tolist(),
                     "genes": r4["best"].tolist()})
    best = min(runs, key=lambda r: r["J_train"])
    maes = np.array([r["test"]["MAE"] for r in runs])
    accs = np.array([r["test"]["accuracy"] for r in runs])
    f4 = HierarchicalFIS(np.array(best["params"]))
    f4.coef = np.array(best["coef"])
    p4 = f4.infer(Xte)
    res["E4_ga_lse"] = {"test": stats(yte, p4, gi_te), "train": stats(ytr, f4.infer(Xtr), gi_tr),
                        "history": best["history"], "params": best["params"], "coef": best["coef"],
                        "genes": best["genes"], "seed": best["seed"],
                        "runs": [{k: r[k] for k in ("seed", "test", "train", "J_train")} for r in runs],
                        "mean_MAE": round(float(maes.mean()), 3), "std_MAE": round(float(maes.std()), 3),
                        "mean_acc": round(float(accs.mean()), 3), "std_acc": round(float(accs.std()), 3)}
    print("E4 (лучший по train):", res["E4_ga_lse"]["test"])
    print("   MAE по запускам: %.2f +- %.2f" % (maes.mean(), maes.std()))

    # ---------- E5: случайный поиск ----------
    budget = 40 * 30
    lo_b, hi_b, _ = make_bounds()
    best, best_f = None, np.inf
    hist = []
    for k in range(budget):
        span = 0.25 * (hi_b - lo_b)
        g = np.where(mf_only, seed_genes, np.clip(seed_genes + rng.uniform(-span, span), lo_b, hi_b))
        f = HierarchicalFIS.from_genes(g)
        f.fit_linear(X[tr][sub], ytr[sub])
        p_ = f.infer(Xtr)
        val = float(np.abs(p_ - ytr).mean() + 5.0 * (1.0 - (grade_idx(p_) == gi_tr).mean()))
        if val < best_f:
            best, best_f = g.copy(), val
        if k % 40 == 0:
            hist.append((k // 40, float(best_f), None))
    f5 = HierarchicalFIS.from_genes(best)
    f5.fit_linear(Xtr, ytr)
    p5 = f5.infer(Xte)
    res["E5_random"] = {"test": stats(yte, p5, gi_te), "train": stats(ytr, f5.infer(Xtr), gi_tr),
                        "history": hist, "budget": budget}
    print("E5 случайный поиск:", res["E5_random"]["test"])

    # ---------- E6: классификатор типа дефекта ----------
    clf = RandomForestClassifier(n_estimators=300, random_state=0, n_jobs=-1)
    clf.fit(Xtr[:, :5], df["class"].values[tr])
    pred_cls = clf.predict(Xte[:, :5])
    acc_cls = accuracy_score(df["class"].values[te], pred_cls)
    B_pred = np.array([BASE_WEIGHT[c] for c in pred_cls])
    Xte_e2e = np.column_stack([Xte[:, :5], B_pred])
    p_e2e = f4.infer(Xte_e2e)
    res["E6_classifier"] = {
        "accuracy": round(float(acc_cls), 3),
        "f1_macro": round(float(f1_score(df["class"].values[te], pred_cls, average="macro")), 3),
        "confusion": confusion_matrix(df["class"].values[te], pred_cls).tolist(),
        "classes": sorted(df["class"].unique().tolist()),
        "end_to_end": stats(yte, p_e2e, gi_te),
    }
    print("E6 классификатор: acc=%.3f, сквозная оценка:" % acc_cls, res["E6_classifier"]["end_to_end"])

    # ---------- данные для графиков ----------
    res["pred"] = {"y_test": yte.tolist(), "E1": p.tolist(), "E3": p3.tolist(),
                   "E4": p4.tolist(),
                   "grade_true": gi_te.tolist(), "grade_E4": grade_idx(p4).tolist(),
                   "grade_E1": grade_idx(p).tolist()}
    res["mf_expert"] = DEFAULT_PARAMS.tolist()
    res["elapsed_s"] = round(time.time() - t_start, 1)
    with open(os.path.join(ROOT, "results", "results.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print("\nготово за %.1f c" % res["elapsed_s"])


if __name__ == "__main__":
    main()