"""Číslice bez čtení písmen (core/digits.py): písmena místo číslic v poli hodnoty, čárka a tečka podle tvaru."""
from __future__ import annotations

import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from ocrboy.core import digits  # noqa: E402
from ocrboy.core import model as M  # noqa: E402


def _line(*texts, box=(0, 0, 100, 40)):
    ws = [M.Word(t, box, [M.Char(c, box) for c in t]) for t in texts]
    return M.Line(box, ws)


def test_lone_o_is_zero_only_in_value_slot():
    p = M.Page(0, 100, 100, 300)
    p.lines = [_line("Srážky", "o"), _line("zvýšení", "o", "5", "%"), _line("mluvit", "o", "tom"),
               _line("Dovolená", "Oh.", "o"), _line("platnost", "od", "1.", "1."), _line("Svátky", "od.", "o")]
    digits.lookalike_values(p)
    txt = [ln.text for ln in p.lines]
    assert txt == ["Srážky 0", "zvýšení o 5 %", "mluvit o tom", "Dovolená 0h. 0", "platnost od 1. 1.", "Svátky 0d. 0"]
    assert p.lines[0].words[1].unsure and not p.lines[1].words[1].unsure


def test_lone_l_at_line_end_is_flagged_not_changed():
    p = M.Page(0, 100, 100, 300)
    p.lines = [_line("Odvody", "l"), _line("l", "litr")]
    digits.lookalike_values(p)
    assert p.lines[0].text == "Odvody l" and p.lines[0].words[1].unsure
    assert not any(w.unsure for w in p.lines[1].words)


def _draw(mark: str, family: str = "sans") -> tuple[np.ndarray, M.Line]:
    """„7,5“ / „7.5“ skutečným písmem (jako na páskách); obdélníky číslic podle inkoustu, interpunkce mezi nimi."""
    from PIL import Image, ImageDraw, ImageFont
    sys.path.insert(0, HERE)
    import gen_cases as G
    font = ImageFont.truetype(G.font_path(family, 0), 40)
    im = Image.new("L", (220, 90), 255)
    d = ImageDraw.Draw(im)
    x = 20
    boxes = []
    for c in ("7", mark, "5"):
        bb = d.textbbox((x, 20), c, font=font)
        d.text((x, 20), c, font=font, fill=0)
        boxes.append(bb)
        x = bb[2] + 3
    chars = [M.Char(c, tuple(int(v) for v in bb)) for c, bb in zip("7.5", boxes)]
    ln = M.Line((15, 15, x + 5, 80), [M.Word("7.5", (20, 20, x, 70), chars)])
    return np.asarray(im).copy(), ln


@pytest.mark.parametrize("family", ["sans", "serif"])
def test_depth_separates_comma_and_dot(family):
    for mark, ok in ((",", lambda d: d >= digits.COMMA + 0.05), (".", lambda d: d < digits.COMMA - 0.04)):
        img, ln = _draw(mark, family)
        cs = ln.words[0].chars
        assert ok(digits.punct_depth(img, ln, cs[0].box, cs[2].box)), (family, mark)


def test_comma_read_as_dot_is_fixed_by_shape_and_flagged():
    img, ln = _draw(",")
    p = M.Page(0, 200, 80, 300)
    p.lines = [ln]
    assert digits.decimal_shape(p, img) == 1
    assert ln.words[0].text == "7,5" and ln.words[0].unsure


def test_real_dot_stays():
    img, ln = _draw(".")
    p = M.Page(0, 200, 80, 300)
    p.lines = [ln]
    assert digits.decimal_shape(p, img) == 0 and ln.words[0].text == "7.5" and not ln.words[0].unsure


def test_dictionary_never_turns_digit_disagreement_into_letter():
    from ocrboy.core import vote
    w = M.Word("l", (0, 0, 1, 1), [M.Char("l", (0, 0, 1, 1), M.UNSURE, [("1", 0.4)])])
    vote._dictionary(w, lambda t: True)
    assert w.chars[0].state == M.UNSURE                      # „Page l|1“: rozhodnout nesmí slovník
    w = M.Word("P", (0, 0, 1, 1), [M.Char("P", (0, 0, 1, 1), M.ONE)])
    vote._dictionary(w, lambda t: True)
    assert w.chars[0].state == M.ONE                         # osamocené písmeno jen u jednoho motoru zůstává nejisté


def test_cell_read_only_by_engine_b_is_kept_and_flagged():
    from ocrboy.core import pipeline, vote
    from ocrboy.core.eng_pp import PChar, PRead
    rb = PRead("990", [PChar(c, 1.0, 10 * i, 10 * i + 9) for i, c in enumerate("990")], 1.0)
    assert pipeline.only_b([], rb) and not pipeline.only_b([], PRead("|", [PChar("|", 0.9, 0, 3)], 0.9))
    words = vote.single_b(rb, 40, None, sure=2.0, sure_digit=2.0)
    assert [w.text for w in words] == ["990"] and all(w.unsure for w in words)


def test_zero_read_as_letter_o_by_one_engine_is_zero_in_number():
    """PP-OCR čte nulu jako o/O; v čísle (a samostatně, kde nejde o předložku „o“) rozhodne 0 bez označení."""
    from ocrboy.core import model as M
    from ocrboy.core import vote

    def word(text, abs_):
        chars = [M.Char(c, (i * 10, 0, i * 10 + 9, 20), M.UNSURE if ab else M.OK, [], ab) for i, (c, ab) in enumerate(zip(text, abs_))]
        return M.Word(text, (0, 0, 10 * len(text), 20), chars)
    w1 = word("1o,00", ["", "0|o", "", "", ""])
    w2 = word("o", ["0|o"])
    w3 = word("výpočtu", [""] * 7)
    w4 = word("o", ["0|o"])
    w5 = word("|", ["||∅"])
    out = vote._numeric_zero([w1, w2, w5, w4, w3])
    assert out[0].text == "10,00" and not out[0].unsure
    assert out[1].text == "o" and out[1].unsure                # samotný znak: ke kontrole („0“ místo dvoumístného čísla by prošlo)
    assert any(w.text == "|" for w in out) != vote.DROP_BAR      # zbytek linky: zatím zůstává (DROP_BAR, měření 2026-12-10)
    o = next(w for w in out[2:] if w.text == "o")
    assert o.unsure                                              # předložka před slovem: neměnit, nechat ke kontrole


def test_lone_zero_only_when_safe():
    from ocrboy.core import model as M
    from ocrboy.core import vote

    def word(t, ab=""):
        return M.Word(t, (0, 0, 10, 20), [M.Char(c, (0, 0, 10, 20), M.UNSURE if ab else M.OK, [], ab) for c in t])
    ws = [word("Vady"), word("o", "0|o"), word("Opravy"), word("o", "0|o"), word("výpočtu"), word("12"), word("O", "0|O")]
    vote.lone_zero(ws)
    assert ws[1].text == "0" and not ws[1].unsure            # „Vady 0 Opravy“: nula
    assert ws[3].text == "o" and ws[3].unsure                # „o výpočtu“: předložka zůstává ke kontrole
    assert ws[6].text == "O" and ws[6].unsure                # hned za číslem: možná část čísla
