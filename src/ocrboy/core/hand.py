"""Rukopis ve formulářích jako zvláštní třída (krok 2a): slovo napsané rukou se neplete do tisku potichu.

Pravda Ondřejových dokumentů počítá jen tištěný a strojem psaný text; rukopis motory čtou jako krátká slova („a“, „z“,
„Solda“), často se shodnou, a pak jde ven jako tichý šum. Rukopis se tu pozná bez čtení písmen:

- **inkoust světlejší než tisk stránky:** propiska a tužka po skenu vyjdou šedší než černý tisk (formulář pojišťovny:
  tištěná slova medián 96, rukopis 123 na stupnici 0–255). Měří se medián tmavých bodů slova proti mediánu všech slov
  stránky; mez roste s rozptylem stránky (MAD), takže vybledlá kopie celá rukopisem nevyjde;
- **světlé, ale čisté slovo je tisk:** šedý popisek nebo vybledlý tisk čtou oba motory shodně a je ve slovníku; takové
  slovo se nebere (na vymyšlených stranách by jinak šedé popisky přidaly 1 bod označených slov bez jediné tiché chyby).

Slovo rukopisu dostane `kind = "rukou"`, všechny znaky stav UNSURE a poznámku; výstup ho ukáže jako nečitelné místo."""
from __future__ import annotations

import numpy as np

from . import lexicon
from . import model as M

LIGHTER = 18.0           # o kolik světlejší než tisk stránky (stupně šedi), aspoň
MAD_K = 3.0              # … a aspoň tolik MAD stránky
MIN_WORDS = 12           # stránka s menším počtem slov nemá spolehlivý medián tisku


def _ink(gray: np.ndarray, box) -> float | None:
    x0, y0, x1, y1 = (int(v) for v in box)
    g = gray[max(0, y0):y1, max(0, x0):x1]
    if g.size < 30:
        return None
    thr = min(170.0, float(np.percentile(g, 20)) + 30.0)
    ink = g[g < thr]
    return float(np.median(ink)) if ink.size >= 20 else None


def _printed(w: M.Word) -> bool:
    """Světlé, ale zřejmě tištěné slovo (šedý popisek, vybledlý tisk): oba motory se shodly na každém znaku, slovo je delší
    než 3 znaky a je ve slovníku. Rukopis takhle čistě nevyjde; krátká slova („a“, „z“) z rukopisu ano, proto délka."""
    return len(w.text) > 3 and all(ch.state == M.OK for ch in w.chars) and lexicon.valid(w.text.strip(".,:;()"))


def apply(page: M.Page, gray: np.ndarray) -> int:
    """Označí slova psaná rukou; → jejich počet. `gray` je obraz ke čtení (bez barevných značek)."""
    vals = []
    for ln in page.lines:
        for w in ln.words:
            v = _ink(gray, w.box)
            if v is not None:
                vals.append((v, w))
    if len(vals) < MIN_WORDS:
        return 0
    arr = np.array([v for v, _w in vals])
    med = float(np.median(arr))
    mad = float(np.median(np.abs(arr - med))) or 1.0
    lim = med + max(LIGHTER, MAD_K * mad)
    n = 0
    for v, w in vals:
        if v > lim and not _printed(w):
            w.kind = "rukou"
            w.note = (w.note + " " if w.note else "") + "rukopis?"
            for ch in w.chars:
                if ch.state != M.FIXED:
                    ch.state = M.UNSURE
            n += 1
    return n
