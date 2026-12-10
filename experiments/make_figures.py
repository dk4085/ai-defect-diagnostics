
"""Построение всех рисунков для отчёта и презентации."""
from __future__ import annotations

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
FIG = os.path.join(ROOT, "results", "figures")

from defectdiag.fuzzy import INPUT_VARS, INPUT_LABELS, DEFAULT_PARAMS, trimf  # noqa: E402
from defectdiag.labels import RU  # noqa: E402

plt.rcParams.update({"font.size": 10, "figure.dpi": 130, "axes.grid": True,
                     "grid.alpha": 0.25, "axes.spines.top": False, "axes.spines.right": False})


def mf_plot(fis_params, save=os.path.join(FIG, "fig_mf.png")):
    fig, axes = plt.subplots(2, 3, figsize=(11, 6))
    for i, (name, lo, hi) in enumerate(INPUT_VARS):
        ax = axes[i // 3, i % 3]
        x = np.linspace(lo, hi, 400)
        for k in range(3):
            y0 = trimf(x, DEFAULT_PARAMS[i, k])
            y1 = trimf(x, fis_params[i, k])
            ax.plot(x, y0, "--", lw=1.2, color="C%d" % k, alpha=0.55,
                    label="эксперт" if i == 0 else None)
            ax.plot(x, y1, "-", lw=2.0, color="C%d" % k,
                    label="после ГА" if i == 0 else None)
        ax.set_title(INPUT_LABELS[name])
        ax.set_ylim(-0.03, 1.05)
    axes[0, 0].legend(fontsize=8, loc="upper right")
    fig.suptitle("Функции принадлежности: штриховая линия - экспертная настройка, сплошная - после ГА")
    fig.tight_layout()
    fig.savefig(save)
    plt.close(fig)
    print("saved", save)


def convergence(res, save=os.path.join(FIG, "fig_convergence.png")):
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    for ax, key, title in [(axes[0], "E2_ga_zeroth", "ГА: настройка ФП (следствия нулевого порядка)"),
                           (axes[1], "E4_ga_lse", "ГА + МНК: гибридное обучение")]:
        h = np.array(res[key]["history"])
        ax.plot(h[:, 0], h[:, 1], "-o", ms=2.5, label="лучшее значение")
        ax.plot(h[:, 0], h[:, 2], "-", lw=1.0, alpha=0.7, label="среднее по популяции")
        ax.set_xlabel("поколение")
        ax.set_ylabel("критерий J")
        ax.set_title(title, fontsize=9)
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(save)
    plt.close(fig)
    print("saved", save)


def scatter(res, save=os.path.join(FIG, "fig_scatter.png")):
    d = res["pred"]
    y = np.array(d["y_test"])
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
    for ax, key, title in [(axes[0], "E1", "E1: экспертная система"),
                           (axes[1], "E3", "E3: только МНК"),
                           (axes[2], "E4", "E4: ГА + МНК")]:
        p = np.array(d[key])
        ax.scatter(y, p, s=8, alpha=0.45, edgecolor="none")
        ax.plot([0, 100], [0, 100], "k--", lw=1)
        mae = np.abs(p - y).mean()
        ax.set_title("%s\nMAE=%.2f, R2=%.2f" % (title, mae, 1 - ((p - y) ** 2).sum() / ((y - y.mean()) ** 2).sum()),
                     fontsize=9)
        ax.set_xlabel("экспертная оценка риска")
    axes[0].set_ylabel("оценка системы")
    fig.tight_layout()
    fig.savefig(save)
    plt.close(fig)
    print("saved", save)


def confusion(res, save=os.path.join(FIG, "fig_confusion.png")):
    d = res["pred"]
    gt = np.array(d["grade_true"])
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8))
    for ax, key, title in [(axes[0], "grade_E1", "E1: экспертная система"),
                           (axes[1], "grade_E4", "E4: ГА + МНК")]:
        pr = np.array(d[key])
        cm = np.zeros((3, 3), int)
        for a, b in zip(gt, pr):
            cm[a, b] += 1
        im = ax.imshow(cm, cmap="Blues")
        for i in range(3):
            for j in range(3):
                ax.text(j, i, cm[i, j], ha="center", va="center",
                        color="white" if cm[i, j] > cm.max() / 2 else "black", fontsize=9)
        ax.set_xticks(range(3), ["годен", "усл. брак", "брак"], fontsize=8)
        ax.set_yticks(range(3), ["годен", "усл. брак", "брак"], fontsize=8)
        ax.set_xlabel("прогноз")
        ax.set_ylabel("эксперт")
        ax.set_title(title, fontsize=9)
        ax.grid(False)
    fig.tight_layout()
    fig.savefig(save)
    plt.close(fig)
    print("saved", save)


def comparison(res, save=os.path.join(FIG, "fig_comparison.png")):
    keys = [("E1_expert", "E1\nэкспертная"), ("E2_ga_zeroth", "E2\nтолько ГА"),
            ("E3_lse", "E3\nтолько МНК"), ("E4_ga_lse", "E4\nГА + МНК"),
            ("E5_random", "E5\nслучайный поиск")]
    mae = [res[k]["test"]["MAE"] for k, _ in keys]
    acc = [100 * res[k]["test"]["accuracy"] for k, _ in keys]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    axes[0].bar(range(len(keys)), mae, color=["#9aa5b1", "#7f9cc0", "#4f81bd", "#2e5f8a", "#c58a8a"])
    axes[0].set_xticks(range(len(keys)), [l for _, l in keys], fontsize=8)
    axes[0].set_ylabel("MAE индекса риска")
    axes[0].set_title("Ошибка оценки риска (тест)")
    for i, v in enumerate(mae):
        axes[0].text(i, v + 0.2, "%.2f" % v, ha="center", fontsize=8)
    axes[1].bar(range(len(keys)), acc, color=["#9aa5b1", "#7f9cc0", "#4f81bd", "#2e5f8a", "#c58a8a"])
    axes[1].set_xticks(range(len(keys)), [l for _, l in keys], fontsize=8)
    axes[1].set_ylabel("accuracy, %")
    axes[1].set_title("Точность класса годности (тест)")
    for i, v in enumerate(acc):
        axes[1].text(i, v + 0.6, "%.1f" % v, ha="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(save)
    plt.close(fig)
    print("saved", save)


def ontology_graph(save=os.path.join(FIG, "fig_ontology.png")):
    """Слоистая схема онтологии: класс-раздел и его подклассы в одной полосе."""
    from rdflib import Graph
    from rdflib.namespace import OWL, RDFS

    SHORT = {
        "Crazing": "сетка трещин", "Inclusion": "включение", "Patch": "пятно",
        "PittedSurface": "рябизна", "RolledInScale": "окалина", "Scratch": "царапина",
        "TemperatureViolation": "температурный\nрежим", "RollWear": "износ валка",
        "CoolantContamination": "загрязнение СОЖ", "PoorDescaling": "очистка от\nокалины",
        "TensionViolation": "натяжение", "BilletQuality": "качество\nзаготовки",
        "RollingStand": "клеть", "Roll": "валок", "CoolantSystem": "система СОЖ",
        "ReheatingFurnace": "печь нагрева",
        "ReduceSpeed": "снизить\nскорость", "ReplaceRoll": "заменить\nвалок",
        "CleanCoolant": "очистить\nСОЖ", "ImproveDescaling": "усилить\nсбив окалины",
        "AdjustTemperature": "температура\nнагрева", "AdjustTension": "натяжение",
        "IsolateBatch": "в изолятор", "StrengthenControl": "усилить\nконтроль",
        "AllowBatch": "допустить", "Fit": "годен", "Conditional": "условный\nбрак",
        "Reject": "брак",
    }
    g = Graph().parse(os.path.join(ROOT, "ontology", "defects.owl"), format="xml")
    children = {}
    for s, _, o in g.triples((None, RDFS.subClassOf, None)):
        sn, on = str(s).split("#")[-1], str(o).split("#")[-1]
        if "#" in str(s) and "#" in str(o):
            children.setdefault(on, []).append(sn)
    rows = [("Defect", "#4f81bd", 0.86), ("Cause", "#c0504d", 0.645),
            ("Equipment", "#8064a2", 0.45), ("Recommendation", "#9bbb59", 0.255),
            ("Grade", "#f79646", 0.05)]
    fig, ax = plt.subplots(figsize=(11.5, 6.8))
    for root, color, y in rows:
        kids = children.get(root, [])
        ax.text(0.002, y, root, fontsize=8.5, color="white", ha="left", va="center",
                bbox=dict(boxstyle="round,pad=0.3", fc=color, ec="none"))
        n = len(kids)
        xs = [0.115 + (0.875 * i / max(n - 1, 1)) for i in range(n)]
        ax.plot([0.05, max(xs)], [y, y], color=color, lw=1.4, alpha=0.8, solid_capstyle="butt")
        for x, k in zip(xs, kids):
            ax.plot([x, x], [y, y - 0.028], color=color, lw=1.0, alpha=0.8)
            ax.text(x, y - 0.042, SHORT.get(k, k), fontsize=7.2, ha="center", va="top")
    y_gap = 0.045
    ax.set_xlim(-0.01, 1.0)
    ax.set_ylim(-0.02, 0.95)
    ax.axis("off")
    ax.set_title("Онтология предметной области: разделы знаний и их классы", fontsize=11)
    fig.tight_layout()
    fig.savefig(save)
    plt.close(fig)
    print("saved", save)


def architecture(save=os.path.join(FIG, "fig_architecture.png")):
    fig, ax = plt.subplots(figsize=(11, 4.6))
    boxes = [
        (0.02, 0.62, 0.17, 0.24, "Изображение\n200x200", "#dfe7ef"),
        (0.23, 0.62, 0.19, 0.24, "Извлечение\nпризнаков\nS, K, E, N, G", "#dfe7ef"),
        (0.46, 0.62, 0.17, 0.24, "Классификатор\nтипа дефекта\n(случайный лес)", "#cfe0f0"),
        (0.23, 0.20, 0.19, 0.26, "Нечёткая система\nМамдани/Сугено\n99 правил", "#f2d9b0"),
        (0.02, 0.20, 0.17, 0.26, "ГА: настройка ФП\nМНК: следствия", "#f2d9b0"),
        (0.46, 0.20, 0.17, 0.26, "Онтология\nOWL + SPARQL\n(HermiT)", "#d9ead3"),
        (0.70, 0.30, 0.27, 0.46, "Результат:\nиндекс риска, класс годности,\nпричины, рекомендации,\nдействия по партии", "#e8e8e8"),
    ]
    for x, y, w, h, t, c in boxes:
        ax.add_patch(plt.Rectangle((x, y), w, h, facecolor=c, edgecolor="#555555", lw=1.2))
        ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=8.5)
    arrows = [((0.19, 0.74), (0.23, 0.74)), ((0.42, 0.74), (0.46, 0.74)),
              ((0.545, 0.62), (0.33, 0.46)), ((0.21, 0.33), (0.23, 0.33)),
              ((0.42, 0.33), (0.46, 0.33)), ((0.315, 0.20), (0.75, 0.30)),
              ((0.545, 0.33), (0.70, 0.42))]
    for (x1, y1), (x2, y2) in arrows:
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="->", lw=1.3, color="#333333"))
    ax.set_xlim(0, 1)
    ax.set_ylim(0.1, 0.95)
    ax.axis("off")
    ax.set_title("Архитектура системы поддержки принятия решений", fontsize=11)
    fig.tight_layout()
    fig.savefig(save)
    plt.close(fig)
    print("saved", save)


def main() -> None:
    res = json.load(open(os.path.join(ROOT, "results", "results.json"), encoding="utf-8"))
    mf_plot(np.array(res["E4_ga_lse"]["params"]))
    convergence(res)
    scatter(res)
    confusion(res)
    comparison(res)
    ontology_graph()
    architecture()
    print("все рисунки готовы")


if __name__ == "__main__":
    main()