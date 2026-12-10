"""Typografie stránky z obrazu: účaří a výška malých písmen řádků, třídy velikostí písma, svislá vodítka zarovnání.

Měří se z inkoustu ve výřezu každého slova (vodorovný profil), ne z obdélníků znaků od motorů: LSTM Tesseractu hlásí
polohu znaku jen přibližně a výška obdélníku řádku z detektoru roste s okrajem, ne s písmem (měření 2026-12-08).
Výstup okna i Word pak sází celé řádky na společné účaří a pár velikostí na stránku – klidný obraz, který jde
porovnat se zdrojem. Vše čistý numpy, bez Qt."""
from __future__ import annotations

import cv2
import numpy as np

from . import model as M
from .prep import dpi_to_pt

X_EM = 0.52                 # výška malých písmen / em u běžných bezpatkových písem (Arial 0,519, Liberation 0,519)
TOL = 0.10                  # třída velikosti: ±10 % výšky malých písmen
MIN_CLASS_CHARS = 12        # menší skupina řádků netvoří vlastní třídu, přidá se k nejbližší
MIN_CLASS_SHARE = 0.04      # … ani skupina pod 4 % znaků stránky (jeden řádek tabulky nesmí dostat nadpisové písmo)
MERGE = 1.18                # sousední třídy blíž než 18 % jsou jedna (běžný dokument má 1–3 velikosti, kritika 2026-12-10)
MAX_CLASSES = 3


def _runs(mask: np.ndarray, gap: int) -> list[tuple[int, int]]:
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return []
    out, s, p = [], idx[0], idx[0]
    for i in idx[1:]:
        if i - p > gap + 1:
            out.append((s, p))
            s = i
        p = i
    out.append((s, p))
    return out


XSET = set("acemnorsuvwxziáéíóúůčěňřšžàèìòùäöüñ")     # tělo jen do výšky malých písmen (akcent je zvláštní kus)


def _split(hs: np.ndarray) -> tuple[float, float, int] | None:
    """Výšky kusů → (nízká skupina, vysoká skupina) dělením s největším rozptylem mezi skupinami (Otsu v 1D);
    None, když jsou výšky jedné skupiny (rozdíl středů < 15 %)."""
    if len(hs) < 3:
        return None
    best, cut = -1.0, None
    m = max(2, int(0.2 * len(hs))) if len(hs) >= 5 else 1      # skupina s jedním kusem (Č s háčkem) není třída
    for i in range(m, len(hs) - m + 1):
        a, b = hs[:i], hs[i:]
        v = len(a) * len(b) * (a.mean() - b.mean()) ** 2
        if v > best:
            best, cut = v, i
    if cut is None:
        return None
    lo, hi = float(np.median(hs[:cut])), float(np.median(hs[cut:]))
    return (lo, hi, cut) if hi > 1.15 * lo else None


def line_metrics(gray: np.ndarray, box, text: str):
    """→ (účaří y, výška malých písmen nebo 0, výška verzálek nebo 0, kusy [x0, y0, x1, y1] v souřadnicích stránky).

    Kusy = spojité tahy písmen; diakritika a tečky (nízké a malé) se odfiltrují, kusy sousedních řádků se poznají
    podle středu mimo řádek. Účaří = medián spodků (ocásky g, p, y jsou menšina). Výšky kusů se rozdělí na nízké
    (malá písmena) a vysoké (verzálky, číslice, dotahy); jednu skupinu rozhodne přečtený text. Obdélníky slov od
    motorů se k měření nehodí: u nuly obepínaly jen otvor (měření 2026-12-08)."""
    x0, y0, x1, y1 = box
    h = y1 - y0
    if h < 6 or x1 - x0 < 2:
        return None
    pad = int(0.6 * h) + 3                       # obdélník od motoru bývá menší než znak (u nuly 65 % výšky)
    ya, yb = max(0, y0 - pad), min(gray.shape[0], y1 + pad)
    xa, xb = max(0, x0 - pad), min(gray.shape[1], x1 + pad)
    crop = gray[ya:yb, xa:xb]
    if crop.size == 0 or float(crop.max()) - float(crop.min()) < 40:
        return None
    _t, bw = cv2.threshold(crop, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    _n, _lab, st, _c = cv2.connectedComponentsWithStats(bw, 8)
    lt, lb, lx0, lx1 = y0 - ya, y1 - ya, x0 - xa - 0.25 * h, x1 - xa + 0.25 * h
    comps = [c for c in st[1:] if c[4] >= 4 and lt <= c[1] + c[3] / 2 <= lb and lx0 <= c[0] + c[2] / 2 <= lx1
             and c[1] > 0 and c[1] + c[3] < crop.shape[0] and c[3] < 2.5 * h]
    if comps:                                    # kusy linek a rámečků (výrazně vyšší než písmena) pryč
        med_all = float(np.median([c[3] for c in comps if c[3] >= 3] or [h]))
        comps = [c for c in comps if c[3] <= 2.2 * med_all and not (c[3] > 6 * c[2] and c[3] > 1.5 * med_all)]
    if not comps:
        return None
    tall = max(c[3] for c in comps)
    ref = float(np.median([c[3] for c in comps if c[3] >= 0.5 * tall]))
    letters = [c for c in comps if c[3] >= 0.45 * ref]
    hs = np.array(sorted(c[3] for c in letters), np.float32)
    base = float(np.median([c[1] + c[3] for c in letters])) + ya
    alnum = [c for c in text if c.isalnum()]
    f = sum(1 for c in alnum if c in XSET) / max(1, len(alnum))
    sp = _split(hs)
    if sp and f >= 0.15:
        xh, cap, n_low = sp
        sure = n_low >= 0.5 * f * len(alnum)          # slitá písmena (tučný sken) → málo nízkých kusů → nejisté
    elif f >= 0.5:
        xh, cap = float(np.median(hs)), 0.0
        sure = f >= 0.85 and len(hs) >= 3            # jen malá písmena bez dotahů; jinak slitá diakritika (fotka)
    else:
        xh, cap = 0.0, float(np.median(hs))
        sure = f <= 0.1 and len(hs) >= 2             # jen verzálky a číslice
    boxes = [(int(c[0] + xa), int(c[1] + ya), int(c[0] + c[2] + xa), int(c[1] + c[3] + ya)) for c in comps]
    return base, xh, cap, boxes, sure


def refine_words(ln: M.Line, boxes) -> None:
    """Obdélníky slov podle skutečných tahů: každý kus k nejbližšímu slovu (podle středu); slovo dostane obal svých kusů,
    když se s původním obdélníkem kryje nebo ho obsahuje (motor někdy vrátí jen část znaku)."""
    if not boxes or not ln.words:
        return
    own: list[list] = [[] for _ in ln.words]
    for b in boxes:
        cx = (b[0] + b[2]) / 2
        k = min(range(len(ln.words)), key=lambda i: 0 if ln.words[i].box[0] <= cx <= ln.words[i].box[2]
                else min(abs(cx - ln.words[i].box[0]), abs(cx - ln.words[i].box[2])))
        w = ln.words[k]
        if w.box[0] - 0.6 * (w.box[3] - w.box[1]) <= cx <= w.box[2] + 0.6 * (w.box[3] - w.box[1]):
            own[k].append(b)
    for w, bs in zip(ln.words, own):
        if not bs:
            continue
        nb = (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))
        ox = min(nb[2], w.box[2]) - max(nb[0], w.box[0])
        if ox > 0.5 * min(nb[2] - nb[0], w.box[2] - w.box[0]):
            w.box = nb
    ln.box = (min(w.box[0] for w in ln.words), min(ln.box[1], min(w.box[1] for w in ln.words)),
              max(w.box[2] for w in ln.words), max(ln.box[3], max(w.box[3] for w in ln.words)))


def measure(page: M.Page, gray: np.ndarray) -> None:
    """Doplní řádkům `base`, `xh`, `size`, `anchor`; stránce `guides` a `typo` (třídy velikostí, poměr x/verzálky)."""
    got = [line_metrics(gray, ln.box, ln.text) if ln.words else None for ln in page.lines]
    ratios = [m[1] / m[2] for m in got if m and m[1] and m[2]]
    ratio = float(np.median(ratios)) if len(ratios) >= 5 else 0.70
    ratio = min(0.80, max(0.60, ratio))
    vals = []
    sure = []
    for ln, m in zip(page.lines, got):
        if m:
            base, xh, cap, boxes, ok = m
            refine_words(ln, boxes)
            ln.base = int(round(base))
            ln.xh = round(xh or cap * ratio, 1)
            if ok:
                vals.append((ln.xh, ln.n_chars * (1.0 if xh else 0.6)))
        else:
            ln.base = int(ln.box[3] - 0.22 * (ln.box[3] - ln.box[1]))
            ln.xh, ok = 0.0, False
        sure.append(ok)
    classes = size_classes(vals)
    dom = _dominant(vals, classes)
    for ln, ok in zip(page.lines, sure):
        if ok and ln.xh:
            ln.xh = round(_snap(ln.xh, ln.n_chars, classes), 1)
        else:
            ln.xh = round(dom or ln.xh or 0.42 * (ln.box[3] - ln.box[1]), 1)     # nejisté měření → převládající třída
    _unify_blocks(page)
    _unify_rows(page)
    for ln in page.lines:
        ln.size = round(2 * dpi_to_pt(ln.xh / X_EM, page.dpi)) / 2
    bold(page, gray)
    page.guides = guides(page)
    _anchors(page)
    page.typo = {"tridy_xh": [round(c, 1) for c in classes], "pomer_x_verzalky": round(ratio, 3),
                 "velikosti_b": sorted({ln.size for ln in page.lines})}


def _snap(raw: float, n: int, classes: list[float]) -> float:
    """Nejbližší třída velikosti (v logaritmu, tj. poměrem)."""
    if not classes:
        return raw
    return min(classes, key=lambda c: abs(np.log(c / raw)))


def _dominant(vals: list[tuple[float, float]], classes: list[float]) -> float:
    """Třída s největším počtem znaků (běžný text stránky)."""
    if not classes:
        return 0.0
    w = {c: 0.0 for c in classes}
    for v, n in vals:
        w[_snap(v, 0, classes)] += n
    return max(w, key=w.get)


def stroke_ratio(gray: np.ndarray, box, xh: float) -> float:
    """Tloušťka tahu slova / výška malých písmen. Tloušťka = 2 × plocha inkoustu / obvod (spojitá veličina;
    vzdálenostní transformace dávala na fotce jen schody po 1 bodu a tučné od běžného nerozlišila)."""
    x0, y0, x1, y1 = box
    crop = gray[max(0, y0):y1, max(0, x0):x1]
    if crop.size == 0 or not xh or float(crop.max()) - float(crop.min()) < 40:
        return 0.0
    _t, bw = cv2.threshold(crop, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    cnts, _h = cv2.findContours(bw, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    per = sum(cv2.arcLength(c, True) for c in cnts)
    return 2.0 * float((bw > 0).sum()) / per / xh if per else 0.0


def bold(page: M.Page, gray: np.ndarray) -> None:
    """Tučné po řádcích: nadpisy tabulek a sekcí jsou tučné celé, slovo samo je na fotce nejisté (rozdíl tučné/běžné
    jen 10–25 %, měření 2026-12-08). Tah řádku se srovnává s mediánem **sousedních** řádků (12 nejbližších nad a pod):
    sken bývá nahoře tmavší než dole a celá oblast by jinak ztučněla. Řádek je tučný, když jeho tah je o 9 % silnější
    a silnější je aspoň 70 % jeho znaků; samostatné slovo v běžném řádku jen o 22 % a nejméně 3 znaky (střídmost,
    kritika 2026-12-10: „něco bold a něco normální – něco je asi špatně“)."""
    per_line = []
    for ln in page.lines:
        vs = [(stroke_ratio(gray, w.box, ln.xh), len(w.text)) for w in ln.words]
        good = [(v, n) for v, n in vs if v and n >= 2]
        lv = sum(v * n for v, n in good) / sum(n for _v, n in good) if good else 0.0
        per_line.append((ln, vs, lv))
    known = [(((ln.box[1] + ln.box[3]) / 2), lv) for ln, _vs, lv in per_line if lv]
    if len(known) < 6:
        return
    ys = np.array([y for y, _lv in known])
    lvs = np.array([lv for _y, lv in known])
    page_med = float(np.median(lvs))
    for ln, vs, lv in per_line:
        cy = (ln.box[1] + ln.box[3]) / 2
        near = np.argsort(np.abs(ys - cy))[1:13]
        med = float(np.median(lvs[near])) if len(near) >= 6 else page_med
        chars = sum(n for _v, n in vs) or 1
        heavy = sum(n for v, n in vs if v > 1.05 * med) / chars       # většina řádku silnější → celý řádek tučný
        line_bold = lv > 1.09 * med and heavy >= 0.7 and chars >= 3
        for w, (v, n) in zip(ln.words, vs):
            w.bold = bool(line_bold or (v > 1.22 * med and n >= 3))


def _wmedian(v: np.ndarray, w: np.ndarray) -> float:
    o = np.argsort(v)
    c = np.cumsum(w[o])
    return float(v[o][np.searchsorted(c, c[-1] / 2)])


def size_classes(vals: list[tuple[float, float]]) -> list[float]:
    """Shluky výšek malých písmen (váha = počet znaků): sousední hodnoty do ±10 % patří k jedné třídě; malá skupina
    (< 12 znaků nebo < 4 % stránky) vlastní třídu netvoří; nejvýš 3 třídy. → středy tříd (vážený medián)."""
    if not vals:
        return []
    vals = sorted(vals)
    groups: list[list[tuple[float, float]]] = [[vals[0]]]
    for v in vals[1:]:
        if v[0] <= groups[-1][0][0] * (1 + 2 * TOL):
            groups[-1].append(v)
        else:
            groups.append([v])
    centers = [(_wmedian(np.array([x for x, _ in g]), np.array([w for _, w in g], np.float32)), sum(w for _, w in g))
               for g in groups]
    total = sum(w for _c, w in centers)
    need = max(MIN_CLASS_CHARS, MIN_CLASS_SHARE * total)
    big = sorted([(c, w) for c, w in centers if w >= need]) or [max(centers, key=lambda t: t[1])]
    merged = [list(big[0])]
    for c, w in big[1:]:                       # sousední třídy blíž než 18 % → jedna (vážený střed)
        pc, pw = merged[-1]
        if c <= pc * MERGE:
            merged[-1] = [(pc * pw + c * w) / (pw + w), pw + w]
        else:
            merged.append([c, w])
    while len(merged) > MAX_CLASSES:           # víc než tři velikosti: nejslabší třída k nejbližší sousední
        i = min(range(len(merged)), key=lambda k: merged[k][1])
        j = i - 1 if i == len(merged) - 1 or (i > 0 and merged[i][0] / merged[i - 1][0] < merged[i + 1][0] / merged[i][0]) else i + 1
        merged[j][1] += merged[i][1]
        del merged[i]
    return [c for c, _w in merged]


def _same(a: M.Line, b: M.Line) -> bool:
    return tuple(a.box) == tuple(b.box) and a.text == b.text


def _unify_blocks(page: M.Page) -> None:
    """Řádky jednoho odstavce mají jednu velikost (nejčastější třídu v odstavci)."""
    for b in page.blocks:
        if b.kind not in ("para", "heading") or len(b.lines) < 2:
            continue
        mine = [ln for ln in page.lines if any(_same(ln, x) for x in b.lines)]
        if len(mine) < 2:
            continue
        w: dict[float, int] = {}
        for ln in mine:
            w[ln.xh] = w.get(ln.xh, 0) + ln.n_chars
        top = max(w, key=w.get)
        if w[top] >= 0.6 * sum(w.values()):
            for ln in mine:
                ln.xh = top
        for ln, x in zip(mine, b.lines):
            x.xh = ln.xh


def _unify_rows(page: M.Page) -> None:
    """Řádky jedné vodorovné řady (buňky tabulky, sloupce formuláře) s účařím do 0,35 výšky malých písmen
    dostanou společné účaří – tabulka ve výstupu nezubatí – a menšina řady velikost většiny."""
    lines = sorted(page.lines, key=lambda ln: ln.base)
    i = 0
    while i < len(lines):
        j = i + 1
        while j < len(lines) and lines[j].base - lines[i].base <= 0.35 * max(lines[i].xh, 1):
            j += 1
        grp = lines[i:j]
        if len(grp) > 1:
            b = int(round(_wmedian(np.array([ln.base for ln in grp], np.float32),
                                   np.array([max(1, ln.n_chars) for ln in grp], np.float32))))
            for ln in grp:
                ln.base = b
            w: dict[float, int] = {}
            for ln in grp:
                w[ln.xh] = w.get(ln.xh, 0) + ln.n_chars
            top = max(w, key=w.get)
            for ln in grp:                     # menšina řady jinou velikostí → velikost řady (buňky tabulky, formulář)
                if ln.xh != top and w[ln.xh] < 0.4 * sum(w.values()) and 0.7 < ln.xh / max(top, 1e-6) < 1.4:
                    ln.xh = top
        i = j


def guides(page: M.Page) -> list[dict]:
    """Svislá vodítka: x, na kterém začínají (l), končí (r) nebo mají střed (c) aspoň 3 řádky. → [{x, k, n, y0, y1}]"""
    if not page.lines:
        return []
    tol = 0.6 * float(np.median([ln.xh for ln in page.lines if ln.xh] or [10]))
    out = []
    for k, key in (("l", lambda ln: ln.box[0]), ("r", lambda ln: ln.box[2]),
                   ("c", lambda ln: (ln.box[0] + ln.box[2]) / 2)):
        pts = sorted(((key(ln), ln) for ln in page.lines if ln.words), key=lambda t: t[0])
        grp: list = []
        for x, ln in pts + [(1e18, None)]:
            if grp and x - grp[0][0] > tol:
                if len(grp) >= 3:
                    xs = [g[0] for g in grp]
                    out.append({"x": int(round(float(np.median(xs)))), "k": k, "n": len(grp),
                                "y0": int(min(g[1].box[1] for g in grp)), "y1": int(max(g[1].box[3] for g in grp))})
                grp = []
            if ln is not None:
                grp.append((x, ln))
    return out


def _anchors(page: M.Page) -> None:
    """Strana, ke které se řádek ve výstupu přikotví: k vodítku, na kterém leží (vlevo, vpravo, střed); jinak čísla
    vpravo, text vlevo."""
    if not page.lines:
        return
    tol = 0.6 * float(np.median([ln.xh for ln in page.lines if ln.xh] or [10]))
    gs = {k: [g["x"] for g in page.guides if g["k"] == k] for k in "lrc"}
    near = lambda k, x: any(abs(x - g) <= tol for g in gs[k])          # noqa: E731
    for ln in page.lines:
        x0, x1 = ln.box[0], ln.box[2]
        numeric = all(any(c.isdigit() for c in w.text) or not any(c.isalpha() for c in w.text) for w in ln.words)
        if numeric and near("r", x1):
            ln.anchor = "r"
        elif near("l", x0):
            ln.anchor = "l"
        elif near("r", x1):
            ln.anchor = "r"
        elif near("c", (x0 + x1) / 2):
            ln.anchor = "c"
        else:
            ln.anchor = "r" if numeric else "l"


def exact(page: M.Page) -> None:
    """Stránka z textové vrstvy PDF: účaří, velikost a tučnost jsou přesné z PDF, jen vodítka a kotvy se dopočítají."""
    page.guides = guides(page)
    _anchors(page)
    page.typo = {"tridy_xh": sorted({ln.xh for ln in page.lines}), "velikosti_b": sorted({ln.size for ln in page.lines}),
                 "zdroj": "textová vrstva PDF"}
