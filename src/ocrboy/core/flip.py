"""Řádky vzhůru nohama (D-031): přeložený list (brožura, rozložený formulář) naskenovaný jako celek má část textu otočenou o 180°.

Natočení celé stránky (prep) rozhoduje pás uprostřed, takže otočená půlka se čte jako šum. Řádek, který Tesseract čte
nejistě, se zkusí přečíst otočený. Když tak čte zřetelně líp a takových řádků je na stránce víc, přečtou se otočené výřezy
oběma motory znovu a skupina se v souřadnicích stránky otočí kolem svého středu: výsledek je jako by ta část listu ležela
správně, takže pořadí řádků i sloupců sedí (rámečky slov v okně leží v otočené oblasti, ne přesně na inkoustu).
"""
from __future__ import annotations

import cv2
import numpy as np

LOW = 0.60          # průměrná jistota řádku, pod kterou se zkouší otočení
GAIN = 0.20         # otočený musí číst aspoň o tolik jistěji
SURE = 0.75         # a aspoň takhle jistě
MIN_LINES = 3       # jeden dva „otočené“ řádky bývají razítko nebo podpis: skupina až od tří


def quality(words, valid) -> tuple[float, int]:
    """(průměrná jistota slov, počet slov delších než 2 ze slovníku)."""
    ws = [w for w in words if w.text.strip()]
    if not ws:
        return 0.0, 0
    ok = sum(1 for w in ws if len(w.text.strip(".,;:()")) > 2 and valid(w.text.strip(".,;:()")))
    return float(np.mean([w.p for w in ws])), ok


def find(tess, crops: list, reads_a: list, pad: int) -> list[int]:
    """Indexy řádků, které se otočené čtou zřetelně líp (prázdné, když jich je méně než MIN_LINES)."""
    out = []
    for k, (c, ra) in enumerate(zip(crops, reads_a)):
        if ra is None or c.shape[1] < 2 * c.shape[0]:
            continue                                   # rychlý profil bez Tesseractu, nebo krátký výřez (číslo, značka)
        q0, _ok = quality(ra, tess.valid_word)
        if q0 >= LOW:
            continue
        q1, ok1 = _rotated(tess, c, pad)
        if q1 >= max(SURE, q0 + GAIN) and ok1 >= 1:
            out.append(k)
    return out if len(out) >= MIN_LINES else []


def _rotated(tess, c, pad) -> tuple[float, int]:
    rot = cv2.rotate(c, cv2.ROTATE_180)
    return quality(tess.read_line(cv2.copyMakeBorder(rot, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=255)),
                   tess.valid_word)


def widen(tess, crops: list, reads_a: list, boxes: list, idx: list[int], pad: int) -> list[int]:
    """Ostatní řádky uvnitř otočené oblasti: otočí se, když otočené čtou aspoň trochu jistěji (číslo, zkratka, krátký
    popisek čte Tesseract vzhůru nohama s jistotou nad LOW, takže je první průchod nenajde)."""
    gx0, gy0, gx1, gy1 = group(boxes, idx)
    out = list(idx)
    for k, (c, ra) in enumerate(zip(crops, reads_a)):
        x, y = (boxes[k][0] + boxes[k][2]) / 2, (boxes[k][1] + boxes[k][3]) / 2
        if k in idx or ra is None or not (gx0 <= x <= gx1 and gy0 <= y <= gy1):
            continue
        q0, _ok = quality(ra, tess.valid_word)
        q1, _ok1 = _rotated(tess, c, pad)
        if q1 > q0 + 0.05:
            out.append(k)
    return sorted(out)


def group(boxes: list, idx: list[int]) -> tuple[int, int, int, int]:
    return (min(boxes[k][0] for k in idx), min(boxes[k][1] for k in idx),
            max(boxes[k][2] for k in idx), max(boxes[k][3] for k in idx))


def mirror(boxes: list, idx: list[int], g: tuple[int, int, int, int]) -> list:
    """Rámečky skupiny otočené o 180° kolem středu oblasti g (ostatní beze změny)."""
    gx0, gy0, gx1, gy1 = g
    out = list(boxes)
    for k in idx:
        x0, y0, x1, y1 = boxes[k]
        out[k] = (gx0 + gx1 - x1, gy0 + gy1 - y1, gx0 + gx1 - x0, gy0 + gy1 - y0)
    return out
