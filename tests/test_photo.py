"""Fotky listů: narovnání prohnutých řádků (D-030) a pojistky narovnání listu (fotky A4 2026-12-10)."""
from __future__ import annotations

import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ocrboy.core import dewarp, prep  # noqa: E402

WORDS = "Příliš žluťoučký kůň úpěl ďábelské ódy a v zahradě rostly modré švestky i červená jablka".split()


def _page(w=2400, h=3200, size=34):
    import gen_cases as G
    from PIL import ImageFont
    f = ImageFont.truetype(G.font_path("dejavu", 0), size)
    im = Image.new("L", (w, h), 245)
    d = ImageDraw.Draw(im)
    for i, y in enumerate(range(200, h - 200, 70)):
        words = (WORDS[i % 5:] + WORDS)[:14]
        d.text((150, y), " ".join(words), font=f, fill=20)
    return np.asarray(im)


def _bend(gray, top_deg=-2.0, bottom_deg=1.5):
    """Sklon řádků plynule od top_deg nahoře do bottom_deg dole (jako prohnutý list na fotce)."""
    h, w = gray.shape
    yy = np.arange(h, dtype=np.float32)
    s = np.tan(np.radians(top_deg + (bottom_deg - top_deg) * yy / h)).astype(np.float32)
    xs = np.arange(w, dtype=np.float32) - w / 2
    map_x = np.broadcast_to(np.arange(w, dtype=np.float32), (h, w)).copy()
    map_y = (yy[:, None] - s[:, None] * xs[None, :]).astype(np.float32)
    return cv2.remap(gray, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def test_bent_lines_are_straightened():
    bent = _bend(_page())
    ch = prep.char_height(bent)
    f = dewarp.slope_field(dewarp.line_slopes(bent, ch))
    assert f is not None and f[1] > 2.5                       # prohnutí změřeno (3,5° rozdíl)
    g2, _c2, spread, _par = dewarp.straighten_lines(bent, np.dstack([bent] * 3), ch)
    f2 = dewarp.slope_field(dewarp.line_slopes(g2, ch))
    assert f2 is None or f2[1] < 0.6                         # po narovnání řádky vodorovně


def test_straight_page_is_left_alone():
    g = _page()
    assert dewarp.straighten_lines(g, np.dstack([g] * 3), prep.char_height(g)) is None


def test_sheet_that_cuts_text_is_rejected():
    g = _page()
    rgb = np.dstack([g] * 3)
    h, w = g.shape
    flat = rgb[: h // 2]                                        # „list“ = horní polovina stránky, dole zůstal text

    def back(x, y):
        return float(x), float(y)
    assert prep._bad_sheet(rgb, flat, back) == "nezahrnuje celý text"
    whole = rgb.copy()
    assert prep._bad_sheet(rgb, whole, back) == ""


def test_sheet_that_tilts_text_is_rejected():
    g = _page()
    rgb = np.dstack([g] * 3)
    tilted = prep.rotate(rgb, 12, (255, 255, 255))                               # narovnání, které text zkosí o 12°
    assert not prep._straight_text(rgb, tilted)
    assert prep._straight_text(prep.rotate(rgb, 2, (255, 255, 255)), rgb)       # narovnání, které sklon zlepší
