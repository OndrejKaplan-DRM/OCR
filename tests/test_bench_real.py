"""Měřicí kód pro skutečné dokumenty se ověřuje na vymyšleném případu, který člověk zkontroluje (lekce STANDARDS 2026-12-08)."""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import bench_real as B  # noqa: E402
from ocrboy.core import model as M  # noqa: E402


def _page(lines: list[list[tuple[str, bool]]], flagged_lines=()) -> M.Page:
    page = M.Page(0, 100, 100, 300)
    for k, ws in enumerate(lines):
        words = []
        for text, unsure in ws:
            st = M.UNSURE if unsure else M.OK
            words.append(M.Word(text, (0, 0, 1, 1), [M.Char(c, (0, 0, 1, 1), st) for c in text]))
        ln = M.Line((0, 0, 1, 1), words)
        if k in flagged_lines:
            ln.flags.append("chybi")
        page.lines.append(ln)
    return page


def test_tokens_shared_normalization():
    tok = lambda s: [t for t, _f in B.flagged_tokens(s, [False] * len(s))]  # noqa: E731
    assert tok("Hrubá mzda 15 987") == ["Hrubá", "mzda", "15987"]
    assert tok("Pracovní fond 8 d  0 h.") == ["Pracovní", "fond", "8d", "0h."]
    assert tok("Nemoc 0 / 0 | x") == ["Nemoc", "0/0", "x"]
    assert tok("Letošní 77,0…") == ["Letošní", "77,0"]


def test_layout_does_not_count_and_flags_decide_silence():
    truth = "Skupina | 74 || Pracovní fond | 8 d\nTarif | 15 700"
    truth = "\n".join(" ".join(c.strip() for g in ln.split("||") for c in g.split("|")) for ln in truth.splitlines())
    # stejná slova, jiné řádky (formulář se rozpadl) → žádná chyba
    ok = _page([[("Skupina", False)], [("74", False), ("Pracovní", False)], [("fond", False), ("8", False), ("d", False)],
                [("Tarif", False), ("15", False), ("700", False)]])
    r = B.token_errors(truth, ok)
    assert (r["znaku"], r["chyb"], r["tichych"]) == (len("Skupina74Pracovnífond8dTarif15700"), 0, 0)
    # nula jako písmeno o, neoznačená = 1 tichá chyba čísla; označená = chyba, ale ne tichá
    bad = _page([[("Skupina", False), ("74", False)], [("Pracovní", False), ("fond", False), ("8", False), ("d", False)],
                 [("Tarif", False), ("15", False), ("7o0", False)]])
    r = B.token_errors(truth, bad)
    assert (r["chyb"], r["tichych"], r["cisel_tichych"]) == (1, 1, 1)
    marked = _page([[("Skupina", False), ("74", False)], [("Pracovní", False), ("fond", False), ("8", False), ("d", False)],
                    [("Tarif", False), ("15", False), ("7o0", True)]])
    r = B.token_errors(truth, marked)
    assert (r["chyb"], r["tichych"]) == (1, 0)


def test_missing_extra_and_optional_cut_words():
    truth = "Čistá mzda 9 724\nSrážky 0"
    out = _page([[("Čistá", False), ("mzda", False), ("9", False), ("724", False)], [("Srážky", False), ("o", False)],
                 [("sledky", False)]])
    r = B.token_errors(truth, out, optional=["sledky"])
    assert (r["chyb"], r["tichych"], r["znaku_navic"]) == (1, 1, 0)      # 0 → o, useknuté „sledky“ se nepočítá
    r = B.token_errors(truth, out)
    assert r["znaku_navic"] == 6


def test_read_grid_pairs_kind_and_optional(tmp_path):
    p = tmp_path / "x_s1.grid"
    p.write_text("# druh: foto\n# nejisté: sledky\nFirma s.r.o.\nJméno | Jan || Období | 6/2025\n", encoding="utf-8")
    opt: list = []
    text, pairs, groups, kind = B.read_grid(str(p), opt)
    assert kind == "foto" and opt == ["sledky"]
    assert pairs == [("Jméno", ["Jan"]), ("Období", ["6/2025"])]
    assert groups == ["Firma s.r.o.", "Jméno Jan", "Období 6/2025"]
    assert B.pair_in_line("Období", ["6/2025"], "xx Období 6 / 2025") and not B.pair_in_line("Jméno", ["Jan"], "Jan Jméno")
    assert B.pair_in_cells("Hrubá mzda", ["11 000"], ["Hrubá mzda", None, 11000])
    assert not B.pair_in_cells("Hrubá mzda", ["11 000"], ["Hrubá mzda", "11 000"])   # číslo jako text v Excelu neplatí
