
"""Интерактивная демонстрация системы диагностики дефектов поверхности.

Запуск:  streamlit run app/streamlit_app.py
"""
from __future__ import annotations

import glob
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from defectdiag.labels import RU  # noqa: E402
from defectdiag.pipeline import Diagnostics  # noqa: E402
from defectdiag.fuzzy import DEFAULT_PARAMS, INPUT_LABELS, INPUT_VARS, OUT1_MF, trimf  # noqa: E402

st.set_page_config(page_title="Диагностика дефектов поверхности", layout="wide")


@st.cache_resource
def get_diag() -> Diagnostics:
    return Diagnostics(ROOT)


def gauge(risk: float, grade: str):
    fig, ax = plt.subplots(figsize=(4.6, 2.6), subplot_kw={"aspect": "equal"})
    theta = np.linspace(np.pi, 0, 200)
    for lo, hi, c in [(0, 40, "#9bbb59"), (40, 60, "#f79646"), (60, 100, "#c0504d")]:
        t = np.linspace(np.pi * (1 - lo / 100), np.pi * (1 - hi / 100), 40)
        ax.plot(np.cos(t), np.sin(t), lw=14, color=c, alpha=0.35, solid_capstyle="butt")
    t = np.pi * (1 - risk / 100)
    ax.annotate("", xy=(0.78 * np.cos(t), 0.78 * np.sin(t)), xytext=(0, 0),
                arrowprops=dict(arrowstyle="-|>", lw=2.5, color="#333333"))
    ax.text(0, -0.25, "%.1f" % risk, ha="center", fontsize=22, weight="bold")
    ax.text(0, -0.45, grade, ha="center", fontsize=11)
    ax.set_xlim(-1.15, 1.15)
    ax.set_ylim(-0.55, 1.1)
    ax.axis("off")
    return fig


def mf_figure(ft: dict, defect_class: str, params):
    from defectdiag.rubric import BASE_WEIGHT_ONT
    vals = [ft["S"], ft["K"], ft["E"], ft["N"], ft["G"], BASE_WEIGHT_ONT[defect_class]]
    fig, axes = plt.subplots(2, 3, figsize=(11, 4.6))
    for i, (name, lo, hi) in enumerate(INPUT_VARS):
        ax = axes[i // 3, i % 3]
        x = np.linspace(lo, hi, 400)
        for k, term in enumerate(["низкий", "средний", "высокий"]):
            ax.plot(x, trimf(x, params[i, k]), "--", lw=1.2, color="C%d" % k, alpha=0.75,
                    label=term if i == 0 else None)
        ax.axvline(vals[i], color="k", lw=1.6)
        if i == 0:
            ax.legend(fontsize=7, loc="upper right", framealpha=0.85)
        ax.set_title(INPUT_LABELS[name], fontsize=9)
        ax.set_ylim(-0.03, 1.05)
    fig.tight_layout()
    return fig


def u_figure(u1: float, u2: float):
    """Функции принадлежности промежуточных переменных u1, u2 (первый уровень каскада)."""
    fig, axes = plt.subplots(1, 2, figsize=(9, 2.7))
    for ax, val, title in [
        (axes[0], u1, "u₁ = F(S, E) — геометрическая опасность"),
        (axes[1], u2, "u₂ = F(K, G) — контрастно-текстурная опасность"),
    ]:
        x = np.linspace(0, 1, 400)
        for k, term in enumerate(["низкий", "средний", "высокий"]):
            ax.plot(x, trimf(x, OUT1_MF[k]), "--", lw=1.3, color="C%d" % k, alpha=0.8, label=term)
        ax.axvline(val, color="k", lw=1.6)
        ax.set_title("%s\nтекущее значение u = %.2f" % (title, val), fontsize=9)
        ax.set_ylim(-0.03, 1.05)
        ax.legend(fontsize=7, loc="upper right", framealpha=0.85)
    fig.tight_layout()
    return fig


def main() -> None:
    st.title("Система диагностики дефектов поверхности металлопроката")
    st.caption("Онтология + нечёткая логика (Мамдани/Сугено) + генетический алгоритм")

    diag = get_diag()

    with st.sidebar:
        st.header("Входные данные")
        mode = st.radio("Способ задания", ["Пример из набора NEU-DET", "Загрузить изображение"])
        path = None
        if mode == "Пример из набора NEU-DET":
            cls = st.selectbox("Класс дефекта", sorted(os.listdir(os.path.join(ROOT, "data", "images"))))
            files = sorted(glob.glob(os.path.join(ROOT, "data", "images", cls, "*.jpg")))
            idx = st.slider("Изображение", 1, len(files), 1)
            path = files[idx - 1]
        else:
            up = st.file_uploader("Изображение поверхности (jpg/png)", type=["jpg", "jpeg", "png"])
            if up is not None:
                path = os.path.join(ROOT, "results", "upload.png")
                open(path, "wb").write(up.getbuffer())
        auto = st.checkbox("Тип дефекта определять автоматически", value=True)

    if path is None:
        st.info("Выберите изображение слева, чтобы получить заключение.")
        return

    ft = diag.features_from_image(path)
    cls_pred, conf = diag.predict_class(ft)
    defect = cls_pred if auto else None
    pred_cls, conf = diag.predict_class(ft)
    result = diag.assess(ft, pred_cls if auto else st.session_state.get("manual", pred_cls))

    c1, c2 = st.columns([1, 1.35])
    with c1:
        st.image(path, caption="Входное изображение 200x200", width=280)
        st.metric("Тип дефекта", result["defect_ru"],
                  "уверенность %.0f %%" % (100 * conf), delta_color="off")
        st.caption("Признаки: S=%.2f %%, K=%.3f, E=%.2f, N=%.2f, G=%.3f" %
                   (ft["S"], ft["K"], ft["E"], ft["N"], ft["G"]))
        st.caption("u₁=%.2f (геометрия), u₂=%.2f (текстура)" % (result["u1"], result["u2"]))
    with c2:
        st.pyplot(gauge(result["risk"], result["grade_ru"]))

    st.subheader("Объяснение из онтологии")
    a, b = st.columns(2)
    with a:
        st.write("**Возможные причины**")
        for c in result["causes"]:
            st.write("- " + c["ru"])
        st.write("**Оборудование:** " + ", ".join(e["ru"] for e in result["equipment"]))
    with b:
        st.write("**Рекомендации**")
        for r in result["recommendations"]:
            st.write("- %s  _(%s)_" % (r["action_ru"], r["cause"]))
        st.write("**Действие по классу годности:** " + ", ".join(x["ru"] for x in result["grade_actions"]))

    st.subheader("Сработавшие правила нечёткой системы")
    rules = pd.DataFrame([{
        "правило": "u1=%s, u2=%s, N=%s, B=%s" % tuple(r["terms"]),
        "вес": r["weight"], "выход": r["z"]} for r in result["top_rules"]])
    st.dataframe(rules, use_container_width=True)

    st.subheader("Функции принадлежности и текущие значения")
    st.pyplot(mf_figure(ft, result["defect"], diag.fis.params))
    st.caption("Штриховые кривые — термы «низкий / средний / высокий» (после настройки ГА); "
               "чёрная вертикальная линия — текущее значение признака.")

    st.markdown("**Промежуточные переменные каскада** — u₁ = F(S, E) и u₂ = F(K, G) получаются "
                "на первом уровне, а затем снова фаззифицируются на этих трёх термах и входят "
                "в 81 правило второго уровня вместе с N и B:")
    st.pyplot(u_figure(result["u1"], result["u2"]))

    with st.expander("Результаты экспериментов"):
        try:
            res = json.load(open(os.path.join(ROOT, "results", "results.json"), encoding="utf-8"))
            rows = []
            for k, title in [("E1_expert", "E1 экспертная"), ("E2_ga_zeroth", "E2 только ГА"),
                             ("E3_lse", "E3 только МНК"), ("E4_ga_lse", "E4 ГА + МНК"),
                             ("E5_random", "E5 случайный поиск")]:
                t = res[k]["test"]
                rows.append({"вариант": title, "MAE": t["MAE"], "R²": t["R2"],
                             "accuracy": t["accuracy"], "F1": t["F1_macro"]})
            st.table(pd.DataFrame(rows))
            st.image(os.path.join(ROOT, "results", "figures", "fig_comparison.png"))
        except Exception as e:  # pragma: no cover
            st.warning("результаты не найдены: %s" % e)


if __name__ == "__main__":
    main()