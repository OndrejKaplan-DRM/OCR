"""Svědci napříč dokumentem (krok A): opakování, RČ proti datu narození, VIN."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ocrboy.core import model as M  # noqa: E402
from ocrboy.core import witness  # noqa: E402


def _w(text, states=None):
    st = states or [M.OK] * len(text)
    return M.Word(text, (0, 0, 10, 10), [M.Char(c, (0, 0, 1, 1), s) for c, s in zip(text, st)])


def _page(i, *lines):
    p = M.Page(i, 100, 100, 300.0)
    p.lines = [M.Line((0, 0, 10, 10), [_w(t) if isinstance(t, str) else t for t in ln]) for ln in lines]
    return p


def test_template_word_fixed_by_other_pages_when_unsure():
    odd = _w("Misto", [M.OK, M.UNSURE, M.OK, M.OK, M.OK])
    doc = M.Document("x", [_page(0, ["Místo"]), _page(1, ["Místo"]), _page(2, [odd])])
    assert witness.document(doc) == 1
    assert odd.text == "Místo" and odd.chars[1].state == M.VOTED and "2×" in odd.note


def test_digits_never_fixed_silently():
    odd = _w("1S94513")
    doc = M.Document("x", [_page(0, ["1S94518"]), _page(1, ["1S94518"]), _page(2, [odd])])
    witness.document(doc)
    assert odd.text == "1S94513" and odd.chars[-1].state == M.UNSURE


def test_two_valid_sure_words_are_not_rewritten():
    odd = _w("strana")
    doc = M.Document("x", [_page(0, ["strany"]), _page(1, ["strany"]), _page(2, [odd])])
    witness.document(doc)
    assert odd.text == "strana"                          # pár a/y není záměna při čtení


def test_rc_confirms_birth_date_and_flags_one_digit_mismatch():
    p = _page(0, ["Datum", "narození", "12.11.1939"], ["RČ", "391112/010"])
    f = witness.page(p)
    assert f and f[0]["ok"]
    p2 = _page(0, ["Datum", "narození", "12.11.1938"], ["RČ", "391112/010"])
    f2 = witness.page(p2)
    assert f2 and not f2[0]["ok"]
    assert any(ch.state == M.UNSURE for w in p2.lines[0].words for ch in w.chars)


def test_vin_with_letter_o_is_flagged():
    p = _page(0, ["VIN", "TMBDN11UX2O6G8701"])
    f = witness.page(p)
    assert f and not f[0]["ok"]
    assert p.lines[0].words[1].chars["TMBDN11UX2O6G8701".index("O")].state == M.UNSURE


def test_case_from_neighbour_is_only_a_proposal():
    from ocrboy.core import context
    w = _w("části")
    p = _page(0, ["měkkých", w])
    assert context.apply(p) == 1
    assert w.text == "části" and w.chars[-1].state == M.UNSURE and w.chars[-1].alts[0][0] == "í"
    assert context.apply(_page(0, ["obě", _w("části")])) == 0
