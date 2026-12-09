"""Číslice bez čtení písmen: místa, kde se oba motory spletou stejně a hlasování to nepozná (měření na skutečných
dokumentech 2026-12-09, `docs/MERENI_SKUTECNE.md`).

1. **Písmeno místo číslice v poli hodnoty:** „Srážky o“, „Dovolená Oh.“, „… l“. Samotné o/O na konci řádku (předložka
   „o“ má za sebou slovo; před číslem zůstává: „zvýšení o 5 %“), o/O s jednotkou „h.“/„d.“ (s tečkou: „od“ před datem
   zůstává) jsou hodnota. → číslice, ke kontrole.
2. **Desetinná čárka a tečka podle tvaru:** na fotce mobilem čtou oba motory „7,5“ jako „7.5“. Čárka sahá pod spodek
   sousedních číslic, tečka ne (`punct_depth`). Nesouhlasí-li tvar se čtením, platí tvar a znak je ke kontrole.
Obojí jen označuje a navrhuje (stav UNSURE): tichá chyba se změní v místo ke kontrole, potichu se nic nerozhoduje."""
from __future__ import annotations

import re

import cv2
import numpy as np

from . import model as M

LOOK = {"o": "0", "O": "0"}    # ne l/I/| → 1: zbytky svislých linek tabulky se čtou právě tak (5 falešných „1“ na skenu)
UNIT = re.compile(r"[oO][hd]\.|O[hd]")       # „0 h.“ / „0 d.“; bez tečky jen s velkým O („od“ před datem zůstává)
LONE = set("lI|")          # samotné na konci řádku: číslice 1, nebo zbytek svislé linky → jen označit, neměnit
NUMERIC = re.compile(r"[\d.,:/\-–]*\d[\d.,:/\-–]*")


def _numeric(t: str) -> bool:
    return bool(NUMERIC.fullmatch(t)) or (len(t) == 1 and t in LOOK)


def _to_digit(w: M.Word, i: int, digit: str) -> None:
    ch = w.chars[i]
    ch.alts = [(ch.c, 0.0)] + [a for a in ch.alts if a[0] != digit]
    ch.c = digit
    ch.state = M.UNSURE
    w.text = "".join(c.c for c in w.chars)
    w.note = (w.note + " " if w.note else "") + "číslice místo písmene?"


def lookalike_values(page: M.Page) -> int:
    """o/O/l/I/| jako hodnota na konci řádku nebo před číslem → číslice ke kontrole. Vrací počet změn."""
    n = 0
    for ln in page.lines:
        ws = ln.words
        for k, w in enumerate(ws):
            if not w.chars:
                continue
            nxt = ws[k + 1].text if k + 1 < len(ws) else ""
            look_next = bool(UNIT.fullmatch(nxt)) or (len(nxt) == 1 and nxt in LOOK)
            if len(w.text) == 1 and w.text in "oO" and (not nxt or look_next):
                _to_digit(w, 0, "0")
                n += 1
            elif UNIT.fullmatch(w.text) and k > 0 and (not nxt or _numeric(nxt) or look_next):
                _to_digit(w, 0, "0")
                n += 1
            elif len(w.text) == 1 and w.text.isalpha() or w.text == "|":
                if nxt or w.chars[0].state not in (M.OK, M.VOTED):
                    continue
                if w.text in LONE:                   # samotné l/I/| na konci řádku: číslice 1, nebo zbytek linky
                    w.chars[0].alts = [("1", 0.0)] + w.chars[0].alts
                    w.note = (w.note + " " if w.note else "") + "číslice 1, nebo linka?"
                elif k == 0:                         # samotné písmeno v celém řádku: šum z linky, razítka, okraje
                    w.note = (w.note + " " if w.note else "") + "osamocené písmeno"
                else:
                    continue
                w.chars[0].state = M.UNSURE
                n += 1
    return n


def _ink_rows(gray: np.ndarray, x0: int, x1: int, y0: int, y1: int, thr: int):
    c = gray[y0:y1, max(0, x0):max(x0 + 1, x1)] < thr
    rows = np.nonzero(c.any(1))[0]
    return (y0 + int(rows[0]), y0 + int(rows[-1])) if rows.size else None


def punct_depth(gray: np.ndarray, ln: M.Line, left: tuple, right: tuple) -> float | None:
    """Jak hluboko pod spodek sousedních číslic sahá malý kus inkoustu mezi nimi, v podílu výšky číslic.
    Účaří řádku z `typo` na fotce nestačí (rozptyl ±0,2 výšky): měří se proti sousedním číslicím.
    Fotky výplatních pásek 2026-12-09: tečka −0,03 až 0,04; čárka 0,06–0,22 (dvě čárky 0,03–0,04); sken čárka 0,31."""
    y0, y1 = max(0, ln.box[1] - 4), min(gray.shape[0], ln.box[3] + 8)
    x0, x1 = min(left[0], right[0]) - 2, max(left[2], right[2]) + 2
    crop = gray[y0:y1, max(0, x0):max(x0 + 1, x1)]
    if crop.size == 0:
        return None
    thr = min(170, int(np.percentile(crop, 3)) + 70)
    a = _ink_rows(gray, left[0], left[2], y0, y1, thr)
    b = _ink_rows(gray, right[0], right[2], y0, y1, thr)
    if not a or not b:
        return None
    top, bot = min(a[0], b[0]), int(np.median([a[1], b[1]]))
    dh = bot - top
    if right[0] - left[2] >= 3:                        # mezera mezi obdélníky číslic (Tesseract): jen ona
        gx0, gx1 = int(left[2]) - 1, int(right[0]) + 1
    else:                                              # obdélníky se kryjí (PP-OCR): mezi středy číslic
        gx0, gx1 = int((left[0] + left[2]) / 2), int((right[0] + right[2]) / 2)
    if dh < 6 or gx1 - gx0 < 3:
        return None
    reg = (gray[y0:y1, gx0:gx1] < thr).astype(np.uint8)
    n, _lab, st, _c = cv2.connectedComponentsWithStats(reg, 8)
    best = None
    mid = (gx1 - gx0) / 2
    for i in range(1, n):
        cx, cy, cw, ch, area = (int(v) for v in st[i])
        if ch > 0.6 * dh or cw > 0.5 * dh or area < 3 or y0 + cy < top + 0.5 * dh:
            continue                                   # kus číslice, spojený tah nebo vysoko (dvojtečka, šum)
        if cx == 0 or cx + cw >= gx1 - gx0:
            continue                                   # useknutý kraj sousední číslice
        score = area - 2 * abs(cx + cw / 2 - mid)      # interpunkce leží uprostřed mezery
        if best is None or score > best[1]:
            best = (y0 + cy + ch, score)
    return (best[0] - bot) / dh if best else None


COMMA = 0.10               # přečtená tečka hlouběji = čárka (fotky: čárky 0,13–0,22, tečky −0,03–0,07; písmo DejaVu/Liberation 0,04 / 0,22)
DOT = 0.0                  # přečtená čárka nejvýš tak hluboko = asi tečka → jen označit (opačný omyl motorů je vzácný)


def decimal_shape(page: M.Page, gray: np.ndarray) -> int:
    """Čárka/tečka mezi číslicemi podle tvaru v obraze. Vrací počet změněných nebo označených znaků."""
    n = 0
    for ln in page.lines:
        for w in ln.words:
            cs = w.chars
            for i in range(1, len(cs) - 1):
                ch = cs[i]
                if ch.c not in ".," or not (cs[i - 1].c.isdigit() and cs[i + 1].c.isdigit()):
                    continue
                d = punct_depth(gray, ln, cs[i - 1].box, cs[i + 1].box)
                if d is None:
                    continue
                if ch.c == "." and d >= COMMA:
                    ch.alts = [(".", 0.0)] + ch.alts
                    ch.c = ","
                elif ch.c == "," and d <= DOT:
                    ch.alts = [(".", 0.0)] + ch.alts
                else:
                    continue
                ch.state = M.UNSURE
                w.text = "".join(c.c for c in cs)
                w.note = (w.note + " " if w.note else "") + "čárka/tečka podle tvaru"
                n += 1
    return n


def apply(page: M.Page, gray: np.ndarray) -> dict:
    return {"pismena_na_cislice": lookalike_values(page), "carka_tecka": decimal_shape(page, gray)}
