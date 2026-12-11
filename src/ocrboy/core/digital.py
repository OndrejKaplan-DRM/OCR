"""Digitální stránka PDF bez OCR (D-026): text, velikost, tučnost a linky z vrstvy PDF, rozvržení a kontroly jako u skenu.

Průběh hlásí stejné kroky jako čtení obrazu (okno je kreslí), jen bez motorů: řádky jsou hned hotové a jisté."""
from __future__ import annotations

import time

import cv2
import numpy as np

from . import layout, load, prep, sums, typo
from . import model as M
from .checks import Mark


def _inside(ln: M.Line, box) -> bool:
    cx, cy = (ln.box[0] + ln.box[2]) / 2, (ln.box[1] + ln.box[3]) / 2
    return box[0] <= cx <= box[2] and box[1] <= cy <= box[3]


def _restore(page: M.Page, exact: dict) -> None:
    """Rozvržení skládá řádky znovu (řada formuláře, buňky tabulky): účaří a velikost nových řádků z jejich slov.
    Velikost = převládající velikost znaků řádku, ne nejvyšší (horní index m² řádek nezvětší)."""
    for ln in page.lines:
        got = [(exact[id(w)], len(w.text)) for w in ln.words if id(w) in exact]
        if not got or ln.xh:
            continue
        weight: dict = {}
        for (_b, xh, size), n in got:
            weight[(xh, size)] = weight.get((xh, size), 0) + n
        ln.xh, ln.size = max(weight, key=weight.get)
        ln.base = int(np.median([b for (b, xh, _s), _n in got if xh == ln.xh]))


def run_page(src: load.Source, say=None) -> tuple[M.Page, prep.Prepared]:
    t0 = time.perf_counter()
    say = say or (lambda *_a, **_k: None)
    lay = src.layer or {}
    gray = cv2.cvtColor(src.rgb, cv2.COLOR_RGB2GRAY)
    info = {"kroky": ["textová vrstva PDF (přesný text, bez OCR)"], "zdroj": "vrstva", "sklon": 0.0,
            "pisma": lay.get("pisma", []), "geom": [], "body": dict(src.info.get("body", {}), dpi=src.dpi)}
    p = prep.Prepared(src.rgb, gray, src.dpi, info)
    say("upraveno", obraz=p.rgb, kroky=list(info["kroky"]), sklon=0.0)
    figs = lay.get("figures", [])
    hs = [h for h in lay.get("hs", []) if not any(_inside(M.Line(h), f) for f in figs)]
    vs = [v for v in lay.get("vs", []) if not any(_inside(M.Line(v), f) for f in figs)]
    marks = [Mark(tuple(f), "figure") for f in figs]
    say("znacky", znacky=[[*m.box, m.role] for m in marks], linky=[list(r) for r in hs + vs], policka=[])
    page = M.Page(src.index, gray.shape[1], gray.shape[0], src.dpi, prep=info)
    page.lines = list(lay.get("lines", []))          # i text přes obrázek (nadpis na fotce) je skutečný text stránky
    say("radky", boxy=[list(ln.box) for ln in page.lines])
    for k, ln in enumerate(page.lines):
        say("hlas", i=k, slova=[[w.text, list(w.box), False] for w in ln.words], n=ln.n_chars, ink=ln.ink, flag="")
    if lay.get("svisle"):
        page.flags.append(f"svislý nebo šikmý text z PDF vynechán: {lay['svisle']} řádků")
    t = time.perf_counter()
    exact = {id(w): (ln.base, ln.xh, ln.size) for ln in page.lines for w in ln.words}
    page.blocks = layout.build(page, hs, vs, marks)
    _restore(page, exact)
    page.rules = [list(map(int, r)) for r in hs + vs]
    page.marks = [{"box": list(map(int, m.box)), "role": m.role} for m in marks]
    typo.exact(page)
    sums.apply(page, mark=False)                  # nesedící IBAN nebo datum je chyba dokumentu: poznámka, ne „ke kontrole“
    say("kontroly", kontroly=page.checks)
    say("rozvrzeni", voditka=page.guides, bloky=[[b.kind, *b.box] for b in page.blocks],
        bunky=[list(c.box) for b in page.blocks if b.kind == "table" for c in b.cells])
    page.times = {"vrstva": round(t - t0, 2), "rozvržení": round(time.perf_counter() - t, 2)}
    page.stats = M.page_stats(page)
    page.stats["shoda"] = 1.0
    return page, p
