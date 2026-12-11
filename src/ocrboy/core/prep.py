"""Předúprava stránky před čtením: fotka → list, otočení o 90/180/270°, světlo, zvětšení, sklon.

Pořadí a meze jsou z měření (skill ocr-skeny, PDF-boy 0.5): narovnání listu na fotkách +8–20 bodů; výška znaků kolem
32 bodů obrazu (LSTM Tesseractu čte nejlépe kolem 30 px); vyrovnání světla dělením odhadem pozadí. Sklon se tu jen
**změří**; zda ho narovnat, rozhodne pipeline zkouškou čtení (zadání: „pokud by to nevedlo k horšímu rozpoznání“)."""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

from . import dewarp, photo

TARGET_H = 32.0          # medián výšky spojitých tahů po zvětšení
MAX_ANGLE = 10.0         # největší sklon, který se hledá (víc = spíš otočená stránka)


@dataclass
class Prepared:
    rgb: np.ndarray            # barevný obraz ve stejné geometrii jako gray (pro zobrazení a razítka)
    gray: np.ndarray           # šedý obraz s vyrovnaným světlem, zvětšený, narovnaný
    dpi: float                 # rozlišení upraveného obrazu
    info: dict = field(default_factory=dict)


def char_height(gray: np.ndarray) -> float | None:
    """Výška spojitých tahů (velikost písma bez rozpoznávání): medián tahů bez teček šumu (menších než desetina typické
    plochy tahu) – tisíce teček z kopírky jinak určí měřítko: na kopii kopie vyšlo 4 body místo 17 (měření 2)."""
    bw = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 15)
    _n, _l, stats, _c = cv2.connectedComponentsWithStats(bw, 8)
    hs = stats[1:, 3]
    ws = stats[1:, 2]
    area = stats[1:, 4]
    keep = (hs >= 4) & (hs <= 300) & (ws >= 2) & (ws <= 3 * hs) & (area >= 8)
    if keep.sum() <= 30:
        return None
    h, a = hs[keep].astype(np.float64), area[keep].astype(np.float64)
    order = np.argsort(a)
    cum = np.cumsum(a[order])
    typical = a[order][np.searchsorted(cum, cum[-1] / 2)]        # plocha typického tahu (vážená plochou)
    real = h[a >= 0.1 * typical]                                # tečky šumu pryč, pak prostý medián jako dřív
    return float(np.median(real)) if real.size > 30 else None


def flatten_light(gray: np.ndarray) -> np.ndarray:
    """Nerovnoměrné osvětlení a stín: obraz / odhad pozadí (zavření velkým jádrem bez textu)."""
    k = max(15, (min(gray.shape) // 40) | 1)
    bg = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    bg = cv2.GaussianBlur(bg, (k, k), 0)
    norm = cv2.divide(gray, bg, scale=255)
    return cv2.normalize(norm, None, 0, 255, cv2.NORM_MINMAX)


def skew_angle(gray: np.ndarray) -> float:
    """Sklon řádků z projekce (rozptyl součtů po řádcích je největší, když jsou řádky vodorovně): hrubě po 0,5°, jemně po 0,05°."""
    k = 1400 / max(gray.shape)
    small = cv2.resize(gray, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else gray
    bw = cv2.adaptiveThreshold(small, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 25, 15)
    h, w = bw.shape

    def score(a: float) -> float:
        m = cv2.getRotationMatrix2D((w / 2, h / 2), a, 1)
        r = cv2.warpAffine(bw, m, (w, h), flags=cv2.INTER_NEAREST)
        return float(np.var(r.sum(1, dtype=np.float64)))

    coarse = max(np.arange(-MAX_ANGLE, MAX_ANGLE + 0.01, 0.5), key=score)
    fine = max(np.arange(coarse - 0.5, coarse + 0.51, 0.05), key=score)
    return round(float(fine), 2)


def _line_tilt(rgb: np.ndarray) -> float | None:
    """Medián sklonu dlouhých řádků ve stupních (vážený délkou), nebo None, když jich je málo."""
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    k = min(1.0, 2000 / max(g.shape))
    g = cv2.resize(g, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else g
    lines = dewarp.line_slopes(g, char_height(g) or 20.0)
    if len(lines) < 3:
        return None
    s = np.array([t[1] for t in lines])
    return float(np.degrees(np.arctan(np.median(s))))


def _straight_text(before: np.ndarray, after: np.ndarray) -> bool:
    """Narovnání listu nesmí text zkosit. Fotka listu, který vyplňuje celý záběr a leží na dalších listech, dala
    čtyřúhelník z okrajů podkladu: text po narovnání svíral 20–25° a stránky se ztratily (22 fotek 2026-12-10,
    7 z 22 stran pod 50 % znaků). Sklon řádků po narovnání tedy nesmí být o víc než 2,5° horší než před ním.
    Sklon se měří z dlouhých řádků (dewarp.line_slopes), ne projekcí: ta na dopisu s velkým razítkem ukázala 3°
    u rovného textu."""
    b = _line_tilt(before)
    if b is None:
        return True
    a = _line_tilt(after)
    return a is not None and abs(a) <= abs(b) + 2.5      # řádky po narovnání nejdou změřit = narovnání je rozbilo


TEXT_OUTSIDE = 0.04        # víc textu mimo nalezený list: list je jen část stránky (podklad, ohyb)


def _text_outside(before: np.ndarray, corners) -> float:
    """Podíl textových komponent fotky, které leží mimo nalezený list. Čtyřúhelník z okrajů podkladu uřízl
    spodek stránky (22 fotek, str. 7: chybělo 8 řádků, znaky 82 %)."""
    g = cv2.cvtColor(before, cv2.COLOR_RGB2GRAY)
    k = 1400 / max(g.shape)
    g = cv2.resize(g, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    bw = cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 25, 15)
    n, _l, st, cen = cv2.connectedComponentsWithStats(bw, 8)
    hs = st[1:, 3]
    ok = (hs >= 4) & (hs <= 40) & (st[1:, 2] <= 3 * hs) & (st[1:, 4] >= 8)
    if ok.sum() < 50:
        return 0.0
    med = float(np.median(hs[ok]))
    ok &= (hs > 0.5 * med) & (hs < 2.0 * med)                  # písmena, ne šum a ne okraje listů
    poly = (np.array(corners, np.float32) * k).reshape(-1, 1, 2)
    out = sum(1 for i in np.nonzero(ok)[0] if cv2.pointPolygonTest(poly, tuple(map(float, cen[i + 1])), False) < 0)
    return out / max(1, int(ok.sum()))


def _bad_sheet(before: np.ndarray, after: np.ndarray, back) -> str:
    """Důvod, proč nalezený list nebrat (prázdný řetězec = brát)."""
    h, w = after.shape[:2]
    corners = [back(0, 0), back(w - 1, 0), back(w - 1, h - 1), back(0, h - 1)]
    if _text_outside(before, corners) > TEXT_OUTSIDE:
        return "nezahrnuje celý text"
    if not _straight_text(before, after):
        return "by zkosil text"
    return ""


def rotate(img: np.ndarray, angle: float, fill: int | tuple = 255) -> np.ndarray:
    """Otočení o úhel se zvětšením plátna (rohy se neuříznou), okraj bílý."""
    h, w = img.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1)
    c, s = abs(m[0, 0]), abs(m[0, 1])
    nw, nh = int(h * s + w * c), int(h * c + w * s)
    m[0, 2] += nw / 2 - w / 2
    m[1, 2] += nh / 2 - h / 2
    return cv2.warpAffine(img, m, (nw, nh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=fill)


def osd_rotation(gray: np.ndarray, tessdata: str) -> tuple[int, float]:
    """Otočení stránky (0/90/180/270, po směru hodinek, jak ho hlásí Tesseract) a jistota. Bez dat nebo textu (0, 0)."""
    import os

    import tesserocr
    from PIL import Image
    if not os.path.exists(os.path.join(tessdata, "osd.traineddata")):
        return 0, 0.0
    k = min(1.0, 2200 / max(gray.shape))
    small = cv2.resize(gray, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else gray
    try:
        with tesserocr.PyTessBaseAPI(path=tessdata, lang="osd", psm=tesserocr.PSM.OSD_ONLY) as api:
            api.SetImage(Image.fromarray(small))
            r = api.DetectOrientationScript()
    except RuntimeError:
        return 0, 0.0
    if not r:
        return 0, 0.0
    return int(r.get("orient_deg", 0)), float(r.get("orient_conf", 0.0))


def _rot90(a: np.ndarray, deg: int) -> np.ndarray:
    """Tesseract hlásí, o kolik je stránka otočená po směru hodinek; vrátit = otočit proti."""
    return np.ascontiguousarray(np.rot90(a, k={90: 1, 180: 2, 270: 3}[deg]))


MAX_PIXELS = 40e6           # strop zvětšení: A4 ≈ 5300 × 7500 bodů (notářský zápis s drobným písmem dal ×4 = 122 Mpx,
                            # 20 s a nečitelné okno; 2026-12-08). Písmo pak má ~17 bodů, motorům to stačí.


def _scale_to(gray: np.ndarray, rgb: np.ndarray, ch: float | None, target: float = TARGET_H):
    scale = float(np.clip(target / ch, 0.5, 4.0)) if ch else 1.0
    scale = min(scale, max(1.0, (MAX_PIXELS / max(1, gray.shape[0] * gray.shape[1])) ** 0.5))
    if abs(scale - 1) <= 0.12:
        return gray, rgb, 1.0
    interp = cv2.INTER_CUBIC if scale > 1 else cv2.INTER_AREA
    gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=interp)
    rgb = cv2.resize(rgb, (gray.shape[1], gray.shape[0]), interpolation=interp)
    return gray, rgb, scale


def prepare(rgb: np.ndarray, dpi: float, tessdata: str, choose=None, say=None, target_h: float = TARGET_H,
            osd: bool = True) -> Prepared:
    """choose(šedý, šedý otočený) → True, když se otočená stránka čte lépe (zkouška čtením z pipeline). Bez ní rozhodne
    jistota OSD. OSD se na vybledlé stránce spletlo o 180° (měření 1): proto zkouška, ne slepá důvěra."""
    info: dict = {"kroky": [], "geom": []}
    steps, geo = info["kroky"], info["geom"]              # geom: kroky geometrie pro zpětné rámečky (core/geom.py, B)
    from PIL import Image
    orig = rgb
    st = photo.straighten(Image.fromarray(rgb))
    corners = None
    if st is not None:
        why = _bad_sheet(rgb, np.asarray(st[0]), st[2])
        if why:
            st = None
            steps.append(f"fotka: nalezený list {why}, čte se bez narovnání")
    if st is not None:
        flat, dpi_est, back = st
        fw, fh = flat.size
        corners = [back(0, 0), back(fw - 1, 0), back(fw - 1, fh - 1), back(0, fh - 1)]
        rgb = np.asarray(flat).copy()
        dpi = dpi_est
        fl = np.array([[0, 0], [fw - 1, 0], [fw - 1, fh - 1], [0, fh - 1]], np.float32)
        geo.append({"k": "persp", "H": [round(float(v), 9) for v in
                                        cv2.getPerspectiveTransform(fl, np.array(corners, np.float32)).ravel()]})
        steps.append("fotka: list narovnán")
        info["fotka"] = True
    if say is not None:
        say("puvodni", obraz=orig, rohy=corners)
    gray = flatten_light(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY))
    ch = char_height(gray)
    if not dpi:
        dpi = 300.0 * (ch or 28) / 28
    gray, rgb, scale = _scale_to(gray, rgb, ch, target_h)
    if scale != 1.0:
        geo.append({"k": "scale", "s": scale})
    deg, conf = osd_rotation(gray, tessdata) if osd else (0, 0.0)     # rychlý profil: OSD až při nízké shodě motorů
    info["osd"] = [deg, round(conf, 2)]
    if deg:
        cand = _rot90(gray, deg)
        use = choose(gray, cand) if choose is not None else conf >= 1.5
        if use:
            geo.append({"k": "rot90", "deg": deg, "w": int(gray.shape[1]), "h": int(gray.shape[0])})
            gray, rgb = cand, _rot90(rgb, deg)
            steps.append(f"otočeno o {deg}°")
            ch2 = char_height(gray)                      # výška tahů bokem otočeného textu je šířka písmen: přepočítat
            if ch2 and abs(ch2 / target_h - 1) > 0.25:
                gray, rgb, s2 = _scale_to(gray, rgb, ch2, target_h)
                scale *= s2
                if s2 != 1.0:
                    geo.append({"k": "scale", "s": s2})
        else:
            steps.append(f"otočení o {deg}° zamítnuto zkouškou čtení")
    if scale != 1.0:
        steps.append(f"zvětšeno ×{scale:.2f}")
    dw = dewarp.straighten_lines(gray, rgb, char_height(gray) or target_h)
    if dw is not None:                                   # prohnutý list: sklon řádků se po stránce mění (D-030)
        gray, rgb, spread, bend = dw
        geo.append(dict(bend, k="bend"))
        steps.append(f"řádky narovnány (sklon se po stránce měnil o {spread:.1f}°)")
    info["vyska_tahu"] = char_height(gray)
    info["meritko"] = round(scale, 3)
    info["sklon"] = skew_angle(gray)
    return Prepared(rgb, gray, dpi * scale, info)


def apply_skew(p: Prepared, angle: float) -> Prepared:
    if abs(angle) < 0.05:
        return p
    p.info.setdefault("geom", []).append({"k": "rot", "a": float(angle), "w": int(p.gray.shape[1]),
                                          "h": int(p.gray.shape[0])})
    p.gray = rotate(p.gray, angle)
    p.rgb = rotate(p.rgb, angle, (255, 255, 255))
    p.info["kroky"].append(f"sklon {angle:+.2f}° narovnán")
    return p


def dpi_to_pt(px: float, dpi: float) -> float:
    return px / dpi * 72 if dpi else 0.0

