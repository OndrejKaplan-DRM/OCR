"""Půlka listu vzhůru nohama (D-031)."""
from __future__ import annotations

import os
import sys

import numpy as np
import pytest
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ocrboy.core import flip  # noqa: E402

TOP = ["Příliš žluťoučký kůň úpěl ďábelské ódy", "V zahradě rostly modré švestky",
       "Na stole ležela červená jablka", "Večer se nad městem rozsvítila světla"]
BOTTOM = ["Ranní vlak odjíždí přesně v sedm hodin", "Knihovna je otevřena každý všední den",
          "Děti si hrály na písku u řeky", "Zítra bude polojasno a teplo", "Kočka spala na okenním parapetu"]


def test_mirror_rotates_group_about_its_centre():
    boxes = [(0, 0, 50, 10), (10, 100, 90, 120), (20, 200, 60, 220)]
    g = flip.group(boxes, [1, 2])
    out = flip.mirror(boxes, [1, 2], g)
    assert out[0] == boxes[0]
    assert out[1] == (10, 200, 90, 220) and out[2] == (40, 100, 80, 120)


def _page():
    import gen_cases as G
    from PIL import ImageFont
    f = ImageFont.truetype(G.font_path("dejavu", 0), 40)
    top = Image.new("L", (1800, 1100), 250)
    d = ImageDraw.Draw(top)
    for i, t in enumerate(TOP):
        d.text((120, 120 + 110 * i), t, font=f, fill=15)
    bottom = Image.new("L", (1800, 1100), 250)
    d = ImageDraw.Draw(bottom)
    for i, t in enumerate(BOTTOM):
        d.text((120, 120 + 110 * i), t, font=f, fill=15)
    page = Image.new("L", (1800, 2200), 250)
    page.paste(top, (0, 0))
    page.paste(bottom.rotate(180), (0, 1100))
    return np.stack([np.asarray(page)] * 3, axis=2)


@pytest.mark.skipif(not os.path.isdir(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")),
                    reason="bez modelů (python packaging/get_models.py)")
def test_upside_down_half_is_read_in_order():
    from ocrboy.core import load, pipeline
    eng = pipeline.Engines(profile="plny")
    page, _p = pipeline.run_page(load.Source(_page(), 200.0, 0, "obrazek"), eng)
    text = [" ".join(w.text for w in ln.words) for ln in sorted(page.lines, key=lambda ln: ln.box[1])]
    joined = "\n".join(text)
    for t in TOP + BOTTOM:
        assert t in joined, (t, joined)
    order = [next(i for i, ln in enumerate(text) if t in ln) for t in BOTTOM]
    assert order == sorted(order), text                     # otočená půlka se čte shora dolů jako ležící správně
    assert any("vzhůru nohama" in k for k in page.prep["kroky"])
