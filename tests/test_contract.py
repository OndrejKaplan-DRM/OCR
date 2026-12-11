"""Smlouva s PDF-boy (B): rámečky slov v bodech stránky PDF i po zvětšení, narovnání sklonu a posunutém obrázku."""
from __future__ import annotations

import json
import math
import os
import sys

import pytest
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from ocrboy import paths  # noqa: E402
from ocrboy.core import contract  # noqa: E402
from ocrboy.core import model as M  # noqa: E402

HAVE_MODELS = os.path.exists(os.path.join(paths.models_dir(), "paddle", "latin_rec.onnx"))
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def _word(text, box, states=(M.OK,), kind="", note=""):
    chars = [M.Char(c, box, states[min(i, len(states) - 1)]) for i, c in enumerate(text)]
    return M.Word(text, box, chars, note=note, kind=kind)


def test_states_and_why_without_engines():
    w = _word("12", (0, 0, 10, 10))
    w.chars[1].ab, w.chars[1].state = "2|Z", M.UNSURE
    assert contract.word_state(w) == "nejiste"
    assert any("motory 2 / Z" in s for s in contract.why(w))
    assert contract.word_state(_word("ab", (0, 0, 1, 1), kind="rukou")) == "rukou"
    page = M.Page(0, 200, 100, 144.0, prep={"geom": [{"k": "scale", "s": 2.0}], "body": {"dpi": 72.0, "w": 100, "h": 50}})
    page.lines = [M.Line((20, 20, 60, 40), [_word("ab", (20, 20, 60, 40))])]
    d = contract.page_dict(page)
    assert d["rozmer"] == [100, 50]
    assert d["radky"][0]["slova"][0]["box"] == [10.0, 10.0, 30.0, 20.0]       # ×2 zvětšeno, 72 dpi = 1 bod na bod
    json.dumps(d)


@pytest.mark.skipif(not HAVE_MODELS or not os.path.exists(FONT), reason="chybí modely nebo písmo")
def test_scanned_pdf_word_boxes_land_where_text_was_drawn(tmp_path):
    import pymupdf

    from ocrboy.core import load, pipeline
    img = Image.new("RGB", (1240, 900), "white")                 # 150 dpi, slovo v známém místě
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 34)
    d.text((300, 400), "Kontrolní věta pro smlouvu", font=f, fill="black")
    d.text((300, 480), "Druhý řádek 12345 Praha", font=f, fill="black")
    x0, y0, x1, y1 = d.textbbox((300, 400), "Kontrolní", font=f)
    img = img.rotate(1.5, expand=False, fillcolor="white", resample=Image.BICUBIC)
    png = tmp_path / "sken.png"
    img.save(png)
    doc = pymupdf.open()
    page = doc.new_page(width=700, height=500)
    page.insert_image(pymupdf.Rect(50, 20, 50 + 1240 * 72 / 150, 20 + 900 * 72 / 150), filename=str(png))
    pdf = tmp_path / "sken.pdf"
    doc.save(pdf)
    src = load.load(str(pdf))[0]
    pg, _p = pipeline.run_page(src, pipeline.Engines(profile="rychly"))
    c = contract.page_dict(pg)
    assert c["rozmer"] == [700, 500]
    words = [w for ln in c["radky"] for w in ln["slova"]]
    hit = [w for w in words if w["text"].startswith("Kontrol")]
    assert hit, [w["text"] for w in words]
    bx = hit[0]["box"]
    a = math.radians(1.5)                                         # PIL otáčí proti směru hodinek kolem středu
    dx, dy = (x0 + x1) / 2 - 620, (y0 + y1) / 2 - 450
    ux, uy = 620 + dx * math.cos(a) + dy * math.sin(a), 450 - dx * math.sin(a) + dy * math.cos(a)
    ex, ey = 50 + ux * 72 / 150, 20 + uy * 72 / 150
    cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
    assert abs(cx - ex) < 3 and abs(cy - ey) < 3, (bx, ex, ey)


def test_tool_json_names_verbs_and_contract():
    from ocrboy import __version__, tool
    d = tool.describe()
    assert d["verze"] == __version__ and d["smlouva"] == contract.VERSION
    model = next(v for v in d["slovesa"] if v["id"] == "model")
    assert "--proces" in model["argumenty"] and ".pdf" in model["pripony"]
    json.dumps(d)
