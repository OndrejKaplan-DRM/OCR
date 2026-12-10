"""Čárka nad i ve skenu s drobným písmem (D-032).

Když je písmo ve zdroji nižší než ~10 bodů obrazu (sken kolem 100 dpi, fotka drobného formuláře), čárka nad „í“ splyne s tečkou nad
„i“ a oba motory čtou shodně špatně („Přijmení“, „Misto“, „nyni“), nebo naopak čárku přidají („víz“). Obraz tu už nerozhodne,
rozhodne četnost slov: varianta s prohozeným i/í, která je v češtině aspoň 10× častější, se vezme (hlasováno), aspoň 2×
častější se jen označí ke kontrole. Při větším písmu se nic nemění: čárku tam motory vidí a vzácný, ale správný tvar
(„poučeni“, „uplatňuji“) by se jinak zkazil (zamítnutý pokus se slovníkem bez četností, D-031).
"""
from __future__ import annotations

import gzip
import itertools
import os

from . import model as M

SMALL = 10.5         # zdrojová výška písma (body obrazu): sken 100 dpi ~8, fotka pásky ~9, 200 dpi ~12, fotka A4 ~28
TAKE = 1.0           # o kolik řádů (zipf) častější varianta se vezme
MARK = 0.3           # o kolik se jen označí (2×)
MIN_ZIPF = 1.5       # vzácnější varianta nikdy nevyhrává
TOGGLE = {"i": "í", "í": "i", "I": "Í", "Í": "I"}

_freq: dict[str, float] | None = None


def _load() -> dict[str, float]:
    global _freq
    if _freq is None:
        path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "ces_freq_i.txt.gz")
        _freq = {}
        if os.path.exists(path):
            with gzip.open(path, "rt", encoding="utf-8") as f:
                for line in f:
                    w, _t, z = line.rstrip("\n").partition("\t")
                    if z:
                        _freq[w] = float(z)
    return _freq


def zipf(word: str) -> float:
    return _load().get(word.lower(), 0.0)


def source_height(info: dict) -> float:
    """Výška malých písmen ve zdroji = výška po zvětšení / měřítko."""
    h, k = info.get("vyska_tahu"), info.get("meritko") or 1.0
    return float(h) / float(k) if h else 0.0


def apply(page: M.Page, src_h: float) -> int:
    """Projde slova stránky s drobným písmem; vrátí počet změněných nebo označených slov."""
    if not src_h or src_h >= SMALL or not _load():
        return 0
    n, prev = 0, ""
    for ln in page.lines:
        for k, w in enumerate(ln.words):
            split = w.text.endswith("-") or (k == 0 and prev.endswith("-"))
            n += 0 if split else _word(w)             # kus rozděleného slova („vý-chozímu“) ve slovníku není
        prev = ln.words[-1].text if ln.words else ""
    return n


def _word(w: M.Word) -> int:
    core = [i for i, ch in enumerate(w.chars) if ch.c.isalpha()]
    if len(core) < 3 or any(ch.c.isdigit() for ch in w.chars):
        return 0
    lo, hi = core[0], core[-1] + 1
    word = "".join(ch.c for ch in w.chars[lo:hi])
    if not word.isalpha():
        return 0
    caps = word.isupper()
    idx = [i for i in range(lo, hi) if w.chars[i].c in ("iíIÍ" if caps else "ií")]
    if not idx or len(idx) > 4:
        return 0
    z0 = zipf(word)
    best, pick = z0, None
    for combo in itertools.product(*[(w.chars[i].c, TOGGLE[w.chars[i].c]) for i in idx]):
        cand = list(word)
        for i, c in zip(idx, combo):
            cand[i - lo] = c
        z = zipf("".join(cand))
        if z > best:
            best, pick = z, combo
    if pick is None or best < MIN_ZIPF or best - z0 < MARK:
        return 0
    take = best - z0 >= TAKE
    for i, c in zip(idx, pick):
        ch = w.chars[i]
        if ch.c == c:
            continue
        if take:
            ch.alts = [(ch.c, 0.0)] + [a for a in ch.alts if a[0] != c]
            ch.c, ch.state = c, M.VOTED
        else:
            ch.alts = [(c, 0.0)] + [a for a in ch.alts if a[0] != c]
            ch.state = M.UNSURE
    w.text = "".join(c.c for c in w.chars)
    return 1
