# Гибридная система диагностики дефектов поверхности металлопроката

Курсовой проект по дисциплине «Искусственный интеллект» (Дэн Кунь, группа 30701, 2026).

**Онтология (OWL 2 DL) + нечёткая логика (Мамдани → Сугено) + генетическая оптимизация (ГА + МНК).**

![Сравнение вариантов](results/figures/fig_comparison.png)

## Что делает система

На вход — изображение поверхности металла (200×200). На выход:

* тип дефекта и уверенность классификатора;
* индекс риска 0…100 и класс годности (годен / условный брак / брак);
* причины дефекта, затронутое оборудование и корректирующие действия (вывод из онтологии);
* сработавшие нечёткие правила и значения функций принадлежности.

## Результаты (тестовая выборка 432 изображения NEU-DET)

| вариант | MAE | R² | accuracy |
|---|---|---|---|
| E1 экспертная нечёткая система | 13,18 | −0,25 | 47,7 % |
| E2 только ГА (настройка ФП) | 6,23 | 0,57 | 69,7 % |
| E3 только МНК (линейные следствия) | 4,68 | 0,78 | 77,5 % |
| **E4 ГА + МНК (предложенный)** | **4,00** | **0,82** | **80,3 %** |
| E5 случайный поиск (контроль, тот же бюджет) | 4,60 | 0,78 | 76,2 % |

Классификатор типа дефекта: accuracy 85,9 %, macro-F1 0,855.
Сквозной конвейер с автоматическим определением типа: MAE 5,40, accuracy 74,5 %.

## Быстрый старт

```bash
git clone https://github.com/dk4085/ai-defect-diagnostics.git
cd ai-defect-diagnostics
pip install -r requirements.txt

python src/demo.py data/images/crazing/crazing_1.jpg   # заключение в консоли
streamlit run app/streamlit_app.py                     # интерактивное приложение
```

На Windows проще всего двойным щелчком по `ЗАПУСК_демо.bat`.
Нужен только Python 3.10+ (проверено на 3.12) и около 20 МБ на диске — всё работает офлайн.

## Что где лежит

```
data/            изображения NEU-DET (6 классов), cases.csv (признаки + экспертная оценка)
ontology/        spec.json, defects.owl (OWL 2 DL), defects.ttl
src/defectdiag/  features.py, fuzzy.py, ga.py, ontology.py, pipeline.py, rubric.py
src/             demo.py, build_cases.py, train_classifier.py, extract_dataset.py
experiments/     run_experiments.py (E1–E6), make_figures.py, smoke_pipeline.py
app/             streamlit_app.py
results/         results.json (все метрики), reasoning.json (HermiT), figures/
docs/            документация проекта: архитектура, правила, онтология, эксперименты
```

## Документация

| Документ | О чём |
|---|---|
| [docs/architecture.md](docs/architecture.md) | схема конвейера, модули, поток данных, производительность |
| [docs/fuzzy-system.md](docs/fuzzy-system.md) | переменные, функции принадлежности, каскад, все 99 правил |
| [docs/ontology.md](docs/ontology.md) | классы, свойства, аксиомы, вывод HermiT, SPARQL |
| [docs/features-and-data.md](docs/features-and-data.md) | NEU-DET, формулы признаков, экспертная шкала риска |
| [docs/optimization.md](docs/optimization.md) | генетический алгоритм и МНК, параметры обучения |
| [docs/experiments.md](docs/experiments.md) | протокол E1–E6, метрики, структура results.json |
| [CONTRIBUTING.md](CONTRIBUTING.md) | как добавить класс дефекта, изменить правила, стиль кода |

## Воспроизведение экспериментов

```bash
python experiments/run_experiments.py   # ~70 c, обновляет results/results.json
python experiments/make_figures.py      # 8 рисунков в results/figures/
```

Обучение модели занимает около 70 с на одном ядре, вывод — менее 10 мс на кадр.

## Онтология

37 классов, 6 объектных свойств, 3 свойства данных, 16 индивидов, 262 аксиомы.
HermiT: модель непротиворечива, 0 невыполнимых классов, после вывода 324 аксиомы.
Файл `ontology/defects.owl` открывается в Protégé 5.6.9.

## Данные

NEU-DET (Song & Yan, 2013) — открытая база изображений поверхности горячекатаной стали,
6 классов по 300 изображений 200×200. В репозитории — 1440 изображений (по 240 на класс).
`data/raw/neu.parquet` не включён из-за размера; при необходимости набор пересобирается
командой `python src/extract_dataset.py`.

## Лицензия

MIT — см. `LICENSE`. Изображения NEU-DET распространяются по условиям исходного набора.