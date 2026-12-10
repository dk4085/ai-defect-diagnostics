
"""Короткие русские названия сущностей онтологии для интерфейса и отчёта."""
from __future__ import annotations

RU = {
    # дефекты
    "Crazing": "сетка трещин",
    "Inclusion": "включение",
    "Patch": "пятно",
    "PittedSurface": "рябизна",
    "RolledInScale": "вкатанная окалина",
    "Scratch": "царапина",
    # причины
    "TemperatureViolation": "нарушение температурного режима",
    "RollWear": "износ или дефект валка",
    "CoolantContamination": "загрязнение СОЖ",
    "PoorDescaling": "недостаточная очистка от окалины",
    "TensionViolation": "нарушение межклетевого натяжения",
    "BilletQuality": "низкое качество заготовки",
    # оборудование
    "RollingStand": "прокатная клеть",
    "Roll": "валок",
    "CoolantSystem": "система подачи СОЖ",
    "ReheatingFurnace": "печь повторного нагрева",
    # рекомендации
    "ReduceSpeed": "снизить скорость прокатки на 8-10 %",
    "ReplaceRoll": "проверить и заменить валок",
    "CleanCoolant": "очистить и заменить СОЖ",
    "ImproveDescaling": "усилить гидросбив окалины",
    "AdjustTemperature": "скорректировать температуру нагрева заготовки",
    "AdjustTension": "скорректировать межклетевое натяжение",
    "IsolateBatch": "отправить партию в изолятор, оформить акт о браке",
    "StrengthenControl": "усилить контроль партии (100 % визуальный контроль)",
    "AllowBatch": "допустить партию к отгрузке",
    # классы годности
    "Fit": "годен",
    "Conditional": "условный брак",
    "Reject": "брак",
}

# классы дефектов в порядке NEU-DET
DEFECT_CLASSES = ["Crazing", "Inclusion", "Patch", "PittedSurface", "RolledInScale", "Scratch"]
NEU_TO_ONTOLOGY = {
    "crazing": "Crazing", "inclusion": "Inclusion", "patches": "Patch",
    "pitted_surface": "PittedSurface", "rolled-in_scale": "RolledInScale",
    "scratches": "Scratch",
}


def ru(name: str) -> str:
    return RU.get(name, name)
