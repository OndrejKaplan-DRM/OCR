"""Kontroly, které nečtou písmena: počet znaků v obraze, barevné značky (razítka, podpis), linky, nepokrytý inkoust.

Jsou nezávislé na obou motorech, takže odhalí i chybu, kterou oba udělají stejně (vynechaný znak, slitá čísla)."""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


def glyph_count(crop: np.ndarray) -> int:
    """Odhad počtu znaků (bez mezer) ve výřezu řádku: spojité tahy, diakritika přilepená k písmenu pod/nad ní,
    slité znaky rozdělené podle mediánové šířky. Přesnost ±1–2 znaky na řádek; slouží k označení řádku, ne k opravě."""
    if crop.size == 0:
        return 0
    _t, bw = cv2.threshold(crop, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    n, _lab, st, _c = cv2.connectedComponentsWithStats(bw, 8)
    h = crop.shape[0]
    comps = [(x, y, w, hh, a) for x, y, w, hh, a in st[1:] if a >= max(4, h * h // 900)]
    if not comps:
        return 0
    big = [c for c in comps if c[3] >= 0.3 * h]
    small = [c for c in comps if c[3] < 0.3 * h]
    count = 0
    for x, y, w, hh, a in small:          # tečky, čárky, háčky: samostatný znak jen když pod/nad ní není písmeno
        cx = x + w / 2
        if not any(bx - 1 <= cx <= bx + bw + 1 for bx, _by, bw, _bh, _ba in big):
            count += 1
    if big:
        widths = sorted(w for _x, _y, w, _h, _a in big)
        med = widths[len(widths) // 2]
        for _x, _y, w, _h, _a in big:
            count += max(1, int(round(w / (med * 1.15)))) if w > 1.7 * med else 1
    return count


def color_mask(rgb: np.ndarray) -> np.ndarray:
    """Barevný inkoust (razítko, modré pero): sytost a nepříliš světlé. Černý a šedý tisk sem nepatří."""
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    s, v = hsv[:, :, 1].astype(np.int16), hsv[:, :, 2].astype(np.int16)
    return ((s > 70) & (v < 235) & (v > 40)).astype(np.uint8) * 255


@dataclass
class Mark:
    box: tuple[int, int, int, int]
    role: str             # "stamp", "signature"


def colored_marks(rgb: np.ndarray, line_h: float) -> tuple[list[Mark], np.ndarray]:
    """Barevné oblasti velké aspoň jako dva řádky → (značky, maska jejich inkoustu)."""
    mask = color_mask(rgb)
    if mask.sum() == 0:
        return [], mask
    k = max(3, int(line_h * 0.6)) | 1
    blob = cv2.dilate(mask, np.ones((k, k), np.uint8))
    n, lab, st, _c = cv2.connectedComponentsWithStats(blob, 8)
    marks = []
    keep = np.zeros_like(mask)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if max(w, h) < 2 * line_h:
            continue
        ink = mask[y:y + h, x:x + w] > 0
        fill = ink.mean()
        sub = (mask[y:y + h, x:x + w] > 0).astype(np.uint8)
        nc = cv2.connectedComponents(sub, connectivity=8)[0] - 1
        role = "stamp" if nc >= 8 or (fill > 0.08 and w > 3 * line_h and h > 3 * line_h) else "signature"
        marks.append(Mark((int(x), int(y), int(x + w), int(y + h)), role))
        keep[y:y + h, x:x + w] |= mask[y:y + h, x:x + w]
    return _merge_marks(marks, line_h), keep


def _merge_marks(marks: list[Mark], line_h: float) -> list[Mark]:
    """Kusy jednoho razítka (obrys, text) nebo podpisu (přerušený tah) → jedna značka. Razítko vyhrává nad podpisem."""
    d = line_h * 1.2
    out = [Mark(m.box, m.role) for m in marks]
    changed = True
    while changed:
        changed = False
        for i in range(len(out)):
            for j in range(i + 1, len(out)):
                a, b = out[i].box, out[j].box
                if a[0] - d <= b[2] and b[0] - d <= a[2] and a[1] - d <= b[3] and b[1] - d <= a[3]:
                    out[i] = Mark((min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])),
                                  "stamp" if "stamp" in (out[i].role, out[j].role) else out[i].role)
                    del out[j]
                    changed = True
                    break
            if changed:
                break
    return out


def rules(gray: np.ndarray, line_h: float) -> tuple[list[tuple[int, int, int, int]], list[tuple[int, int, int, int]], np.ndarray]:
    """Vodorovné a svislé linky (tabulky, podtržení, oddělovače) morfologií → (vodorovné, svislé, maska linek)."""
    bw = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 12)
    L = max(25, int(line_h * 3.5))
    hor = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (L, 1)))
    ver = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, L)))

    def segs(m, horizontal):
        n, _lab, st, _c = cv2.connectedComponentsWithStats(m, 8)
        out = []
        for x, y, w, h, _a in st[1:]:
            if horizontal and w >= L and h <= max(12, line_h * 0.35):
                out.append((int(x), int(y), int(x + w), int(y + h)))
            if not horizontal and h >= L and w <= max(12, line_h * 0.35):
                out.append((int(x), int(y), int(x + w), int(y + h)))
        return out
    hs, vs = segs(hor, True), segs(ver, False)
    mask = np.zeros_like(bw)
    for x0, y0, x1, y1 in hs + vs:
        mask[y0:y1, x0:x1] = 255
    mask = cv2.bitwise_and(cv2.dilate(mask, np.ones((3, 3), np.uint8)), cv2.dilate(hor | ver, np.ones((3, 3), np.uint8)))
    return hs, vs, mask


def uncovered_ink(gray: np.ndarray, boxes, line_h: float) -> list[tuple[int, int, int, int]]:
    """Inkoust velikosti znaku, který neleží v žádném řádku → kandidáti na vynechaný text."""
    _t, bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    cover = np.zeros_like(bw)
    for x0, y0, x1, y1 in boxes:
        cover[max(0, y0 - 2):y1 + 2, max(0, x0 - 2):x1 + 2] = 255
    rest = cv2.bitwise_and(bw, cv2.bitwise_not(cover))
    k = max(3, int(line_h * 0.8)) | 1
    blob = cv2.dilate(rest, np.ones((3, k), np.uint8))
    n, _lab, st, _c = cv2.connectedComponentsWithStats(blob, 8)
    out = []
    for x, y, w, h, a in st[1:]:
        if 0.35 * line_h <= h <= 3 * line_h and w >= 0.3 * line_h:
            out.append((int(x), int(y), int(x + w), int(y + h)))
    return out
