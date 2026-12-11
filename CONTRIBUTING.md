# Contributing

Спасибо, что хотите помочь. Репозиторий содержит **только код проекта**: данные, модель, онтологию,
эксперименты и документацию. Отчёты, презентации и прочие документы сдаются отдельно и в репозиторий
не попадают (`report/`, `*.docx`, `*.pptx`, `*.pdf` — в `.gitignore`).

## Окружение

```bash
git clone https://github.com/dk4085/ai-defect-diagnostics.git
cd ai-defect-diagnostics
python -m venv .venv && .venv/Scripts/activate    # Windows
pip install -r requirements.txt
python experiments/smoke_pipeline.py              # должно напечатать 6 строк и OK
```

Python 3.10+ (проверено на 3.12). GPU не нужен, интернет — только для `clone`/`pip`.

## Стиль кода

* PEP 8, 100 символов, `from __future__ import annotations`, type hints в публичных функциях;
* numpy-векторизация вместо циклов в горячих путях (`fuzzy.py`, `features.py`);
* докстринги и комментарии — по-русски, имена — по-английски;
* никаких абсолютных путей: корень проекта вычисляется от `__file__`.

## Что можно менять и как проверить

### Добавить класс дефекта

1. `src/defectdiag/labels.py` — русское название в `RU`, соответствие в `NEU_TO_ONTOLOGY`.
2. `src/defectdiag/rubric.py` — базовая опасность в `BASE_WEIGHT` (и `BASE_WEIGHT_ONT` получится сам).
3. `ontology/make_spec.py` — класс в `CLASSES`, связи в `DEFECT_KNOWLEDGE`, при необходимости
   новые причины/действия.
4. Пересобрать онтологию (Protégé или мост `onto_build`/`onto_reason`) и проверить, что модель
   непротиворечива.
5. Пересчитать данные и модель:

   ```bash
   python src/build_cases.py
   python src/train_classifier.py
   python experiments/run_experiments.py
   ```

6. Обновить `docs/*.md` (таблицы классов и весов).

### Изменить базу правил

* первый уровень — `RULE_U1`, `RULE_U2` в `src/defectdiag/fuzzy.py` (таблицы 3×3);
* второй уровень — веса `W2 = (0.20, 0.20, 0.15, 0.45)` и пороги `TH2`; таблица строится
  автоматически функцией `weighted_table`;
* после правки пересчитать таблицу в `docs/fuzzy-system.md` (она генерируется из `RULE_R`)
  и прогнать `run_experiments.py`.

### Изменить шкалу риска

`src/defectdiag/rubric.py`: `SCALES`, `WEIGHTS`, `RISK_LO/RISK_HI`, `GRADE_THRESHOLDS`.
После правки обязательно `build_cases.py` → `run_experiments.py`, иначе метрики разойдутся с данными.

## Перед pull request

```bash
python experiments/smoke_pipeline.py     # конвейер работает на всех классах
python experiments/run_experiments.py    # метрики не деградировали
python -c "from streamlit.testing.v1 import AppTest; a=AppTest.from_file('app/streamlit_app.py'); a.run(); print(a.exception)"
```

Если менялись результаты — обновите `results/results.json` и рисунки (`make_figures.py`), это часть
репозитория. Документацию в `docs/` правьте тем же PR.

## Коммиты

* одна логическая правка — один коммит;
* сообщение в императиве, по-русски: `fuzzy: нормировка активаций второго уровня`;
* не коммитить: `report/`, `data/raw/`, `__pycache__`, `*.docx`, `*.pptx`, `*.pdf`, личные пути.

## Лицензия

Отправляя PR, вы соглашаетесь с условиями MIT (`LICENSE`). Изображения NEU-DET подчиняются
условиям исходного набора.
