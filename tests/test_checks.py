"""Kontroly bez čtení písmen (součty, kontrolní číslice, data), barevný inkoust a typografie řádků – bez motorů."""
from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from ocrboy.core import checks, sums, typo  # noqa: E402
from ocrboy.core import model as M  # noqa: E402


def _word(text, x0, y0, x1, y1, state=M.OK):
    return M.Word(text, (x0, y0, x1, y1), [M.Char(c, (x0, y0, x1, y1), state) for c in text])


def _line(words, base):
    ln = M.Line((min(w.box[0] for w in words), min(w.box[1] for w in words), max(w.box[2] for w in words),
                 max(w.box[3] for w in words)), words)
    ln.base, ln.xh = base, 20.0
    return ln


def test_identifier_checksums():
    assert sums.ico_ok("00064165") and not sums.ico_ok("00064166")
    assert sums.account_ok("19", "2000145399") and not sums.account_ok("19", "2000145398")   # vzor ČNB
    assert sums.iban_ok("CZ65 0800 0000 1920 0014 5399") and not sums.iban_ok("CZ65 0800 0000 1920 0014 5398")
    a, b = "780101", "123"
    b += str(int(a + b) % 11 % 10)
    assert sums.rc_ok(a, b) and not sums.rc_ok(a, b[:-1] + str((int(b[-1]) + 1) % 10))


def test_table_sum_confirms_unsure_digit_and_bad_date_is_flagged():
    page = M.Page(0, 1000, 1000, 300)
    page.lines = [
        _line([_word("Srážky", 50, 80, 200, 100), _word("2", 700, 80, 720, 100), _word("128", 730, 80, 790, 100)], 100),
        _line([_word("588", 730, 130, 790, 150, M.UNSURE)], 150),
        _line([_word("150", 730, 180, 790, 200)], 200),
        _line([_word("1", 710, 230, 720, 250), _word("390", 730, 230, 790, 250)], 250),
        _line([_word("Datum", 50, 300, 160, 320), _word("31.02.2025", 180, 300, 380, 320)], 320),
        _line([_word("Účet", 50, 350, 140, 370), _word("19-2000145399/0800", 160, 350, 520, 370)], 370),
        _line([_word("zákon", 50, 400, 160, 420), _word("č.", 170, 400, 200, 420), _word("89/2012", 210, 400, 360, 420)], 420),
    ]
    res = sums.apply(page)
    kinds = {(r["druh"], r["ok"]) for r in res}
    assert ("součet", True) in kinds
    assert page.lines[1].words[0].chars[0].state == M.VOTED          # 588 potvrdil součet 2 128 = 588 + 150 + 1 390
    assert ("datum", False) in kinds and page.lines[4].words[1].unsure
    assert ("účet", True) in kinds
    assert not any(r["druh"] in ("účet", "měsíc") and not r["ok"] for r in res)   # 89/2012 není účet ani měsíc


def test_color_mask_ignores_bluish_black_text_and_highlighter():
    """Namodralý černý text skenu (2026-12-08 se mazal jako razítko) a žlutý zvýrazňovač nejsou barevný inkoust."""
    px = np.array([[[30, 40, 80], [40, 60, 160], [250, 230, 80], [200, 40, 60], [60, 60, 60]]], np.uint8)
    m = checks.color_mask(px)[0] > 0
    assert list(m) == [False, True, False, True, False]


def test_line_metrics_round_glyphs_and_classes():
    """Účaří a výška malých písmen ze spojitých tahů: samotná nula (obdélník motoru jen kolem otvoru) i běžný text."""
    from PIL import Image, ImageDraw, ImageFont

    import gen_cases as G
    f = ImageFont.truetype(G.font_path("sans", 0), 40)
    im = Image.new("L", (900, 120), 255)
    d = ImageDraw.Draw(im)
    d.text((20, 30), "Čerpání dovolené mzda", font=f, fill=0)
    d.text((700, 30), "0", font=f, fill=0)
    g = np.asarray(im)
    ys = np.flatnonzero((g[:, 20:600] < 128).any(axis=1))
    m_text = typo.line_metrics(g, (20, int(ys.min()), 600, int(ys.max()) + 1), "Čerpání dovolené mzda")
    xs = np.flatnonzero((g[:, 690:760] < 128).any(axis=0)) + 690
    zy = np.flatnonzero((g[:, 690:760] < 128).any(axis=1))
    zh, zw = int(zy.max() - zy.min()), int(xs.max() - xs.min())
    hole = (int(xs.min()) + zw // 3, int(zy.min()) + zh // 6, int(xs.max()) - zw // 3, int(zy.max()) - zh // 6)  # otvor nuly
    m_zero = typo.line_metrics(g, hole, "0")
    assert m_text and m_zero
    assert abs(m_text[0] - m_zero[0]) <= 2                             # stejné účaří
    xh = f.getbbox("x")[3] - f.getbbox("x")[1]
    assert abs(m_text[1] - xh) <= 3 and m_text[4]
    assert typo.size_classes([(20.0, 50), (20.6, 40), (21.5, 30), (30.0, 12), (12.0, 3)]) == [
        typo.size_classes([(20.0, 50), (20.6, 40), (21.5, 30)])[0], 30.0]
