"""Výstupy z ručně složeného modelu: DOCX má skutečnou tabulku a odstavce bez zalomení, XLSX čísla jako čísla."""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from ocrboy.core import model as M  # noqa: E402
from ocrboy.export import docx_out, text_out, xlsx_out  # noqa: E402


def _line(text, y, x=100, state=M.OK):
    words, xx = [], x
    for t in text.split():
        chars = [M.Char(c, (xx, y, xx + 20, y + 40), state) for c in t]
        words.append(M.Word(t, (xx, y, xx + 20 * len(t), y + 40), chars))
        xx += 20 * len(t) + 20
    return M.Line((x, y, xx, y + 40), words, size=10.0)


def sample() -> M.Document:
    p = M.Page(0, 2480, 3508, 300.0)
    para = M.Block("para", (100, 100, 2000, 200), [_line("Smluvní strany se do-", 100), _line("hodly na ceně\x00.", 150)])
    head = M.Block("heading", (100, 20, 900, 60), [_line("Faktura", 20)])
    cells = [M.Cell(0, 0, (100, 300, 600, 350), lines=[_line("Položka", 300)]),
             M.Cell(0, 1, (600, 300, 900, 350), lines=[_line("Celkem", 300)]),
             M.Cell(1, 0, (100, 350, 600, 400), lines=[_line("=SUM(A1)", 350)]),
             M.Cell(1, 1, (600, 350, 900, 400), lines=[_line("148 390,50", 350)]),
             M.Cell(2, 0, (100, 400, 900, 450), cs=2, lines=[_line("Kód 0123", 400, state=M.UNSURE)])]
    tab = M.Block("table", (100, 300, 900, 450), cells=cells, rows=3, cols=2, ruled=True)
    p.blocks = [head, para, tab, M.Block("rule", (100, 500, 900, 503))]
    p.lines = [ln for b in p.blocks for ln in (b.lines or [x for c in b.cells for x in c.lines])]
    p.stats = M.page_stats(p)
    return M.Document("test.png", [p])


def test_docx_has_real_table_and_flowing_paragraph(tmp_path):
    from docx import Document
    path = str(tmp_path / "a.docx")
    docx_out.write(sample(), path)
    d = Document(path)
    texts = [p.text for p in d.paragraphs if p.text]
    assert "Smluvní strany se dohodly na ceně." in texts            # bez zalomení, rozdělené slovo spojené, bez \x00
    assert len(d.tables) == 1
    t = d.tables[0]
    assert t.cell(1, 1).text == "148 390,50"
    assert t.cell(2, 0).text == "Kód 0123" and t.cell(2, 0)._tc is t.cell(2, 1)._tc     # sloučená buňka


def test_xlsx_numbers_text_and_formulas(tmp_path):
    from openpyxl import load_workbook
    path = str(tmp_path / "a.xlsx")
    assert xlsx_out.write(sample(), path) == 1
    ws = load_workbook(path)["Tabulka 1"]
    assert ws["B2"].value == 148390.5 and ws["B2"].number_format.startswith("#,##0")
    assert ws["A2"].value == "=SUM(A1)" and ws["A2"].data_type == "s"     # text, ne vzorec
    assert ws["A3"].value == "Kód 0123" and "A3:B3" in [str(r) for r in ws.merged_cells.ranges]
    assert ws["A3"].fill.fgColor.rgb.endswith("FFF2A8")                    # nejisté žlutě


def test_text_and_markdown():
    d = sample()
    t = text_out.plain(d)
    assert "Smluvní strany se dohodly na ceně." in t and "Položka\tCelkem" in t
    md = text_out.markdown(d)
    assert "## Faktura" in md and "| Položka | Celkem |" in md


def test_json_roundtrip():
    d = sample()
    back = M.from_dict(d.to_dict())
    assert back.pages[0].blocks[2].cells[4].cs == 2
    assert back.pages[0].lines[0].words[0].chars[0].state == M.OK
