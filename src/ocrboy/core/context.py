"""Kontext věty (krok C): pád podstatného jména podle přídavného jména před ním – jen návrh, nikdy tichý přepis.

Ve skenu kolem 100 dpi se čárka nad í ztratí a „měkkých částí“ se přečte „měkkých části“; obraz to nerozhodne a slovo
„části“ je platné (jiný pád). Rozhodne soused: přídavné jméno v 2./6. pádě množného čísla (-ých, -ích) chce u měkkých
podstatných jmen koncovku -í (částí, dětí, kostí, nemocí). Druhá strana: tiskové překlepy zůstávají (pravidlo pravdy,
Ondřej 2026-12-10), proto se tady nic nepřepíše – slovo se jen označí ke kontrole s návrhem varianty."""
from __future__ import annotations

from . import accents
from . import model as M

ADJ_PL = ("ých", "ích")
MIN_ZIPF = 2.0            # varianta s -í musí být běžné slovo (ne náhodný tvar)


def apply(page: M.Page) -> int:
    """→ počet slov s návrhem."""
    n = 0
    prev = None
    for ln in page.lines:
        for w in ln.words:
            if prev is not None and _propose(prev, w):
                n += 1
            prev = w if w.text.isalpha() else None
    return n


def _propose(prev: M.Word, w: M.Word) -> bool:
    t = w.text
    if len(t) < 4 or not t.isalpha() or not t.endswith("i") or not prev.text.lower().endswith(ADJ_PL):
        return False
    if len(w.chars) != len(t) or w.chars[-1].state in (M.UNSURE, M.FIXED):
        return False
    alt = t[:-1] + "í"
    if accents.zipf(alt) < MIN_ZIPF:
        return False
    ch = w.chars[-1]
    ch.state = M.UNSURE
    ch.alts = [("í", 0.0)] + [a for a in ch.alts if a[0] != "í"]
    w.note = (w.note + " " if w.note else "") + f"pád podle „{prev.text}“: „{alt}“?"
    return True
