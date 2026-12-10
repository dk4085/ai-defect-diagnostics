
"""Доступ к онтологии знаний: запросы SPARQL к OWL-графу (rdflib)."""
from __future__ import annotations

import os

from rdflib import Graph, Namespace
from rdflib.namespace import OWL, RDF, RDFS

from .labels import ru

IRI = "http://www.semanticweb.org/dk/ai-course/2026/defect-diagnostics#"
NS = Namespace(IRI)
PREFIX = f"PREFIX : <{IRI}>\nPREFIX owl: <{str(OWL)}>\nPREFIX rdfs: <{str(RDFS)}>\n"

CAUSES_Q = PREFIX + """
SELECT DISTINCT ?x WHERE {
  ?d rdfs:subClassOf ?r . ?r owl:onProperty :hasCause ; owl:someValuesFrom ?x .
  FILTER(?d = ?cls)
}"""
EQUIP_Q = PREFIX + """
SELECT DISTINCT ?x WHERE {
  ?d rdfs:subClassOf ?r . ?r owl:onProperty :occursOn ; owl:someValuesFrom ?x .
  FILTER(?d = ?cls)
}"""
ACTIONS_Q = PREFIX + """
SELECT DISTINCT ?x WHERE {
  ?c rdfs:subClassOf ?r . ?r owl:onProperty :mitigatedBy ; owl:someValuesFrom ?x .
  FILTER(?c = ?cls)
}"""
GRADE_Q = PREFIX + """
SELECT DISTINCT ?x WHERE {
  ?g rdfs:subClassOf ?r . ?r owl:onProperty :requiresAction ; owl:someValuesFrom ?x .
  FILTER(?g = ?cls)
}"""
SUBCLASSES_Q = PREFIX + """
SELECT DISTINCT ?x WHERE { ?x rdfs:subClassOf ?cls . FILTER(isIRI(?x)) }"""


class KnowledgeBase:
    """Граф знаний о дефектах, причинах, оборудовании и рекомендациях."""

    def __init__(self, path: str):
        self.path = path
        self.g = Graph()
        self.g.parse(path, format="xml")

    # ---------- низкоуровневые запросы ----------
    def _names(self, query: str, cls: Namespace) -> list:
        out = []
        for row in self.g.query(query, initBindings={"cls": cls}):
            out.append(str(row[0]).split("#")[-1])
        return sorted(set(out))

    def causes(self, defect: str) -> list:
        return self._names(CAUSES_Q, NS[defect])

    def equipment(self, defect: str) -> list:
        return self._names(EQUIP_Q, NS[defect])

    def actions(self, cause: str) -> list:
        return self._names(ACTIONS_Q, NS[cause])

    def grade_action(self, grade: str) -> list:
        return self._names(GRADE_Q, NS[grade])

    def subclasses(self, cls: str) -> list:
        return self._names(SUBCLASSES_Q, NS[cls])

    # ---------- прикладной уровень ----------
    def explain(self, defect: str, risk: float) -> dict:
        grade = "Fit" if risk < 40 else ("Conditional" if risk < 60 else "Reject")
        causes = self.causes(defect)
        recs = []
        for c in causes:
            for a in self.actions(c):
                recs.append({"cause": c, "action": a})
        grade_actions = self.grade_action(grade)
        return {
            "defect": defect,
            "defect_ru": ru(defect),
            "equipment": [{"name": e, "ru": ru(e)} for e in self.equipment(defect)],
            "grade": grade,
            "grade_ru": ru(grade),
            "causes": [{"name": c, "ru": ru(c)} for c in causes],
            "recommendations": [{"cause": ru(r["cause"]), "cause_id": r["cause"],
                                 "action": r["action"], "action_ru": ru(r["action"])} for r in recs],
            "grade_actions": [{"name": a, "ru": ru(a)} for a in grade_actions],
        }

    def stats(self) -> dict:
        return {
            "classes": len(set(self.g.subjects(RDF.type, OWL.Class))),
            "object_props": len(set(self.g.subjects(RDF.type, OWL.ObjectProperty))),
            "data_props": len(set(self.g.subjects(RDF.type, OWL.DatatypeProperty))),
            "individuals": len(set(self.g.subjects(RDF.type, OWL.NamedIndividual))),
            "triples": len(self.g),
        }


def load(root: str | None = None) -> KnowledgeBase:
    root = root or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return KnowledgeBase(os.path.join(root, "ontology", "defects.owl"))
