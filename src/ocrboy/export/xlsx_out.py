"""Tabulky → XLSX: každá tabulka list, čísla jako čísla (česky zapsaná: mezera tisíců, desetinná čárka), nuly na začátku,
data a kódy jako text, sloučené buňky sloučené, nejisté buňky žlutě. Text, který by Excel vzal jako vzorec, zůstane textem."""
from __future__ import annotations

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from ..core import model as M
from . import clean, form

YELLOW = PatternFill("solid", fgColor="FFF2A8")


def _set(ws, r: int, c: int, s: str, unsure: bool, bold: bool):
    cell = ws.cell(row=r, column=c)
    v = clean.number(s)
    if v is not None:
        cell.value = v
        d = clean.decimals(s)
        cell.number_format = "#,##0" + ("." + "0" * d if d else "")
    else:
        cell.value = clean.cell(s)
        cell.data_type = "s"                           # „=…“ ani „+420 …“ se nevyhodnotí jako vzorec
    if unsure:
        cell.fill = YELLOW
    if bold:
        cell.font = Font(bold=True)
    cell.alignment = Alignment(vertical="top", wrap_text="\n" in s)


def write(doc: M.Document, path: str) -> int:
    """→ počet zapsaných tabulek. Bez tabulek vznikne list s textem po řádcích (ať soubor není prázdný)."""
    wb = Workbook()
    wb.remove(wb.active)
    n = 0
    for pi, page in enumerate(doc.pages):
        for b in page.blocks:
            if b.kind != "table":
                continue
            n += 1
            ws = wb.create_sheet(f"Tabulka {n}" if len(doc.pages) == 1 else f"Str {pi + 1} tab {n}")
            widths: dict[int, int] = {}
            if not b.ruled:                             # formulář: řady a sloupce podle polohy ve zdroji (form.py)
                for ri, row in enumerate(form.grid_lines(b)):
                    for ci, cell in enumerate(row):
                        if not cell:
                            continue
                        text = " ".join(ln.text for ln in cell)
                        words = [w for ln in cell for w in ln.words]
                        _set(ws, ri + 1, ci + 1, text, any(w.unsure for w in words), all(w.bold for w in words))
                        widths[ci] = max(widths.get(ci, 6), min(60, len(text) + 2))
                for c, w in widths.items():
                    ws.column_dimensions[get_column_letter(c + 1)].width = w
                continue
            for c in b.cells:
                text = "\n".join(ln.text for ln in c.lines)
                unsure = any(w.unsure for ln in c.lines for w in ln.words)
                bold = c.r == 0 and any(w.bold for ln in c.lines for w in ln.words)
                _set(ws, c.r + 1, c.c + 1, text, unsure, bold)
                if c.rs > 1 or c.cs > 1:
                    ws.merge_cells(start_row=c.r + 1, start_column=c.c + 1, end_row=c.r + c.rs, end_column=c.c + c.cs)
                widths[c.c] = max(widths.get(c.c, 6), min(60, max((len(x) for x in text.split("\n")), default=0) + 2))
            for c, w in widths.items():
                ws.column_dimensions[get_column_letter(c + 1)].width = w
    if n == 0:
        ws = wb.create_sheet("Text")
        r = 1
        for page in doc.pages:
            for ln in page.lines:
                _set(ws, r, 1, ln.text, any(w.unsure for w in ln.words), False)
                r += 1
        ws.column_dimensions["A"].width = 100
    wb.save(path)
    return n
