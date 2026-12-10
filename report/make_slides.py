
# -*- coding: utf-8 -*-
"""Сборка презентации к защите (PPTX, 16:9)."""
from __future__ import annotations

import json
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "results", "figures")
OUT = os.path.join(ROOT, "report", "Презентация_ИИ_ДэнКунь.pptx")
RES = json.load(open(os.path.join(ROOT, "results", "results.json"), encoding="utf-8"))
E1, E2, E3 = RES["E1_expert"]["test"], RES["E2_ga_zeroth"]["test"], RES["E3_lse"]["test"]
E4, E5 = RES["E4_ga_lse"]["test"], RES["E5_random"]["test"]

DARK = RGBColor(0x1F, 0x38, 0x64)
ACCENT = RGBColor(0xC0, 0x50, 0x4D)
GREY = RGBColor(0x40, 0x40, 0x40)
LIGHT = RGBColor(0xEA, 0xF0, 0xF7)


def bullets(slide, items, left, top, width, height, size=16):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(6)
        r = p.add_run()
        r.text = "• " + item
        r.font.size = Pt(size)
        r.font.color.rgb = GREY
        r.font.name = "Calibri"


def title(slide, text, sub=None):
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.333), Inches(0.14))
    bar.fill.solid()
    bar.fill.fore_color.rgb = DARK
    bar.line.fill.background()
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.35), Inches(12.1), Inches(0.9))
    p = tb.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = text
    r.font.size = Pt(30)
    r.font.bold = True
    r.font.color.rgb = DARK
    r.font.name = "Calibri"
    if sub:
        tb2 = slide.shapes.add_textbox(Inches(0.6), Inches(1.15), Inches(12.1), Inches(0.5))
        p2 = tb2.text_frame.paragraphs[0]
        r2 = p2.add_run()
        r2.text = sub
        r2.font.size = Pt(16)
        r2.font.italic = True
        r2.font.color.rgb = GREY


def add_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def main() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # 1 титул
    s = add_slide(prs)
    bg = s.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = LIGHT
    bg.line.fill.background()
    tb = s.shapes.add_textbox(Inches(0.9), Inches(1.7), Inches(11.5), Inches(2.6))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "Гибридная интеллектуальная система диагностики дефектов поверхности металлопроката"
    r.font.size = Pt(34)
    r.font.bold = True
    r.font.color.rgb = DARK
    p2 = tf.add_paragraph()
    r2 = p2.add_run()
    r2.text = "онтология + нечёткая логика + генетическая оптимизация"
    r2.font.size = Pt(20)
    r2.font.color.rgb = ACCENT
    tb2 = s.shapes.add_textbox(Inches(0.9), Inches(5.2), Inches(11.5), Inches(1.4))
    for i, line in enumerate(["Курсовой проект по дисциплине «Искусственный интеллект»",
                              "Выполнил: Дэн Кунь, группа 30701", "Москва, 2026"]):
        p = tb2.text_frame.paragraphs[0] if i == 0 else tb2.text_frame.add_paragraph()
        r = p.add_run()
        r.text = line
        r.font.size = Pt(16)
        r.font.color.rgb = GREY

    # 2 проблема
    s = add_slide(prs)
    title(s, "Проблема", "визуальный контроль качества проката")
    bullets(s, ["Дефекты поверхности (трещины, включения, пятна, рябизна, окалина, царапины) "
                "приводят к отбраковке партий и рекламациям",
                "Контролёр ОТК работает субъективно и медленно",
                "Системы машинного зрения дают класс дефекта, но не объясняют решение",
                "Технологу нужны ответы: насколько опасно, почему возникло, что делать с оборудованием"],
            0.8, 1.8, 11.8, 4.0, 18)

    # 3 цель и задачи
    s = add_slide(prs)
    title(s, "Цель и задачи")
    bullets(s, ["Цель: система поддержки принятия решений, объединяющая знания предметной области, "
                "количественную оценку риска и автоматическую настройку по данным",
                "Задачи:",
                "   – онтология «дефект — причина — оборудование — рекомендация»",
                "   – каскадная нечёткая система (99 правил) оценки индекса риска",
                "   – генетическая настройка функций принадлежности",
                "   – МНК-оценка коэффициентов следствий (гибридное обучение)",
                "   – эксперименты на наборе NEU-DET и сквозное демонстрационное приложение"],
            0.8, 1.8, 11.8, 4.6, 17)

    # 4 почему три технологии
    s = add_slide(prs)
    title(s, "Роли технологий", "каждая решает свою часть задачи")
    rows = [("Онтология (OWL 2 DL, HermiT)", "хранение и объяснение знаний, проверка непротиворечивости"),
            ("Нечёткая логика (Мамдани + Сугено)", "оценка риска в условиях неопределённости"),
            ("Генетический алгоритм", "настройка функций принадлежности по данным"),
            ("МНК (гибридное обучение, как в ANFIS)", "коэффициенты линейных следствий правил")]
    table = s.shapes.add_table(len(rows) + 1, 2, Inches(0.8), Inches(1.9), Inches(11.7), Inches(3.4)).table
    table.columns[0].width = Inches(4.6)
    table.columns[1].width = Inches(7.1)
    for j, txt in enumerate(["Технология", "Что делает в системе"]):
        c = table.cell(0, j)
        c.text = txt
        c.text_frame.paragraphs[0].runs[0].font.bold = True
        c.text_frame.paragraphs[0].runs[0].font.size = Pt(15)
    for i, (a, b) in enumerate(rows, 1):
        table.cell(i, 0).text = a
        table.cell(i, 1).text = b
        for j in range(2):
            for p in table.cell(i, j).text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(14)

    # 5 архитектура
    s = add_slide(prs)
    title(s, "Архитектура")
    s.shapes.add_picture(os.path.join(FIG, "fig_architecture.png"), Inches(0.55), Inches(1.6), width=Inches(12.2))

    # 6 онтология
    s = add_slide(prs)
    title(s, "Онтология знаний", "37 классов · 6 объектных свойств · 16 индивидов · 262 аксиомы")
    s.shapes.add_picture(os.path.join(FIG, "fig_ontology.png"), Inches(0.5), Inches(1.75), height=Inches(4.6))
    bullets(s, ["HermiT: модель непротиворечива",
                "после вывода 324 аксиомы",
                "вывод класса CriticalCase",
                "объяснение через SPARQL"],
            9.9, 1.9, 3.1, 3.0, 13)

    # 7 нечёткая система
    s = add_slide(prs)
    title(s, "Нечёткая система", "каскад Мамдани → Сугено, 9 + 9 + 81 правило")
    s.shapes.add_picture(os.path.join(FIG, "fig_mf.png"), Inches(0.6), Inches(1.7), width=Inches(8.2))
    bullets(s, ["входы: S, K, E, N, G, B",
                "u1 = f(S, E), u2 = f(K, G)",
                "R = f(u1, u2, N, B)",
                "дефаззификация: центр тяжести",
                "инференс < 10 мс на кадр"],
            9.1, 1.9, 3.9, 3.4, 14)

    # 8 ГА + МНК
    s = add_slide(prs)
    title(s, "Обучение модели", "гибридное обучение: ГА + МНК")
    s.shapes.add_picture(os.path.join(FIG, "fig_convergence.png"), Inches(0.5), Inches(1.7), width=Inches(8.6))
    bullets(s, ["хромосома: 54 гена (6×3×3)",
                "турнирный отбор, BLX-α, гауссова мутация",
                "J = MAE + 5·(1 − accuracy)",
                "МНК: 405 коэффициентов следствий",
                "регуляризация λ = 10⁻⁴"],
            9.4, 1.9, 3.6, 3.6, 14)

    # 9 данные
    s = add_slide(prs)
    title(s, "Данные", "NEU-DET: 1440 изображений, 6 классов по 240")
    s.shapes.add_picture(os.path.join(FIG, "dataset_samples.png"), Inches(0.6), Inches(1.75), width=Inches(12.1))
    bullets(s, ["1008 обучающих / 432 тестовых",
                "классы годности: 25 / 47 / 29 %"], 0.8, 5.9, 11.8, 1.0, 15)

    # интерфейс
    s = add_slide(prs)
    title(s, "Интерфейс системы", "Streamlit, работа в браузере")
    s.shapes.add_picture(os.path.join(FIG, "fig_ui.png"), Inches(0.45), Inches(1.55), height=Inches(5.5))
    bullets(s, ["выбор кейса из набора или загрузка своего изображения",
                "индекс риска на стрелочном индикаторе",
                "объяснение: причины, оборудование, рекомендации",
                "сработавшие правила с весами",
                "функции принадлежности с текущими значениями"],
            8.6, 1.9, 4.3, 3.6, 15)

    # 10 результаты
    s = add_slide(prs)
    title(s, "Результаты", "тестовая выборка, 432 изображения")
    s.shapes.add_picture(os.path.join(FIG, "fig_comparison.png"), Inches(0.5), Inches(1.6), width=Inches(8.3))
    rows = [["вариант", "MAE", "acc"],
            ["E1 экспертная", "13,18", "47,7 %"],
            ["E2 только ГА", "6,23", "69,7 %"],
            ["E3 только МНК", "4,68", "77,5 %"],
            ["E4 ГА + МНК", "4,00", "80,3 %"],
            ["E5 случайный", "4,60", "76,2 %"]]
    t = s.shapes.add_table(len(rows), 3, Inches(9.1), Inches(1.7), Inches(3.9), Inches(2.9)).table
    t.columns[0].width = Inches(1.75)
    t.columns[1].width = Inches(1.0)
    t.columns[2].width = Inches(1.15)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            t.cell(i, j).text = v
            for p in t.cell(i, j).text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(12)
                    r.font.bold = i == 0 or (i == 4)
    bullets(s, ["E4 лучше E5 на 13 % при равном бюджете",
                "среднее по 3 запускам: 4,31 ± 0,28"], 9.1, 4.9, 3.8, 1.4, 12)

    # 11 ограничения
    s = add_slide(prs)
    title(s, "Обсуждение и ограничения")
    bullets(s, ["Главный источник ошибки экспертной системы — субъективные функции принадлежности: "
                "ГА снижает MAE на 53 %",
                "МНК даёт гладкость и точность, ГА — устойчивость и интерпретируемую настройку",
                "Сквозной конвейер (тип дефекта по случайному лесу, 85,9 %) даёт MAE 5,40 и 74,5 %",
                "Ограничения: целевая переменная — формализованная методика ОТК; нет технологических "
                "параметров прокатки; однократное разбиение выборки"],
            0.8, 1.7, 11.8, 4.6, 17)

    # 12 выводы
    s = add_slide(prs)
    title(s, "Выводы")
    bullets(s, ["Построена и проверена онтология предметной области (HermiT: непротиворечива)",
                "Разработана каскадная нечёткая система (99 правил), работающая < 10 мс на кадр",
                "Реализовано гибридное обучение: ГА (54 параметра) + МНК (405 коэффициентов)",
                "Точность класса годности повышена с 47,7 % до 80,3 %, MAE — с 13,18 до 4,00",
                "Система объясняет решение: причины, оборудование, рекомендации, действие по партии",
                "Развитие: технологические параметры, кросс-валидация по партиям, интеграция с CNN"],
            0.8, 1.7, 11.8, 4.8, 17)

    # 13 финал
    s = add_slide(prs)
    tb = s.shapes.add_textbox(Inches(1.0), Inches(2.8), Inches(11.3), Inches(1.6))
    p = tb.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "Спасибо за внимание!"
    r.font.size = Pt(40)
    r.font.bold = True
    r.font.color.rgb = DARK

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()