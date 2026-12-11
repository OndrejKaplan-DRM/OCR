"""Geometrie předúpravy: bod upravené stránky (kde motory čtou) → bod zdroje → bod stránky PDF (smlouva B).

Předúprava stránku narovná (perspektiva fotky), zvětší, otočí o 90/180/270°, narovná prohnuté řádky a sklon. Každý krok
se zapíše do `info["geom"]` jako malý slovník (JSON, bez obrazů) a tady se obrací. PDF-boy dostane rámečky slov v bodech
stránky PDF (1/72 palce, počátek vlevo nahoře), aby z nich mohl postavit textovou vrstvu kopie.

Kroky (v pořadí, jak se dělaly):
  persp  {H: 3×3}                  bod listu → bod fotky (homografie)
  scale  {s}                       zvětšení
  rot90  {deg, w, h}               otočení po OSD (w, h = rozměr před otočením)
  bend   {coef, lo, hi, xc}        narovnání prohnutých řádků: před = (x, y + sklon(y) · (x − xc))
  rot    {a, w, h}                 sklon (prep.rotate se zvětšením plátna)"""
from __future__ import annotations

import math

import numpy as np


def _rot_matrix(a: float, w: int, h: int) -> np.ndarray:
    """Stejná matice jako prep.rotate (cv2.getRotationMatrix2D + posun na větší plátno)."""
    r = math.radians(a)
    cos, sin = math.cos(r), math.sin(r)
    cx, cy = w / 2, h / 2
    m = np.array([[cos, sin, (1 - cos) * cx - sin * cy], [-sin, cos, sin * cx + (1 - cos) * cy]])
    c, s = abs(cos), abs(sin)
    nw, nh = int(h * s + w * c), int(h * c + w * s)
    m[0, 2] += nw / 2 - w / 2
    m[1, 2] += nh / 2 - h / 2
    return m


def _back(step: dict, x: float, y: float) -> tuple[float, float]:
    k = step["k"]
    if k == "scale":
        return x / step["s"], y / step["s"]
    if k == "rot":
        m = _rot_matrix(step["a"], step["w"], step["h"])
        a = m[:, :2]
        v = np.linalg.solve(a, np.array([x - m[0, 2], y - m[1, 2]]))
        return float(v[0]), float(v[1])
    if k == "rot90":                                    # np.rot90 proti směru hodinek, n-krát
        n = {90: 1, 180: 2, 270: 3}[step["deg"]]
        widths = [step["w"] if i % 2 == 0 else step["h"] for i in range(n)]   # šířka vstupu každého otočení
        for w in reversed(widths):
            # out[r, c] = a[c, w-1-r]: bod (x=c, y=r) po otočení ← (x=w-1-r, y=c)
            x, y = w - 1 - y, x
        return x, y
    if k == "bend":
        s = float(np.polyval(step["coef"], min(max(y, step["lo"]), step["hi"])))
        return x, y + s * (x - step["xc"])
    if k == "persp":
        v = np.array(step["H"], float).reshape(3, 3) @ np.array([x, y, 1.0])
        return float(v[0] / v[2]), float(v[1] / v[2])
    raise ValueError(f"neznámý krok geometrie: {k}")


def to_source(steps: list[dict], x: float, y: float) -> tuple[float, float]:
    """Bod upravené stránky → bod zdrojového obrazu (Source.rgb)."""
    for st in reversed(steps or []):
        x, y = _back(st, x, y)
    return x, y


def box_to_points(steps: list[dict], src: dict, box) -> list[float]:
    """Rámeček upravené stránky → rámeček v bodech stránky PDF (obal čtyř rohů). `src` = {dpi, x0, y0} zdroje."""
    x0, y0, x1, y1 = box
    pts = [to_source(steps, x, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    k = 72.0 / (src.get("dpi") or 72.0)
    xs = [src.get("x0", 0.0) + p[0] * k for p in pts]
    ys = [src.get("y0", 0.0) + p[1] * k for p in pts]
    return [round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2)]
