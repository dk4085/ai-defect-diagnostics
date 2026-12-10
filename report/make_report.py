
# -*- coding: utf-8 -*-
"""Сборка отчёта по курсовому проекту (DOCX)."""
from __future__ import annotations

import json
import os

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "results", "figures")
RES = json.load(open(os.path.join(ROOT, "results", "results.json"), encoding="utf-8"))
OUT = os.path.join(ROOT, "report", "Отчет_курсовой_ИИ_ДэнКунь.docx")

E1, E2, E3 = RES["E1_expert"]["test"], RES["E2_ga_zeroth"]["test"], RES["E3_lse"]["test"]
E4, E5 = RES["E4_ga_lse"]["test"], RES["E5_random"]["test"]
E6 = RES["E6_classifier"]
f1 = lambda v: ("%.2f" % v).replace(".", ",")


def style_document(doc: Document) -> None:
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(14)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    pf = st.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(0)
    pf.first_line_indent = Cm(1.25)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for sec in doc.sections:
        sec.left_margin = Cm(3)
        sec.right_margin = Cm(1.5)
        sec.top_margin = Cm(2)
        sec.bottom_margin = Cm(2)


def add_page_numbers(doc: Document) -> None:
    for sec in doc.sections:
        p = sec.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        fld = OxmlElement("w:fldSimple")
        fld.set(qn("w:instr"), "PAGE")
        run._r.addnext(fld)
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)


def h(doc: Document, text: str, level: int = 1, page_break: bool = False) -> None:
    if page_break:
        doc.add_page_break()
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.first_line_indent = Cm(0)
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf.space_before = Pt(12 if level == 1 else 8)
    pf.space_after = Pt(6)
    r = p.add_run(text.upper() if level == 1 else text)
    r.bold = True
    r.font.size = Pt(14)
    r.font.name = "Times New Roman"


def para(doc: Document, text: str, indent: bool = True, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
         italic: bool = False, size: int = 14) -> None:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.first_line_indent = Cm(1.25) if indent else Cm(0)
    pf.alignment = align
    r = p.add_run(text)
    r.italic = italic
    r.font.size = Pt(size)
    r.font.name = "Times New Roman"


def bullet(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.first_line_indent = Cm(1.25)
    pf.left_indent = Cm(0.5)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run("– " + text)


def _rich(p, text: str, size: int = 14, italic: bool = True) -> None:
    """Разметка _{...} — нижний индекс, ^{...} — верхний индекс."""
    import re as _re
    pos = 0
    for m in _re.finditer(r"([_^])\{([^}]*)\}", text):
        if m.start() > pos:
            r = p.add_run(text[pos:m.start()])
            r.italic = italic
            r.font.size = Pt(size)
        r = p.add_run(m.group(2))
        r.italic = italic
        r.font.size = Pt(size)
        if m.group(1) == "_":
            r.font.subscript = True
        else:
            r.font.superscript = True
        pos = m.end()
    if pos < len(text):
        r = p.add_run(text[pos:])
        r.italic = italic
        r.font.size = Pt(size)


def formula(doc: Document, text: str, num: int | None = None) -> None:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.first_line_indent = Cm(0)
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.space_before = Pt(6)
    pf.space_after = Pt(6)
    _rich(p, text, 14)
    if num is not None:
        p.add_run("        (%d)" % num).font.size = Pt(14)


def figure(doc: Document, name: str, caption: str, width: float = 15.5) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.add_run().add_picture(os.path.join(FIG, name), width=Cm(width))
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.first_line_indent = Cm(0)
    c.paragraph_format.space_after = Pt(8)
    r = c.add_run(caption)
    r.italic = True
    r.font.size = Pt(12)


def table(doc: Document, header: list, rows: list, caption: str, widths=None, size: int = 11) -> None:
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.LEFT
    c.paragraph_format.first_line_indent = Cm(0)
    c.paragraph_format.space_before = Pt(8)
    r = c.add_run(caption)
    r.italic = True
    r.font.size = Pt(12)
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, txt in enumerate(header):
        cell = t.rows[0].cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        p.paragraph_format.first_line_indent = Cm(0)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(str(txt))
        run.bold = True
        run.font.size = Pt(size)
        run.font.name = "Times New Roman"
    for row in rows:
        cells = t.add_row().cells
        for i, txt in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.paragraph_format.first_line_indent = Cm(0)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i else WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(str(txt))
            run.font.size = Pt(size)
            run.font.name = "Times New Roman"
    if widths:
        t.autofit = False
        t.allow_autofit = False
        tblPr = t._tbl.tblPr
        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        tblPr.append(layout)
        for i, w in enumerate(widths):
            t.columns[i].width = Cm(w)
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def title_page(doc: Document) -> None:
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run("КУРСОВОЙ ПРОЕКТ")
    r.bold = True
    r.font.size = Pt(18)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.add_run("по дисциплине «Искусственный интеллект»").font.size = Pt(14)
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run("ГИБРИДНАЯ ИНТЕЛЛЕКТУАЛЬНАЯ СИСТЕМА ПОДДЕРЖКИ ПРИНЯТИЯ РЕШЕНИЙ "
                  "ПРИ ДИАГНОСТИКЕ ДЕФЕКТОВ ПОВЕРХНОСТИ МЕТАЛЛОПРОКАТА НА ОСНОВЕ "
                  "ОНТОЛОГИИ, НЕЧЁТКОЙ ЛОГИКИ И ГЕНЕТИЧЕСКОЙ ОПТИМИЗАЦИИ")
    r.bold = True
    r.font.size = Pt(16)
    for _ in range(6):
        doc.add_paragraph()
    for line in ["Выполнил: Дэн Кунь, группа 30701",
                 "Проверил: ______________________",
                 "",
                 "Москва, 2026"]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.first_line_indent = Cm(0)
        p.add_run(line).font.size = Pt(14)
    doc.add_page_break()

def build_document() -> str:
    doc = Document()
    style_document(doc)
    title_page(doc)
    from content import build
    build(doc)
    add_page_numbers(doc)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    print(build_document())