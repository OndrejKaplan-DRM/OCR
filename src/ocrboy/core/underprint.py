"""Ochranný podtisk (gilošáž, barevné pozadí dokladu) – pozná ho a odstraní z obrazu ke čtení (krok 2a).

Doklady (technický průkaz, osvědčení o emisích, řidičský průkaz) mají přes celou plochu jemné barevné vlnovky. Bez
odstranění (měření 2026-12-11, formuláře 100 dpi):
  - maska barevného inkoustu je vezme za razítko přes půl stránky a řádky uvnitř „razítka“ se zahodí (celé půlky
    osvědčení nepřečtené);
  - zbylé šedé vlnovky přidávají motorům šum mezi písmena.

Podtisk = barevný inkoust jednoho odstínu, rozprostřený po skoro celé ploše (≥ 70 % políček mřížky 12 × 12) a pokrývající
aspoň 4 % stránky. Razítko, podpis a rukopis jsou soustředěné (málo políček), zabarvení celého skenu (namodralý sken)
odliší nádech černého textu: barevné je jen to, co má barevnost nad nádechem tmavých tahů stránky.

Maska podtisku se vynechá z masky razítek. Obraz ke čtení se NEmění: zesvětlení bodů v odstínu podtisku podle
barevnosti (zisk 1,5 i 3) zhoršilo čtení (formuláře tichá 14,3 → 15,9 / 17,5 %), protože JPEG 4:2:0 rozmaže barvu
do okrajů černých písmen a ta se ztenčí (deník 2026-12-11)."""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

GRID = 12
MIN_COVER = 0.04          # podíl stránky v barvě podtisku
MIN_CELLS = 0.70          # podíl políček mřížky, kde je podtisk vidět (> 2 % bodů políčka)
MAX_SOLID = 0.35          # podíl bodů podtisku uvnitř souvislé plochy 9 × 9 (vlnovky jsou čáry, ne plocha)
BAND = 0.25               # sousední koše odstínu patří k podtisku, když mají aspoň čtvrtinu vrcholu


@dataclass
class Underprint:
    hues: tuple[int, int]          # rozsah odstínu HSV OpenCV (0–179), včetně
    tint: float                    # nádech tmavých tahů stránky (barevnost černého tisku)
    cover: float                   # podíl stránky
    cells: float                   # podíl políček mřížky
    solid: float = 0.0             # podíl bodů uvnitř souvislé plochy

    def as_info(self) -> dict:
        return {"odstin": list(self.hues), "nadech": round(self.tint, 1), "pokryti": round(self.cover, 3),
                "policek": round(self.cells, 2)}


def _chroma(rgb: np.ndarray) -> np.ndarray:
    return rgb.max(axis=2).astype(np.int16) - rgb.min(axis=2).astype(np.int16)


def _tint(rgb: np.ndarray, chroma: np.ndarray) -> float:
    v = rgb.max(axis=2)
    dark = chroma[v < 50]                       # jádra černých tahů (vlnovka podtisku je světlejší)
    return float(np.percentile(dark, 75)) if dark.size > 300 else 0.0


def detect(rgb: np.ndarray) -> Underprint | None:
    """Podtisk stránky, nebo None. Pracuje v menším rozlišení (stačí pro rozložení barvy po ploše)."""
    k = max(1, int(max(rgb.shape[:2]) // 1600))
    small = np.ascontiguousarray(rgb[::k, ::k])
    chroma = _chroma(small)
    tint = _tint(small, chroma)
    hsv = cv2.cvtColor(small, cv2.COLOR_RGB2HSV)
    col = (chroma >= max(25.0, tint + 8)) & (hsv[:, :, 2] < 240)
    if col.mean() < MIN_COVER:
        return None
    hue = hsv[:, :, 0][col].astype(np.int32)
    hist = np.bincount(hue // 5, minlength=36).astype(float)
    peak = int(np.argmax(hist))
    lo = hi = peak
    while lo > 0 and hist[lo - 1] >= BAND * hist[peak]:
        lo -= 1
    while hi < 35 and hist[hi + 1] >= BAND * hist[peak]:
        hi += 1
    h0, h1 = lo * 5, hi * 5 + 4
    band = col & (hsv[:, :, 0] >= h0) & (hsv[:, :, 0] <= h1)
    cover = float(band.mean())
    if cover < MIN_COVER:
        return None
    solid = cv2.erode(band.astype(np.uint8), np.ones((9, 9), np.uint8)).sum() / max(1, int(band.sum()))
    if solid > MAX_SOLID:                        # souvislá barevná plocha (barevný papír, stůl na fotce), ne vlnovky
        return None
    H, W = band.shape
    gy, gx = max(1, H // GRID), max(1, W // GRID)
    cells = [band[y:y + gy, x:x + gx].mean() > 0.02 for y in range(0, gy * GRID, gy) for x in range(0, gx * GRID, gx)]
    share = float(np.mean(cells))
    if share < MIN_CELLS:
        return None
    return Underprint((h0, h1), tint, cover, share, float(solid))


def mask(rgb: np.ndarray, up: Underprint, slack: int = 6) -> np.ndarray:
    """Body v odstínu podtisku s barevností nad nádechem stránky (uint8 0/255), v plném rozlišení."""
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    h = hsv[:, :, 0].astype(np.int16)
    chroma = _chroma(rgb)
    inside = (h >= up.hues[0] - slack) & (h <= up.hues[1] + slack)
    return (inside & (chroma >= up.tint + 8)).astype(np.uint8) * 255

