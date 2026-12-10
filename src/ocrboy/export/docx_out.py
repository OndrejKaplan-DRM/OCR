"""Model dokumentu → DOCX k úpravě ve Wordu: odstavce (bez tvrdých zalomení), nadpisy, skutečné tabulky Wordu se sloučenými
buňkami, razítka a podpisy jako obrázky v řádku, linky jako ohraničení odstavce. Žádná textová pole ani pevné polohy.

Nejistá slova jsou podbarvená žlutě (dá se vypnout) – ve Wordu je hned vidět, co zkontrolovat."""
from __future__ import annotations

import io

import numpy as np
from docx import Document as Docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from ..core import model as M
from . import clean, form

ALIGN = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER, "right": WD_ALIGN_PARAGRAPH.RIGHT,
         "justify": WD_ALIGN_PARAGRAPH.JUSTIFY}
BODY_PT = 11


def _runs(par, lines: list[M.Line], join: bool, mark: bool, size: float | None = None, bold_all: bool = False):
    """Slova řádků do běhů odstavce; join = slít řádky do souvislého textu (rozdělená slova spojit)."""
    first = True
    for li, ln in enumerate(lines):
        if li and not join:
            par.runs[-1].add_break() if par.runs else par.add_run().add_break()
            first = True
        line_bold = bool(ln.words) and all(w.bold for w in ln.words)   # tučné jen celé řádky (střídmost, 2026-12-10)
        for wi, w in enumerate(ln.words):
            t = clean.text(w.text)
            if not first:
                prev = par.runs[-1].text if par.runs else ""
                if join and wi == 0 and prev.endswith("-") and len(prev) > 1 and prev[-2].isalpha() and t[:1].islower():
                    par.runs[-1].text = prev[:-1]
                else:
                    par.add_run(" ")
            r = par.add_run(t)
            r.bold = bold_all or line_bold or None
            r.italic = w.italic or None
            if size:
                r.font.size = Pt(size)
            if mark and w.unsure:
                r.font.highlight_color = WD_COLOR_INDEX.YELLOW
            first = False


def _border_bottom(par):
    p_pr = par._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "000000")):
        b.set(qn(k), v)
    bdr.append(b)
    p_pr.append(bdr)


def _table(doc, b: M.Block, page: M.Page, mark: bool, width_cm: float):
    t = doc.add_table(rows=b.rows, cols=b.cols)
    if b.ruled:
        t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    xs = sorted({c.box[0] for c in b.cells} | {b.box[2]})
    tot = max(1, b.box[2] - b.box[0])
    widths = []
    for ci in range(b.cols):
        cs = [c for c in b.cells if c.c == ci and c.cs == 1]
        if cs:
            widths.append((cs[0].box[2] - cs[0].box[0]) / tot)
        else:
            widths.append(1 / b.cols)
    s = sum(widths) or 1
    widths = [w / s * width_cm for w in widths]
    for ci, wcm in enumerate(widths):
        for row in t.rows:
            row.cells[ci].width = Cm(wcm)
    header_bold = all(any(w.bold for ln in c.lines for w in ln.words) for c in b.cells if c.r == 0 and c.lines)
    numeric = lambda c: bool(c.lines) and all(clean.number(ln.text) is not None for ln in c.lines)   # noqa: E731
    right_cols = set()                             # zarovnání po sloupcích: sloupec převážně čísel = čísla vpravo
    for ci in range(b.cols):
        filled = [c for c in b.cells if c.c == ci and c.cs == 1 and c.lines and (c.r > 0 or b.rows == 1)]   # bez záhlaví
        if filled and sum(numeric(c) for c in filled) >= 0.6 * len(filled):
            right_cols.add(ci)
    for c in b.cells:
        cell = t.cell(c.r, c.c)
        if c.rs > 1 or c.cs > 1:
            cell = cell.merge(t.cell(min(b.rows, c.r + c.rs) - 1, min(b.cols, c.c + c.cs) - 1))
        par = cell.paragraphs[0]
        par.paragraph_format.space_after = Pt(0)    # buňka bez mezery pod textem: řádky tabulky sedí na sobě
        par.paragraph_format.space_before = Pt(0)
        _runs(par, c.lines, False, mark, bold_all=header_bold and c.r == 0)
        if c.c in right_cols and numeric(c):
            par.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    del xs


def _form(doc, b: M.Block, page: M.Page, mark: bool, width_cm: float, size: float) -> None:
    """Tabulka bez linek (formulář, výplatní páska) jako řádky s tabulátory na místech sloupců ze zdroje.
    Tabulka Wordu tu slévala popisek s hodnotou a řádky různých skupin do jedné buňky a Ondřej
    viděl rozbitý dokument (kritika 2026-12-10: „víc se přiblížit původnímu grafickému tvaru“). Tabulátor zarovná
    text vlevo a čísla u pravého okraje tak, jak stojí ve zdroji; text se dá dál upravovat."""
    lines = form.lines_of(b)
    if not lines:
        return
    xh = form.xh_of(lines)
    cm = 2.54 / page.dpi
    k = min(1.0, width_cm / max(1e-6, (b.box[2] - b.box[0]) * cm))
    rows = form.rows(b)
    prev_base = None
    for row in rows:
        par = doc.add_paragraph()
        pf = par.paragraph_format
        pf.space_after = Pt(0)
        base = row[0].base or row[0].box[3]
        if prev_base is not None and base - prev_base > 2.6 * xh:     # mezera mezi skupinami ve zdroji
            pf.space_before = Pt(round(size * 0.6))
        prev_base = base
        for i, ln in enumerate(row):
            right = ln.anchor == "r"
            x = (ln.box[2] if right else ln.box[0]) - b.box[0]
            pos = Cm(max(0.0, x * cm * k))
            if i or x * cm * k > 0.2:
                pf.tab_stops.add_tab_stop(pos, WD_TAB_ALIGNMENT.RIGHT if right else WD_TAB_ALIGNMENT.LEFT)
                par.add_run("\t")
            _runs(par, [ln], True, mark)


def body_size(doc_model: M.Document, width_cm: float) -> float:
    """Jedna velikost textu pro celý dokument: medián velikostí ze zdroje zmenšený, aby text zdroje vešel do šířky
    stránky, v mezích 8–11 b. (střídmost: běžný dokument má jednu velikost textu, kritika 2026-12-10)."""
    sizes, widths = [], []
    for page in doc_model.pages:
        ls = [ln for ln in page.lines if ln.words]
        sizes += [ln.size for ln in ls if ln.size]
        if ls:
            widths.append((max(ln.box[2] for ln in ls) - min(ln.box[0] for ln in ls)) * 2.54 / page.dpi)
    if not sizes:
        return BODY_PT
    k = min(1.0, width_cm / max(widths)) if widths and max(widths) > 0 else 1.0
    return min(BODY_PT, max(8.0, round(2 * float(np.median(sizes)) * k) / 2))


def _czech(doc) -> None:
    """Jazyk dokumentu čeština (kontrola pravopisu, dělení slov); šablona python-docx má en-US."""
    rpr = doc.styles.element.find(qn("w:docDefaults")).find(qn("w:rPrDefault")).find(qn("w:rPr"))
    lang = rpr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        rpr.append(lang)
    lang.set(qn("w:val"), "cs-CZ")


def _image(doc, b: M.Block, rgb: np.ndarray | None, dpi: float):
    if rgb is None:
        return
    from PIL import Image
    x0, y0, x1, y1 = b.box
    crop = rgb[max(0, y0):y1, max(0, x0):x1]
    if crop.size == 0:
        return
    buf = io.BytesIO()
    Image.fromarray(crop).save(buf, "PNG")
    buf.seek(0)
    par = doc.add_paragraph()
    par.add_run().add_picture(buf, width=Cm((x1 - x0) / dpi * 2.54))


def write(doc_model: M.Document, path: str, images: list | None = None, mark_unsure: bool = True) -> None:
    doc = Docx()
    _czech(doc)
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    usable = 17.0
    body_pt = body_size(doc_model, usable)
    st.font.size = Pt(body_pt)
    st.paragraph_format.space_after = Pt(4)
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.0)
    sec.top_margin = sec.bottom_margin = Cm(2.0)
    for pi, page in enumerate(doc_model.pages):
        if pi:
            doc.add_page_break()
        rgb = images[pi] if images and pi < len(images) else None
        body = [ln.size for b in page.blocks if b.kind == "para" for ln in b.lines if ln.size]
        base = float(np.median(body)) if body else body_pt
        for b in page.blocks:
            if b.kind == "table" and not b.ruled:
                _form(doc, b, page, mark_unsure, usable, body_pt)
                doc.add_paragraph()
            elif b.kind == "table":
                _table(doc, b, page, mark_unsure, usable)
                doc.add_paragraph()
            elif b.kind == "image":
                _image(doc, b, rgb, page.dpi)
            elif b.kind == "rule":
                _border_bottom(doc.add_paragraph())
            else:
                par = doc.add_paragraph()
                par.alignment = ALIGN.get(b.align, WD_ALIGN_PARAGRAPH.LEFT)
                if b.indent:
                    par.paragraph_format.first_line_indent = Pt(min(b.indent, 72))
                if b.left > 6 and b.align in ("left", "justify"):
                    par.paragraph_format.left_indent = Pt(min(b.left, 300))
                if b.kind == "heading":
                    size = max(body_pt + 1, min(24, body_pt * (np.median([ln.size for ln in b.lines]) / base)))
                    _runs(par, b.lines, True, mark_unsure, size=round(size), bold_all=True)
                    par.paragraph_format.keep_with_next = True
                else:
                    _runs(par, b.lines, not b.breaks, mark_unsure)
    doc.core_properties.comments = "OCR-boy: rozpoznáno ze skenu, žlutě slova ke kontrole"
    doc.save(path)
