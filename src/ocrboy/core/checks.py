"""Kontroly, které nečtou písmena: počet znaků v obraze, barevné značky (razítka, podpis), linky, nepokrytý inkoust.

Jsou nezávislé na obou motorech, takže odhalí i chybu, kterou oba udělají stejně (vynechaný znak, slitá čísla)."""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


def glyph_count(crop: np.ndarray) -> int:
    """Odhad počtu znaků (bez mezer) ve výřezu řádku bez rozpoznávání: spojité tahy; kusy nad sebou (diakritika, přerušený
    tah vybledlého písma) se slijí; slité znaky se rozdělí podle mediánové šířky; šum (tečky kopírky) se nepočítá.
    Přesnost ±5 % na čistých skenech, fotkách, JPEG i 100 DPI (měření 2026-12-08). −1 = nespolehlivé (zrnitý obraz)."""
    if crop.size == 0:
        return 0
    _t, bw = cv2.threshold(crop, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    bw = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, np.ones((3, 2), np.uint8))   # přerušené tenké tahy (vybledlý tisk)
    n, _lab, st, _c = cv2.connectedComponentsWithStats(bw, 8)
    comps = [list(map(int, c)) for c in st[1:] if c[4] >= 3]
    if not comps:
        return 0
    areas = sorted(c[4] for c in comps)
    med_a = areas[len(areas) * 3 // 4]
    noise = [c for c in comps if c[4] < 0.04 * med_a]
    comps = [c for c in comps if c[4] >= 0.04 * med_a]
    if len(noise) > 0.5 * max(1, len(comps)):
        return -1
    comps.sort(key=lambda c: c[0])
    merged: list[list[int]] = []
    for x, y, w, h, a in comps:                     # x-překryv ≥ 50 % užšího = jeden znak (háček nad písmenem, přerušený tah)
        if merged:
            mx, my, mw, mh, ma = merged[-1]
            ov = min(mx + mw, x + w) - max(mx, x)
            if ov >= 0.5 * min(mw, w):
                nx, ny = min(mx, x), min(my, y)
                merged[-1] = [nx, ny, max(mx + mw, x + w) - nx, max(my + mh, y + h) - ny, ma + a]
                continue
        merged.append([x, y, w, h, a])
    widths = sorted(c[2] for c in merged if c[3] >= 0.3 * crop.shape[0])
    med = widths[len(widths) // 2] if widths else 1
    count = 0
    for x, y, w, h, a in merged:
        count += max(1, int(round(w / (med * 1.15)))) if w > 1.7 * med and h >= 0.3 * crop.shape[0] else 1
    ink_w = (max(c[0] + c[2] for c in merged) - min(c[0] for c in merged))
    if count > 1.6 * ink_w / max(1.0, 0.45 * crop.shape[0]):     # víc kusů, než se do řádku vejde písmen: rozpadlý obraz
        return -1
    return count


def color_mask(rgb: np.ndarray) -> np.ndarray:
    """Barevný inkoust (razítko, modré pero): barevnost max−min kanálu nad nádechem černého textu a nepříliš světlé. Černý a šedý tisk sem
    nepatří, ani když je na skenu namodralý: sytost HSV tmavé body přeceňuje (černý text notářského zápisu měl
    S > 70 a barevnost jen 31, měření 2026-12-08). Světle žlutý zvýrazňovač pod textem také ne – text pod ním je černý."""
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    h, v = hsv[:, :, 0], hsv[:, :, 2].astype(np.int16)
    chroma = rgb.max(axis=2).astype(np.int16) - rgb.min(axis=2).astype(np.int16)
    marker = (h >= 18) & (h <= 40) & (v >= 150)          # světle žlutý zvýrazňovač (ne oranžový stůl na okraji fotky)
    dark = chroma[v < 110]                              # nádech černého textu této stránky (čistý tisk ~14,
    tint = float(np.percentile(dark, 90)) if dark.size > 500 else 0.0   # namodralý sken notáře ~45–50)
    sat = hsv[:, :, 1].astype(np.int16) > 70
    bright = (v >= 120) & sat & (chroma >= max(40, tint + 12))           # světlý barevný inkoust (razítko po focení ~65)
    return (((chroma >= 70) & (v >= 70) | bright) & (v < 235) & ~marker).astype(np.uint8) * 255


@dataclass
class Mark:
    box: tuple[int, int, int, int]
    role: str             # "stamp", "signature", "edge" (barevný okraj fotky: jen vybělit, do výstupu ne)


def colored_marks(rgb: np.ndarray, line_h: float) -> tuple[list[Mark], np.ndarray]:
    """Barevné oblasti velké aspoň jako dva řádky → (značky, maska jejich inkoustu)."""
    mask = color_mask(rgb)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))   # šum JPEG a nažloutlého papíru pryč
    v = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)[:, :, 2]
    chroma = rgb.max(axis=2).astype(np.int16) - rgb.min(axis=2).astype(np.int16)
    dark = v < 110
    tint = float(np.percentile(chroma[dark], 90)) if dark.sum() > 500 else 0.0
    near_dark = cv2.dilate(dark.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    if mask.sum() == 0:
        return [], mask
    H, W = mask.shape
    k = max(3, int(line_h * 0.6)) | 1
    blob = cv2.dilate(mask, np.ones((k, k), np.uint8))
    n, lab, st, _c = cv2.connectedComponentsWithStats(blob, 8)
    marks, edges = [], []
    keep = np.zeros_like(mask)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if max(w, h) < 2 * line_h:
            continue
        ink = mask[y:y + h, x:x + w] > 0
        fill = ink.mean()
        if fill < 0.02 or w * h > 0.5 * W * H:             # řídké tečky přes půl stránky nejsou razítko
            continue
        edge = x <= 2 or y <= 2 or x + w >= W - 2 or y + h >= H - 2
        if edge and (min(w, h) < 1.5 * line_h or max(w, h) > 4 * min(w, h)):   # barevný proužek okraje (stůl, hrana):
            keep[y:y + h, x:x + w] |= mask[y:y + h, x:x + w]   # do čtení nepatří (vybělit, řádky v něm zahodit),
            edges.append(Mark((int(x), int(y), int(x + w), int(y + h)), "edge"))      # do výstupu taky ne
            continue
        mm = mask[y:y + h, x:x + w] > 0
        adj = (mm & near_dark[y:y + h, x:x + w]).sum() / max(1, int(mm.sum()))
        dk = chroma[y:y + h, x:x + w][dark[y:y + h, x:x + w]]
        if adj >= 0.5 and (dk.size == 0 or float(np.median(dk)) <= tint + 10):
            continue          # barevné jsou jen okraje černých tahů s nádechem stránky: zabarvený text skenu, ne razítko
            # (notář: sousedství 0,4–1,0, tmavé body s nádechem stránky; razítka 0,0; propiska 1,0, ale sytě modrá)
        sub = (mask[y:y + h, x:x + w] > 0).astype(np.uint8)
        nc = cv2.connectedComponents(sub, connectivity=8)[0] - 1
        role = "stamp" if nc >= 8 or (fill > 0.08 and w > 3 * line_h and h > 3 * line_h) else "signature"
        marks.append(Mark((int(x), int(y), int(x + w), int(y + h)), role))
        keep[y:y + h, x:x + w] |= mask[y:y + h, x:x + w]
    return _merge_marks(marks, line_h) + edges, keep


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


BOX_MAX = 2.8      # políčko až 2,8× výšky písma: formulář s drobnými popisky mívá políčka 2,5× (D-031; dřív 2,4)


def checkboxes(text: np.ndarray, ch: float) -> list[tuple[tuple[int, int, int, int], bool]]:
    """Zaškrtávací políčka formulářů: dutý čtverec velikosti písma → (rámeček, zaškrtnuto). Do textu se vloží ☐/☒,
    jinak je motory čtou jako „[-]“, „M]“ a fajfku jako „1“ (měření 1)."""
    bw = cv2.adaptiveThreshold(text, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 12)
    cnts, _ = cv2.findContours(bw, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for c in cnts:
        x, y, w, h = cv2.boundingRect(c)
        if not (0.6 * ch <= w <= BOX_MAX * ch and 0.6 * ch <= h <= BOX_MAX * ch and 0.8 <= w / h <= 1.25):
            continue
        approx = cv2.approxPolyDP(c, 0.06 * cv2.arcLength(c, True), True)
        if len(approx) != 4 or cv2.contourArea(approx) < 0.8 * w * h:
            continue
        box = bw[y:y + h, x:x + w] > 0
        t = max(2, int(0.18 * min(w, h)))
        edge = np.concatenate([box[:t].ravel(), box[-t:].ravel(), box[:, :t].ravel(), box[:, -t:].ravel()]).mean()
        inner = box[t:-t, t:-t]
        if edge < 0.35 or inner.size == 0:
            continue
        out.append(((x, y, x + w, y + h), bool(inner.mean() > 0.05)))
    return out


def stroke(crop: np.ndarray) -> float:
    """Tloušťka tahu (medián dvojnásobku vzdálenosti od okraje na kostře písma) v bodech obrazu; 0 = nic."""
    if crop.size == 0:
        return 0.0
    _t, bw = cv2.threshold(crop, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    if bw.mean() < 2:
        return 0.0
    dist = cv2.distanceTransform(bw, cv2.DIST_L2, 3)
    peaks = dist[(dist >= cv2.dilate(dist, np.ones((3, 3), np.uint8))) & (dist > 0.5)]
    return float(np.median(peaks)) * 2 if peaks.size else 0.0
