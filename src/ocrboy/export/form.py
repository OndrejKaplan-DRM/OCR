"""Tabulka bez linek (formulář, výplatní páska) jako řady a sloupce podle polohy ve zdroji.

Buňky z rozvržení tu slévaly popisek s hodnotou a řádky různých skupin (popisek a číslo z jiné řady v jedné buňce), kritika 2026-12-10.
Řada = řádky s účařím do 0,9 výšky malých písmen; sloupec = shluk začátků (u čísel přikotvených vpravo konců)."""
from __future__ import annotations

import numpy as np

from ..core import model as M
from . import clean


def lines_of(b: M.Block) -> list[M.Line]:
    return sorted((ln for c in b.cells for ln in c.lines if ln.words), key=lambda ln: (ln.base or ln.box[3], ln.box[0]))


def xh_of(lines: list[M.Line]) -> float:
    return float(np.median([ln.xh or 0.42 * (ln.box[3] - ln.box[1]) for ln in lines])) if lines else 10.0


def rows(b: M.Block) -> list[list[M.Line]]:
    lines = lines_of(b)
    xh = xh_of(lines)
    out: list[list[M.Line]] = []
    for ln in lines:
        base = ln.base or ln.box[3]
        if out and base - float(np.mean([x.base or x.box[3] for x in out[-1]])) <= 0.9 * xh:
            out[-1].append(ln)
        else:
            out.append([ln])
    for r in out:
        r.sort(key=lambda ln: ln.box[0])
    return out


def _x(ln: M.Line) -> float:
    return ln.box[2] if ln.anchor == "r" else ln.box[0]


def grid(b: M.Block) -> list[list[str]]:
    """→ řady textů, každý na místě svého sloupce (prázdné sloupce = prázdný text), pro text s tabulátory."""
    return [[" ".join(clean.text(ln.text) for ln in cell) for cell in r] for r in grid_lines(b)]


def grid_lines(b: M.Block) -> list[list[list[M.Line]]]:
    """→ řady buněk; buňka = řádky zdroje, které padly do jednoho sloupce (pro Excel: nejisté a tučné z jejich slov)."""
    rs = rows(b)
    lines = [ln for r in rs for ln in r]
    if not lines:
        return []
    tol = 1.5 * xh_of(lines)
    xs = sorted(_x(ln) for ln in lines)
    cols: list[list[float]] = [[xs[0]]]
    for x in xs[1:]:
        (cols[-1].append(x) if x - cols[-1][-1] <= tol else cols.append([x]))
    centers = [float(np.median(c)) for c in cols]
    out = []
    for r in rs:
        cells: list[list[M.Line]] = [[] for _ in centers]
        last = -1
        for ln in r:
            k = int(np.argmin([abs(_x(ln) - c) for c in centers]))
            k = max(k, last + 1) if k <= last else k        # dvě položky v jednom sloupci: posunout doprava
            k = min(k, len(centers) - 1)
            cells[k].append(ln)
            last = k
        while cells and not cells[-1]:
            cells.pop()
        out.append(cells)
    return out
