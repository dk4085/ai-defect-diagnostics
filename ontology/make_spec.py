
"""Генерация спецификации онтологии диагностики дефектов (spec.json)."""
from __future__ import annotations

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "ontology", "spec.json")

CLASSES = [
    ("Defect", "Thing", "Дефект поверхности металлопроката"),
    ("Crazing", "Defect", "Сетка трещин (crazing): мелкая разветвлённая сеть трещин"),
    ("Inclusion", "Defect", "Включение (inclusion): инородные частицы в теле металла"),
    ("Patch", "Defect", "Пятно (patches): локальное изменение цвета и структуры"),
    ("PittedSurface", "Defect", "Рябизна (pitted surface): точечные углубления"),
    ("RolledInScale", "Defect", "Вкатанная окалина (rolled-in scale)"),
    ("Scratch", "Defect", "Царапина (scratches): линейный след механического воздействия"),

    ("Cause", "Thing", "Причина возникновения дефекта"),
    ("TemperatureViolation", "Cause", "Нарушение температурного режима прокатки"),
    ("RollWear", "Cause", "Износ или дефект бочки валка"),
    ("CoolantContamination", "Cause", "Загрязнение смазочно-охлаждающей жидкости"),
    ("PoorDescaling", "Cause", "Недостаточная очистка поверхности от окалины"),
    ("TensionViolation", "Cause", "Нарушение межклетевого натяжения"),
    ("BilletQuality", "Cause", "Низкое качество исходной заготовки"),

    ("Equipment", "Thing", "Оборудование прокатного стана"),
    ("RollingStand", "Equipment", "Прокатная клеть"),
    ("Roll", "Equipment", "Валок"),
    ("CoolantSystem", "Equipment", "Система подачи СОЖ"),
    ("ReheatingFurnace", "Equipment", "Печь повторного нагрева"),

    ("Recommendation", "Thing", "Рекомендуемое корректирующее действие"),
    ("ReduceSpeed", "Recommendation", "Снизить скорость прокатки на 8-10 %"),
    ("ReplaceRoll", "Recommendation", "Проверить и заменить валок"),
    ("CleanCoolant", "Recommendation", "Очистить и заменить СОЖ"),
    ("ImproveDescaling", "Recommendation", "Усилить гидросбив окалины"),
    ("AdjustTemperature", "Recommendation", "Скорректировать температуру нагрева заготовки"),
    ("AdjustTension", "Recommendation", "Скорректировать межклетевое натяжение"),
    ("IsolateBatch", "Recommendation", "Отправить партию в изолятор, оформить акт о браке"),
    ("StrengthenControl", "Recommendation", "Усилить контроль партии (100 % визуальный контроль)"),
    ("AllowBatch", "Recommendation", "Допустить партию к отгрузке"),

    ("Grade", "Thing", "Класс годности партии"),
    ("Fit", "Grade", "Годен"),
    ("Conditional", "Grade", "Условный брак"),
    ("Reject", "Grade", "Брак"),

    ("TestCase", "Thing", "Зафиксированный случай контроля поверхности"),
    ("Batch", "Thing", "Партия металлопроката"),
]

# дефект -> (причины, оборудование)
DEFECT_KNOWLEDGE = {
    "Crazing": (["TemperatureViolation", "TensionViolation"], "RollingStand"),
    "Inclusion": (["BilletQuality", "RollWear"], "RollingStand"),
    "Patch": (["CoolantContamination", "PoorDescaling"], "CoolantSystem"),
    "PittedSurface": (["PoorDescaling", "CoolantContamination"], "RollingStand"),
    "RolledInScale": (["PoorDescaling", "TemperatureViolation"], "ReheatingFurnace"),
    "Scratch": (["RollWear", "TensionViolation"], "Roll"),
}

# причина -> рекомендации
CAUSE_ACTIONS = {
    "TemperatureViolation": ["AdjustTemperature"],
    "RollWear": ["ReplaceRoll"],
    "CoolantContamination": ["CleanCoolant"],
    "PoorDescaling": ["ImproveDescaling"],
    "TensionViolation": ["AdjustTension"],
    "BilletQuality": ["StrengthenControl"],
}


def main() -> None:
    classes = [{"name": n, "parent": p, "comment": c} for n, p, c in CLASSES]

    obj = [
        {"name": "hasCause", "domain": "Defect", "range": "Cause",
         "comment": "дефект имеет причину возникновения"},
        {"name": "occursOn", "domain": "Defect", "range": "Equipment",
         "comment": "дефект возникает на оборудовании"},
        {"name": "mitigatedBy", "domain": "Cause", "range": "Recommendation",
         "comment": "причина устраняется действием"},
        {"name": "requiresAction", "domain": "Grade", "range": "Recommendation",
         "comment": "класс годности требует действия"},
        {"name": "hasGrade", "domain": "TestCase", "range": "Grade",
         "comment": "случай контроля отнесён к классу годности"},
        {"name": "affectsBatch", "domain": "TestCase", "range": "Batch",
         "comment": "случай контроля относится к партии"},
    ]
    dat = [
        {"name": "riskIndex", "domain": "TestCase", "range": "float",
         "comment": "индекс риска по нечёткой модели, 0..100"},
        {"name": "areaPercent", "domain": "TestCase", "range": "float",
         "comment": "относительная площадь дефекта, %"},
        {"name": "batchId", "domain": "Batch", "range": "string", "functional": True},
    ]

    axioms = []
    for d, (causes, equip) in DEFECT_KNOWLEDGE.items():
        for c in causes:
            axioms.append({"subject": d, "kind": "subClassOf",
                           "expression": f"hasCause some {c}"})
        axioms.append({"subject": d, "kind": "subClassOf",
                       "expression": f"occursOn some {equip}"})
    for c, acts in CAUSE_ACTIONS.items():
        for a in acts:
            axioms.append({"subject": c, "kind": "subClassOf",
                           "expression": f"mitigatedBy some {a}"})
    axioms += [
        {"subject": "Reject", "kind": "subClassOf",
         "expression": "requiresAction some IsolateBatch"},
        {"subject": "Conditional", "kind": "subClassOf",
         "expression": "requiresAction some StrengthenControl"},
        {"subject": "Fit", "kind": "subClassOf",
         "expression": "requiresAction some AllowBatch"},
        {"subject": "CriticalCase", "kind": "equivalentTo",
         "expression": "TestCase and hasGrade some Reject"},
        {"subject": "CorrectableCase", "kind": "equivalentTo",
         "expression": "TestCase and hasGrade some Conditional"},
    ]
    classes.append({"name": "CriticalCase", "parent": "Thing",
                    "comment": "Случай контроля с критическим риском (брак)"})
    classes.append({"name": "CorrectableCase", "parent": "Thing",
                    "comment": "Случай контроля с устранимым риском"})

    spec = {
        "iri": "http://www.semanticweb.org/dk/ai-course/2026/defect-diagnostics",
        "label": "Диагностика дефектов поверхности металлопроката",
        "language": "ru",
        "classes": classes,
        "objectProperties": obj,
        "dataProperties": dat,
        "classAxioms": axioms,
        "individuals": make_individuals(),
        "queries": [
            {"name": "Q1_брак", "expression": "TestCase and hasGrade some Reject",
             "ask": "individuals"},
            {"name": "Q2_дефекты_от_износа_валка", "expression": "Defect and hasCause some RollWear",
             "ask": "subclasses"},
            {"name": "Q3_условный_брак", "expression": "CorrectableCase", "ask": "individuals"},
        ],
    }

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
    print("spec written:", OUT, "classes:", len(classes), "axioms:", len(axioms))


def make_individuals() -> list:
    """Примеры зафиксированных случаев контроля (для запросов и вывода HermiT)."""
    cases = [
        ("Case_001", "Crazing", "Reject", 78.4, 0.9),
        ("Case_002", "Crazing", "Reject", 71.0, 0.6),
        ("Case_003", "Inclusion", "Reject", 66.2, 4.1),
        ("Case_004", "Scratch", "Reject", 62.5, 9.8),
        ("Case_005", "Patch", "Conditional", 54.0, 1.4),
        ("Case_006", "PittedSurface", "Conditional", 49.3, 2.0),
        ("Case_007", "RolledInScale", "Conditional", 44.1, 1.1),
        ("Case_008", "Scratch", "Conditional", 42.0, 5.2),
        ("Case_009", "RolledInScale", "Fit", 33.5, 0.7),
        ("Case_010", "Scratch", "Fit", 28.9, 3.1),
        ("Case_011", "PittedSurface", "Fit", 31.2, 1.6),
        ("Case_012", "Patch", "Fit", 36.8, 0.9),
    ]
    inds = [{"name": "Batch_42", "types": ["Batch"],
             "dataAssertions": [{"property": "batchId", "value": "B-2026-042"}]},
            {"name": "Grade_Fit", "types": ["Fit"]},
            {"name": "Grade_Conditional", "types": ["Conditional"]},
            {"name": "Grade_Reject", "types": ["Reject"]}]
    for name, d, g, risk, area in cases:
        inds.append({
            "name": name, "types": ["TestCase", d],
            "objectAssertions": [
                {"property": "hasGrade", "target": "Grade_" + g},
                {"property": "affectsBatch", "target": "Batch_42"},
            ],
            "dataAssertions": [
                {"property": "riskIndex", "value": risk},
                {"property": "areaPercent", "value": area},
            ],
        })
    return inds


if __name__ == "__main__":
    main()