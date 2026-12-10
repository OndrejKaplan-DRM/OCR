"""Čárka nad i podle četnosti slov v drobném písmu (D-032)."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from ocrboy.core import accents  # noqa: E402
from ocrboy.core import model as M  # noqa: E402


def _page(*texts: str) -> M.Page:
    page = M.Page(0, 1000, 1000, 100.0)
    words = []
    for t in texts:
        chars = [M.Char(c, (10 * i, 0, 10 * i + 9, 20)) for i, c in enumerate(t)]
        words.append(M.Word(t, (0, 0, 10 * len(t), 20), chars))
    page.lines.append(M.Line((0, 0, 500, 20), words))
    return page


def test_small_print_takes_much_more_frequent_variant():
    page = _page("Přijmení", "Misto", "nyni", "víz")
    assert accents.apply(page, 8.0) == 4
    assert [w.text for w in page.lines[0].words] == ["Příjmení", "Místo", "nyní", "viz"]
    assert all(not w.unsure for w in page.lines[0].words)


def test_more_frequent_original_is_kept():
    page = _page("děti")                                    # „děti“ je častější než „dětí“: beze změny, bez příznaku
    accents.apply(page, 8.0)
    assert page.lines[0].words[0].text == "děti" and not page.lines[0].words[0].unsure


def test_large_print_is_left_alone():
    page = _page("poučeni", "Misto")                        # čárku při větším písmu motory vidí: tvar se nemění
    assert accents.apply(page, 28.0) == 0
    assert [w.text for w in page.lines[0].words] == ["poučeni", "Misto"]


def test_source_height_from_prep_info():
    assert abs(accents.source_height({"vyska_tahu": 30, "meritko": 3.556}) - 8.44) < 0.01
    assert accents.source_height({}) == 0.0


def test_hyphenated_fragment_is_left_alone():
    page = _page("výcho-")
    page.lines.append(_page("zímu", "Misto").lines[0])
    accents.apply(page, 8.0)
    assert [w.text for w in page.lines[1].words] == ["zímu", "Místo"]
