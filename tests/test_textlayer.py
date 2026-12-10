"""Digitální PDF: text z vrstvy bez OCR (D-026); neviditelná vrstva skenu se za text nebere."""
from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

pymupdf = pytest.importorskip("pymupdf")

from ocrboy.core import digital, load, textlayer  # noqa: E402

LINES = ["Nabídka číslo 2025/118", "Cena bez DPH: 12 345,60 Kč", "Příliš žluťoučký kůň úpěl ďábelské ódy."]


def _font(bold: bool) -> str:
    """Písmo s českými znaky: DejaVu ze systému (vestavěné Helvetica češtinu neumí)."""
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",):
        if os.path.exists(p):
            return p
    pytest.skip("chybí písmo DejaVu")


def _pdf(path: str, invisible: bool = False, rotate: int = 0) -> None:
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_font(fontname="dv", fontfile=_font(False))
    page.insert_font(fontname="dvb", fontfile=_font(True))
    page.insert_text((72, 80), "Nadpis dokumentu", fontname="dvb", fontsize=16, render_mode=3 if invisible else 0)
    for i, t in enumerate(LINES):
        page.insert_text((72, 130 + 20 * i), t, fontname="dv", fontsize=10, render_mode=3 if invisible else 0)
    page.insert_text((400, 130), "vpravo 4 821", fontname="dv", fontsize=10, render_mode=3 if invisible else 0)
    for y in (200, 230, 260):                                   # tabulka s linkami 2 × 2
        page.draw_line((72, y), (500, y), width=0.8)
    for x in (72, 300, 500):
        page.draw_line((x, 200), (x, 260), width=0.8)
    for r, row in enumerate((("Položka", "Částka"), ("Svačiny", "275"))):
        for c, t in enumerate(row):
            page.insert_text((80 + 228 * c, 220 + 30 * r), t, fontname="dvb" if r == 0 else "dv", fontsize=10,
                             render_mode=3 if invisible else 0)
    if rotate:
        page.set_rotation(rotate)
    doc.save(path)


def test_digital_page_is_read_from_layer_exactly(tmp_path):
    path = str(tmp_path / "dig.pdf")
    _pdf(path)
    src = load.load(path)[0]
    assert src.origin == "pdf-text" and src.layer is not None
    page, _p = digital.run_page(src)
    text = "\n".join(ln.text for ln in page.lines)
    for t in LINES:
        assert t in text                                        # přesně, i s háčky a čárkami
    assert "vpravo 4 821" in text and "Nadpis dokumentu" in text
    assert page.stats["slov_ke_kontrole"] == 0
    head = next(ln for ln in page.lines if ln.text.startswith("Nadpis"))
    assert all(w.bold for w in head.words) and head.size == 16.0
    body = next(ln for ln in page.lines if ln.text.startswith("Cena"))
    assert body.size == 10.0 and not any(w.bold for w in body.words)
    assert len({ln.size for ln in page.lines}) == 2              # dvě velikosti z PDF, nic navíc
    tables = [b for b in page.blocks if b.kind == "table"]
    assert tables and tables[0].rows == 2 and tables[0].cols == 2
    assert all(ln.base > 0 and ln.xh > 0 for ln in page.lines)   # i řádky složené rozvržením mají účaří a velikost


def test_invisible_layer_of_scan_is_not_taken_as_text(tmp_path):
    path = str(tmp_path / "scan.pdf")
    _pdf(path, invisible=True)
    src = load.load(path)[0]
    assert src.layer is None and src.info["vrstva"]["vrstva"] == "neviditelna"


def test_layer_can_be_switched_off_for_measuring(tmp_path):
    path = str(tmp_path / "dig.pdf")
    _pdf(path)
    assert load.load(path, use_layer=False)[0].layer is None


def test_rotated_page_coordinates_follow_rendering(tmp_path):
    path = str(tmp_path / "rot.pdf")
    _pdf(path, rotate=90)
    src = load.load(path)[0]
    page, _p = digital.run_page(src)
    h, w = src.rgb.shape[:2]
    assert w > h                                                 # na šířku po otočení
    for ln in page.lines:
        x0, y0, x1, y1 = ln.box
        assert 0 <= x0 < x1 <= w + 2 and 0 <= y0 < y1 <= h + 2
    assert all(ln.base > 0 for ln in page.lines)


def test_broken_unicode_layer_falls_back_to_ocr():
    class Fake:
        def get_texttrace(self):
            return [{"type": 0, "opacity": 1.0, "chars": [(0xE001, 0, (0, 0), (0, 0, 1, 1))] * 40}]
    assert textlayer.classify(Fake())["vrstva"] == "poskozena"
