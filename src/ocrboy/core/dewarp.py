"""Narovnání řádků, které na fotce nejsou rovnoběžné (prohnutý list, perspektiva, kterou narovnání listu nezachytilo).

Skutečný dokument 2026-12-10 (22 fotek A4 na stole): sklon řádků se po stránce plynule měnil o 2–3° (nahoře −1,5°,
dole +1,2°). Jedno otočení to nespraví a detektor pak obdélníkem šikmého řádku zabral i sousední řádky: motory
četly směs dvou řádků (strana 8: znaky 78 %, celé odstavce chyběly).

Postup: sklon každého dlouhého řádku z tahů písmen (slité vodorovně do pruhů), plynulá funkce sklonu podle výšky
na stránce (parabola, vážená délkou řádku, bez odlehlých), a pokud se sklon po stránce mění aspoň o 0,8°, posun
každého sloupce obrazu tak, aby řádky ležely vodorovně (cv2.remap). Jednotný sklon dál řeší otočení (prep)."""
from __future__ import annotations

import cv2
import numpy as np

MIN_LINES = 8               # méně dlouhých řádků: sklon se neodhaduje (formulář, pár řádků)
MIN_SPREAD = 0.8            # ° – menší rozdíl sklonu nahoře a dole se nenarovnává (stačí otočení)
MAX_SLOPE = 0.08            # ≈ 4,6° – strmější „řádek“ je spíš okraj listu nebo podpis


def line_slopes(gray: np.ndarray, ch: float) -> list[tuple[float, float, float]]:
    """→ [(střed y, sklon dy/dx, délka)] dlouhých řádků textu, v bodech obrazu."""
    k = min(1.0, 10.0 / max(ch, 1.0))
    g = cv2.resize(gray, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else gray
    c = ch * k
    bw = cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 25, 15)
    n, lab, st, _ = cv2.connectedComponentsWithStats(bw, 8)
    hs, ws = st[:, 3], st[:, 2]
    keep = (hs > 0.4 * c) & (hs < 2.2 * c) & (ws < 4 * c)     # písmena, ne linky, ne skvrny
    keep[0] = False
    bw = (keep[lab] * 255).astype(np.uint8)
    kern = cv2.getStructuringElement(cv2.MORPH_RECT, (int(2.5 * c) | 1, 1))
    sm = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, kern)
    n, lab, st, _ = cv2.connectedComponentsWithStats(sm, 8)
    ys, xs = np.nonzero(lab)
    ids = lab[ys, xs]
    W = lab.shape[1]
    key = ids.astype(np.int64) * W + xs
    cnt = np.bincount(key, minlength=n * W).reshape(n, W)
    sy = np.bincount(key, weights=ys, minlength=n * W).reshape(n, W)
    out = []
    for i in range(1, n):
        x, y, w, h, _a = st[i]
        if w < 18 * c or h > 3.5 * c + MAX_SLOPE * w:
            continue
        cols = np.nonzero(cnt[i])[0]
        if cols.size < 10:
            continue
        my = sy[i, cols] / cnt[i, cols]
        s, _b = np.polyfit(cols.astype(np.float64), my, 1)
        if abs(s) <= MAX_SLOPE and h - abs(s) * w <= 3.5 * c:   # šikmý řádek je vyšší o stoupání, ne tlustší
            out.append(((y + h / 2) / k, float(s), w / k))
    return out


def slope_field(lines: list[tuple[float, float, float]]):
    """→ (koeficienty paraboly sklonu podle y, rozsah sklonu ve stupních, (y od, y do) změřených řádků) nebo None."""
    if len(lines) < MIN_LINES:
        return None
    y = np.array([t[0] for t in lines])
    s = np.array([t[1] for t in lines])
    w = np.array([t[2] for t in lines])
    keep = np.ones(len(y), bool)
    deg = 2 if len(lines) >= 12 else 1
    for _ in range(2):                                   # dvě kola bez odlehlých (podpis, nadpis přes dva sloupce)
        coef = np.polyfit(y[keep], s[keep], deg, w=np.sqrt(w[keep]))
        res = np.abs(np.polyval(coef, y) - s)
        keep = res < max(0.012, 3.0 * float(np.median(res[keep])))       # 0,7°: okrajové řádky nevyhazovat
        if keep.sum() < MIN_LINES:
            return None
    lo, hi = float(y[keep].min()), float(y[keep].max())
    grid = np.linspace(lo, hi, 50)
    vals = np.degrees(np.arctan(np.polyval(coef, grid)))
    return coef, float(vals.max() - vals.min()), (lo, hi)


def straighten_lines(gray: np.ndarray, rgb: np.ndarray, ch: float):
    """→ (šedý, barevný, rozsah sklonu °, parametry pro zpětnou geometrii) narovnané, nebo None, když není co narovnávat."""
    f = slope_field(line_slopes(gray, ch))
    if f is None or f[1] < MIN_SPREAD:
        return None
    coef, spread, (lo, hi) = f
    h, w = gray.shape
    yy = np.arange(h, dtype=np.float32)
    s = np.polyval(coef, np.clip(yy, lo, hi)).astype(np.float32)    # mimo změřené řádky sklon neprotahovat
    xc = w / 2.0
    xs = np.arange(w, dtype=np.float32) - xc
    map_x = np.broadcast_to(np.arange(w, dtype=np.float32), (h, w)).copy()
    map_y = (yy[:, None] + s[:, None] * xs[None, :]).astype(np.float32)
    g2 = cv2.remap(gray, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    c2 = cv2.remap(rgb, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return g2, c2, spread, {"coef": [float(v) for v in coef], "lo": lo, "hi": hi, "xc": xc}
