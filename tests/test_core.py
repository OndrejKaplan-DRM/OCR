"""Jádro bez motorů (rychlé) a s motory (potřebuje models/; bez nich se přeskočí)."""
from __future__ import annotations

import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from ocrboy import paths  # noqa: E402
from ocrboy.core import checks, layout, vote  # noqa: E402
from ocrboy.core import model as M  # noqa: E402
from ocrboy.export import clean  # noqa: E402

HAVE_MODELS = os.path.exists(os.path.join(paths.models_dir(), "paddle", "latin_rec.onnx"))
needs_models = pytest.mark.skipif(not HAVE_MODELS, reason="chybí modely: python packaging/get_models.py")


def test_join_lines_dehyphenates_only_lowercase_continuation():
    assert M.join_lines(["Smluvní strany se do-", "hodly na ceně."]) == "Smluvní strany se dohodly na ceně."
    assert M.join_lines(["česko-", "Slovenská federace"]) == "česko- Slovenská federace"
    assert M.join_lines(["první řádek", "", "druhý"]) == "první řádek druhý"


def test_clean_removes_xml_forbidden_and_keeps_czech():
    s = "Příliš\x0b žluťoučký\x00 kůň￾ ﬁnále"
    assert clean.text(s) == "Příliš žluťoučký kůň finále"
    assert clean.text("č") == "č"                        # NFC: c + háček → č


@pytest.mark.parametrize("s,v", [("148 390,50", 148390.5), ("7", 7.0), ("-3,25", -3.25), ("0,5", 0.5), ("1 000", 1000.0),
                                 ("0123", None), ("12. 3. 2026", None), ("A4", None), ("1234567890123456", None),
                                 ("+420 777 123 456", None), ("1,2,3", None)])
def test_czech_numbers_for_excel(s, v):
    assert clean.number(s) == v


def _tok(c, p=0.95, x=0, alts=()):
    return vote.Tok(c, p, (x, 0, x + 10, 30), list(alts))


def test_vote_agreement_and_digit_disagreement_stays_unsure():
    c, st, _ = vote.decide(_tok("a"), _tok("a"))
    assert (c, st) == ("a", M.OK)
    c, st, _ = vote.decide(_tok("3"), _tok("8", alts=[("3", 0.3)]))
    assert st == M.UNSURE                                     # číslice se nikdy nerozhodují potichu


def test_vote_symbol_prefers_engine_b_with_support():
    # Tesseract „%“, PP „°“ s podporou: bez naučených dvojic rozhodnou váhy, ale bez podpory obou motorů zůstane nejisté
    vote._PAIRS = {}
    c, st, _ = vote.decide(_tok("%", 0.9), _tok("°", 0.95))
    assert st == M.UNSURE and c == "°"
    vote._PAIRS = None


def test_caron_split_by_engine_b_is_merged():
    from ocrboy.core.eng_pp import PChar, PRead
    r = PRead("uved'te", [PChar(c, 0.9, i * 10, i * 10 + 9) for i, c in enumerate("uved'te")], 0.9)
    assert "".join(t.c for t in vote.tokens_b(r, 30)) == "uveďte"


def test_align_handles_insertion():
    a = [_tok(c, x=i * 10) for i, c in enumerate("bez DPH")]
    b = [_tok(c, x=i * 10) for i, c in enumerate("bezDPH")]
    pairs = vote.align(a, b, 10)
    assert sum(1 for x, y in pairs if x is not None and y is None) == 1


def test_ruled_table_grid_with_merged_cell():
    # mřížka 3 × 3, v prvním řádku chybí svislá linka mezi sloupci 1 a 2 → sloučená buňka
    hs = [(0, y, 300, y + 2) for y in (0, 100, 200, 300)]
    vs = [(0, 0, 2, 300), (300, 0, 302, 300), (100, 100, 102, 300), (200, 0, 202, 300)]
    t = layout.ruled_tables(hs, vs, 40)[0]
    cells = layout.grid_cells(t, 40)
    first = [c for c in cells if c.r == 0]
    assert len(t["ys"]) == 4 and len(t["xs"]) == 4
    assert any(c.cs == 2 for c in first)


def test_glyph_count_on_rendered_line():
    from PIL import Image, ImageDraw, ImageFont
    import gen_cases as G
    f = ImageFont.truetype(G.font_path("sans", 0), 40)
    s = "Příliš žluťoučký kůň úpěl 123"
    im = Image.new("L", (int(f.getlength(s)) + 20, 60), 255)
    ImageDraw.Draw(im).text((10, 5), s, font=f, fill=0)
    n = checks.glyph_count(np.asarray(im))
    assert abs(n - len(s.replace(" ", ""))) <= 2


def test_checkbox_detection():
    g = np.full((200, 400), 255, np.uint8)
    import cv2
    cv2.rectangle(g, (20, 20), (60, 60), 0, 3)
    cv2.rectangle(g, (120, 20), (160, 60), 0, 3)
    cv2.line(g, (126, 40), (136, 54), 0, 4)
    cv2.line(g, (136, 54), (156, 26), 0, 4)
    found = sorted(checks.checkboxes(g, 32))
    assert [on for _b, on in found] == [False, True]


@needs_models
def test_pipeline_reads_clean_letter_and_flags_little():
    import gen_cases as G
    import metrics

    from ocrboy.core import load, pipeline
    img, truth, _e = G.make("dopis", "sans", "cisty")
    eng = pipeline.Engines()
    try:
        page, _p = pipeline.run_page(load.Source(np.asarray(img), 0, 0, "test"), eng)
    finally:
        eng.close()
    r = metrics.evaluate(truth, page)
    assert r["chyb"] / r["znaku"] < 0.005
    assert r["tichych"] <= 2
    assert r["slov_oznac"] / max(1, r["slov"]) < 0.06
    assert r["cisel_ok"] == r["cisel"]
    assert any(b.kind == "image" and b.role == "stamp" for b in page.blocks)


@needs_models
def test_fast_profile_reads_letter_faster_and_upside_down_page_via_osd():
    """Rychlý profil (D-022): stejný dopis skoro stejně dobře a rychleji; otočenou stránku pozná podle shody motorů."""
    import time

    import gen_cases as G
    import metrics

    from ocrboy.core import load, pipeline
    img, truth, _e = G.make("dopis", "sans", "cisty")
    arr = np.asarray(img)
    eng = pipeline.Engines(profile="rychly")
    try:
        assert eng.info()["profil"] == "rychly"
        t = time.perf_counter()
        page, _p = pipeline.run_page(load.Source(arr, 0, 0, "test"), eng)
        fast_s = time.perf_counter() - t
        flipped, _p = pipeline.run_page(load.Source(np.ascontiguousarray(arr[::-1, ::-1]), 0, 0, "test"), eng)
    finally:
        eng.close()
    r = metrics.evaluate(truth, page)
    assert r["chyb"] / r["znaku"] < 0.01
    assert r["cisel_ok"] == r["cisel"]
    assert fast_s < 30
    rf = metrics.evaluate(truth, flipped)
    assert flipped.prep["osd"][0] == 180 and rf["chyb"] / rf["znaku"] < 0.02


def test_char_height_ignores_speckles():
    """Kopie kopie: tisíce teček šumu nesmí určit měřítko (měření 2: 4 body místo ~17, stránka nepřečtena)."""
    from PIL import Image, ImageDraw, ImageFont

    from ocrboy.core import prep
    import gen_cases as G
    f = ImageFont.truetype(G.font_path("sans", 0), 40)
    im = Image.new("L", (1600, 1200), 255)
    d = ImageDraw.Draw(im)
    for k in range(12):
        d.text((50, 50 + k * 80), "Příliš žluťoučký kůň úpěl ďábelské ódy 123", font=f, fill=0)
    a = np.asarray(im).copy()
    rng = np.random.default_rng(1)
    ys, xs = rng.integers(0, 1198, 6000), rng.integers(0, 1598, 6000)
    for y, x in zip(ys, xs):
        a[y:y + 3, x:x + 3] = 0
    ch = prep.char_height(a)
    assert ch is not None and ch >= 20


def test_vote_micro_and_decimal_comma():
    """Měření 3 (laboratoř): µ z motoru B je symbol (ne písmeno s diakritikou), čárka mezi číslicemi vidělá jen B se vloží
    a označí, pomlčky různé délky v rozsahu dají en dash."""
    assert vote.cls("µ") == "sym"
    c, st, _ = vote.decide(None, _tok(",", 0.9), between_digits=True)
    assert c == "," and st == M.UNSURE
    c, st, _ = vote.decide(_tok("—"), _tok("–"))
    assert c == "–" and st == M.VOTED


def test_vote_keeps_date_space_after_dot_but_not_after_decimal_comma():
    """„20. 4. 2025“: mezera za tečkou, kterou viděl jen jeden motor, zůstane, když je v obraze (2026-12-09: dřív se
    mazala vždy a z data bylo „20.4.2025“); „39, 90“ s desetinnou čárkou se slije vždy (D-012)."""
    def chars(s, gap_after_sep):
        out, x = [], 0
        for c in s:
            if c == " ":
                out.append(M.Char(" ", (x, 0, x, 30), M.VOTED))
                x += gap_after_sep
                continue
            out.append(M.Char(c, (x, 0, x + 18, 30)))
            x += 20
        return out
    d = chars("20. 4", 12)
    vote._spaces_from_image(d, 20)
    assert "".join(c.c for c in d) == "20. 4"
    n = chars("39, 90", 12)
    vote._spaces_from_image(n, 20)
    assert "".join(c.c for c in n) == "39,90"
