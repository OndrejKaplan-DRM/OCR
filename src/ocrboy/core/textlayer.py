"""Textová vrstva digitálního PDF → řádky, linky a obrázky stránky bez OCR (D-026).

Ondřej 2026-12-10: „to není scan… ty věci jsou v PDF, měla by tam být funkce, která je prostě načte“. PDF vytvořené
z textového editoru nebo účetního programu má přesný text, písmo, velikost i tučnost; OCR na něm jen přidává chyby
(Ondřejovo ukázkové PDF, str. 2–5: tichá chybovost 0,5–5,3 %, desítky nesmyslů z technického výkresu ke kontrole).

Vrstva se bere za text stránky jen když je **viditelná** a **čitelná**:
- neviditelný text (režim vykreslení 3) má sken z mobilní aplikace nebo z jiného OCR → OCR-boy čte obraz sám
  (vrstva od skenovací aplikace měla 37 % slov správně, lekce PDF-boy);
- znaky mimo běžné písmo (U+FFFD, soukromá oblast, řídicí znaky) znamenají rozbitou tabulku ToUnicode → OCR.

Souřadnice se převádějí do obrazu stránky vykresleného v `dpi` (body PDF × dpi / 72, i s otočením stránky)."""
from __future__ import annotations

import re
import unicodedata

import numpy as np

from . import model as M

MIN_CHARS = 30            # méně viditelných znaků: stránka je obrázek s popiskem, čte se OCR
VISIBLE_SHARE = 0.9       # viditelné znaky / všechny znaky vrstvy
BAD_SHARE = 0.02          # nejvýš 2 % znaků mimo běžné písmo
GAP_EM = 1.5              # mezera větší než 1,5 em dělí řádek PDF na dva (sloupce, buňky bez linek)
X_EM = 0.52               # výška malých písmen / em (Arial 0,519)
BOLD = re.compile(r"bold|black|heavy|semibold|demi", re.I)
ITALIC = re.compile(r"italic|oblique", re.I)


def _bad(ch: str) -> bool:
    if ch in "�\x00":
        return True
    cat = unicodedata.category(ch)
    return cat in ("Co", "Cn") or (cat == "Cc" and ch not in "\t\n\r")


def classify(page) -> dict:
    """→ {vrstva: digitalni | neviditelna | poskozena | zadna, znaku, viditelnych, spatnych}."""
    seen = visible = bad = 0
    for sp in page.get_texttrace():
        n = sum(1 for c in sp["chars"] if c[0] > 32)
        seen += n
        if sp.get("type", 0) != 3 and sp.get("opacity", 1.0) > 0.05:
            visible += n
            bad += sum(1 for c in sp["chars"] if c[0] > 32 and _bad(chr(c[0])))
    out = {"znaku": seen, "viditelnych": visible, "spatnych": bad}
    if seen < MIN_CHARS:
        out["vrstva"] = "zadna" if seen == 0 else "malo"
    elif visible < VISIBLE_SHARE * seen:
        out["vrstva"] = "neviditelna"
    elif bad > BAD_SHARE * visible:
        out["vrstva"] = "poskozena"
    else:
        out["vrstva"] = "digitalni" if visible >= MIN_CHARS else "malo"
    return out


def _mat(page, dpi: float):
    import pymupdf
    return page.rotation_matrix * pymupdf.Matrix(dpi / 72.0, dpi / 72.0)


def _box(r, m) -> tuple[int, int, int, int]:
    import pymupdf
    q = pymupdf.Rect(r) * m
    return int(np.floor(q.x0)), int(np.floor(q.y0)), int(np.ceil(q.x1)), int(np.ceil(q.y1))


def _style(span: dict) -> tuple[bool, bool]:
    f = span.get("font", "")
    return bool(span.get("flags", 0) & 16 or BOLD.search(f)), bool(span.get("flags", 0) & 2 or ITALIC.search(f))


def _words(line: dict, m, k: float) -> list[tuple[M.Word, float, float]]:
    """Znaky řádku PDF → slova (mezera nebo mezera větší než 0,25 em dělí slovo) → [(slovo, velikost b., účaří)]."""
    out: list[tuple[M.Word, float, float]] = []
    cur: list[tuple[str, tuple, dict]] = []
    last_x1 = None

    def flush():
        if not cur:
            return
        chars = [M.Char(c, b) for c, b, _s in cur]
        box = (min(b[0] for _c, b, _s in cur), min(b[1] for _c, b, _s in cur),
               max(b[2] for _c, b, _s in cur), max(b[3] for _c, b, _s in cur))
        w = M.Word("".join(c for c, _b, _s in cur), box, chars)
        styles = [_style(s) for _c, _b, s in cur]
        w.bold = sum(b for b, _i in styles) * 2 > len(styles)
        w.italic = sum(i for _b, i in styles) * 2 > len(styles)
        sizes = [s["size"] for _c, _b, s in cur]
        size = max(set(sizes), key=sizes.count)
        main = next(s for _c, _b, s in cur if s["size"] == size)
        oy = (np.array(main["origin"], float) @ np.array([[m.a, m.b], [m.c, m.d]]) + np.array([m.e, m.f]))[1]
        out.append((w, size, float(oy)))
        cur.clear()

    for sp in line["spans"]:
        for ch in sp["chars"]:
            c = ch["c"]
            b = _box(ch["bbox"], m)
            if c.isspace():
                flush()
                last_x1 = None
                continue
            if last_x1 is not None and b[0] - last_x1 > 0.25 * sp["size"] * k:
                flush()
            cur.append((unicodedata.normalize("NFC", c), b, sp))
            last_x1 = b[2]
    flush()
    return out


def _horizontal(line: dict, m) -> bool:
    dx, dy = line["dir"]
    vx, vy = dx * m.a + dy * m.c, dx * m.b + dy * m.d
    return abs(vy) < 0.05 * max(1e-6, abs(vx)) and vx > 0


def lines(page, dpi: float) -> tuple[list[M.Line], int]:
    """→ (řádky v pořadí čtení, počet vynechaných svislých a šikmých řádků)."""
    import pymupdf
    m = _mat(page, dpi)
    k = dpi / 72.0
    flags = pymupdf.TEXTFLAGS_RAWDICT & ~pymupdf.TEXT_PRESERVE_LIGATURES
    raw = page.get_text("rawdict", flags=flags)
    out: list[M.Line] = []
    skipped = 0
    for blk in raw["blocks"]:
        if blk.get("type") != 0:
            continue
        for ln in blk["lines"]:
            if not _horizontal(ln, m):
                skipped += 1
                continue
            ws = _words(ln, m, k)
            if not ws:
                continue
            group: list = [ws[0]]
            for prev, cur in zip(ws, ws[1:]):
                if cur[0].box[0] - prev[0].box[2] > GAP_EM * cur[1] * k:
                    out.append(_line(group, k))
                    group = []
                group.append(cur)
            out.append(_line(group, k))
    out.sort(key=lambda ln: (ln.base, ln.box[0]))
    return out, skipped


def _line(group, k: float) -> M.Line:
    words = [w for w, _s, _o in group]
    sizes = [s for _w, s, _o in group for _ in range(len(_w.text))]
    size = max(set(sizes), key=sizes.count)
    base = float(np.median([o for _w, s, o in group if s == size]))
    box = (min(w.box[0] for w in words), min(w.box[1] for w in words),
           max(w.box[2] for w in words), max(w.box[3] for w in words))
    ln = M.Line(box, words, size=round(2 * size) / 2)
    ln.base = int(round(base))
    ln.xh = round(ln.size * k * X_EM, 1)              # z velikosti po půl bodech: 9,96 a 10,0 b. je jedna velikost
    ln.ink = sum(len(w.text) for w in words)
    return ln


def rules(page, dpi: float) -> tuple[list, list]:
    """Vodorovné a svislé linky z vektorové kresby (čáry a tenké nebo obtažené obdélníky) → (hs, vs) v obrazových bodech.
    Hrany fotek se za linky nepovažují (v obrazové cestě je detektor linek občas kreslil, kritika 2026-12-10)."""
    m = _mat(page, dpi)
    k = dpi / 72.0
    hs, vs = [], []

    def seg(p, q, width):
        x0, y0, x1, y1 = _box((min(p.x, q.x), min(p.y, q.y), max(p.x, q.x), max(p.y, q.y)), m)
        t = max(1, int(round((width or 0.5) * k / 2)))
        if y1 - y0 <= 2 * t and x1 - x0 > 3 * k:
            cy = (y0 + y1) // 2
            hs.append((x0, cy - t, x1, cy + t))
        elif x1 - x0 <= 2 * t and y1 - y0 > 3 * k:
            cx = (x0 + x1) // 2
            vs.append((cx - t, y0, cx + t, y1))

    for d in page.get_drawings():
        stroked = "s" in (d.get("type") or "")
        for it in d["items"]:
            if it[0] == "l" and stroked:
                seg(it[1], it[2], d.get("width"))
            elif it[0] == "re":
                r = it[1]
                if min(r.width, r.height) <= 2.5:                   # tenký obdélník = linka (vyplněný i obtažený)
                    seg(r.tl, r.br, min(r.width, r.height))
                elif stroked:
                    w = d.get("width")
                    seg(r.tl, r.tr, w)
                    seg(r.bl, r.br, w)
                    seg(r.tl, r.bl, w)
                    seg(r.tr, r.br, w)
    return hs, vs


def figures(page, dpi: float, min_share: float = 0.003) -> list[tuple[int, int, int, int]]:
    """Rastrové obrázky na stránce (fotky, výkresy) jako obdélníky v obrazových bodech; drobné ikonky ne."""
    m = _mat(page, dpi)
    area = abs(page.rect.width * page.rect.height) or 1.0
    out = []
    for info in page.get_image_info():
        r = info["bbox"]
        if (r[2] - r[0]) * (r[3] - r[1]) >= min_share * area:
            out.append(_box(r, m))
    return out


def extract(page, dpi: float) -> dict:
    """Vše, co pipeline potřebuje ke stránce bez OCR."""
    lns, skipped = lines(page, dpi)
    hs, vs = rules(page, dpi)
    return {"lines": lns, "hs": hs, "vs": vs, "figures": figures(page, dpi), "svisle": skipped,
            "pisma": sorted({s["font"] for s in page.get_texttrace() if s.get("type", 0) != 3})}
