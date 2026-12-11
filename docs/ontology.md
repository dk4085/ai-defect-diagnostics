# Онтология знаний

Файлы: `ontology/spec.json` (спецификация), `ontology/defects.owl` (OWL 2 DL, RDF/XML),
`ontology/defects.ttl` (Turtle), `ontology/make_spec.py` (генератор спецификации).

* IRI: `http://www.semanticweb.org/dk/ai-course/2026/defect-diagnostics`
* Формат: OWL 2 DL, открывается в Protégé 5.6.9
* 37 классов · 6 объектных свойств · 3 свойства данных · 16 индивидов · 262 аксиомы

## Разделы знаний

| Раздел | Классы |
|---|---|
| Дефект | Defect; Crazing, Inclusion, Patch, PittedSurface, RolledInScale, Scratch |
| Причина | Cause; TemperatureViolation, RollWear, CoolantContamination, PoorDescaling, TensionViolation, BilletQuality |
| Оборудование | Equipment; RollingStand, Roll, CoolantSystem, ReheatingFurnace |
| Рекомендация | Recommendation; ReduceSpeed, ReplaceRoll, CleanCoolant, ImproveDescaling, AdjustTemperature, AdjustTension, IsolateBatch, StrengthenControl, AllowBatch |
| Класс годности | Grade; Fit, Conditional, Reject |
| Случаи | TestCase, Batch, CriticalCase, CorrectableCase |

## Свойства

| Свойство | Тип | Область → Значение | Смысл |
|---|---|---|---|
| `hasCause` | объектное | Defect → Cause | дефект имеет причину |
| `occursOn` | объектное | Defect → Equipment | дефект возникает на оборудовании |
| `mitigatedBy` | объектное | Cause → Recommendation | причина устраняется действием |
| `requiresAction` | объектное | Grade → Recommendation | класс годности требует действия |
| `hasGrade` | объектное | TestCase → Grade | случай отнесён к классу |
| `affectsBatch` | объектное | TestCase → Batch | случай относится к партии |
| `riskIndex` | данных, float | TestCase | индекс риска 0…100 |
| `areaPercent` | данных, float | TestCase | площадь дефекта, % |
| `batchId` | данных, string (functional) | Batch | номер партии |

## Аксиомы

Знания задаются ограничениями существования, поэтому работают и для новых индивидов:

```
Crazing           ⊑ ∃hasCause.TemperatureViolation ⊓ ∃hasCause.TensionViolation ⊓ ∃occursOn.RollingStand
TemperatureViolation ⊑ ∃mitigatedBy.AdjustTemperature
Reject            ⊑ ∃requiresAction.IsolateBatch
Conditional       ⊑ ∃requiresAction.StrengthenControl
CriticalCase      ≡ TestCase ⊓ ∃hasGrade.Reject
CorrectableCase   ≡ TestCase ⊓ ∃hasGrade.Conditional
```

Полный список — в `ontology/spec.json`, поле `classAxioms` (29 аксиом, 27 ограничений).

## Индивиды

12 случаев контроля `Case_001…Case_012` с риском, площадью, классом годности и партией `Batch_42`,
три индивида классов годности (`Grade_Fit`, `Grade_Conditional`, `Grade_Reject`).

## Логический вывод (HermiT)

| Проверка | Результат |
|---|---|
| Непротиворечивость | да |
| Невыполнимые классы | 0 |
| Выведенных аксиом | 262 → 324 |
| Индивиды → CriticalCase | Case_001, Case_002, Case_003, Case_004 |
| Индивиды → CorrectableCase | Case_005…Case_008 |
| Время вывода | ~0,9 с |

DL-запросы из `spec.json`:

| Запрос | Выражение | Ответ |
|---|---|---|
| Q1 | `TestCase and hasGrade some Reject` | Case_001…Case_004 |
| Q2 | `Defect and hasCause some RollWear` | Inclusion, Scratch |
| Q3 | `CorrectableCase` | Case_005…Case_008 |

Результат сохраняется в `results/reasoning.json`.

## Использование в рантайме

Онтология загружается в rdflib, объяснение строится SPARQL-запросами к терминологической части:

```python
from defectdiag.ontology import load
kb = load()
kb.explain('Crazing', 66.8)
# {'grade': 'Reject', 'causes': [...], 'recommendations': [...], 'grade_actions': [...]}
```

```sparql
PREFIX : <http://www.semanticweb.org/dk/ai-course/2026/defect-diagnostics#>
SELECT DISTINCT ?x WHERE {
  ?d rdfs:subClassOf ?r .
  ?r owl:onProperty :hasCause ; owl:someValuesFrom ?x .
  FILTER(?d = ?cls)
}
```

## Пересборка

```bash
python ontology/make_spec.py    # spec.json из make_spec.py
```

Затем `onto_build` / `onto_reason` (инструменты Protégé-моста) или Protégé вручную;
счётчики и ответы запросов сохраняются в `results/reasoning.json`.

Правило редактирования: источники знаний — `make_spec.py` (раздел `DEFECT_KNOWLEDGE`: дефект →
причины и оборудование, `CAUSE_ACTIONS`: причина → действия). После правки пересобрать `.owl`.
