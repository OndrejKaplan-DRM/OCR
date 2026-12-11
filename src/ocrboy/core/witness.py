"""Svědci napříč dokumentem (krok A): co skenu chybí na jedné stránce, často řekne jiná stránka nebo stavba čísla.

Ondřej 2026-12-10: OCR jako detektivka z nezávislých stop. Tři druhy stop, žádná nečte písmena znovu:

1. **Opakování v dokumentu** (`document`): šablonové popisky, hlavičky, jména, SPZ a VIN se opakují na více stranách.
   Čtení, které se jinde v dokumentu shodně a jistě opakuje aspoň dvakrát častěji, je svědek proti odchylce v jednom
   znaku. Písmeno (i diakritika í/i, l/I, 0/O mimo čísla) se opraví jen tehdy, když ho motory nečetly jistě a většina
   je slovo ze slovníku (ne shodně špatně čtená šablona: „zústavitelky“ 2× nesmí přepsat správné „zůstavitelky“); jisté
   čtení zůstává beze změny (tiskový překlep „patrnych“ zůstává, pravidlo pravdy). Koncovky (poslední dva znaky) se nehlasují:
   „bulbu“ a „bulbů“ jsou dva pády, ne chyba. Číslice se nikdy neopraví potichu: odchylka v čísle = označit.
2. **Rodné číslo proti datu narození** (`page`): RČ nese datum (RRMMDD, ženy měsíc + 50, od 2004 + 20). Datum na téže
   straně, které s RČ sedí, potvrdí obě; liší-li se v jedné číslici, označí se obě místa.
3. **VIN** (`page`): 17 znaků bez I, O, Q (ISO 3779). Řetězec stavby VIN s I, O nebo Q je chyba čtení (0/O, 1/I):
   označit a nabídnout číslici."""
from __future__ import annotations

import re
from collections import defaultdict

from . import accents, lexicon
from . import model as M

MIN_LEN = 4                 # kratší slova („a“, „do“) se opakují náhodou
SAME_BASE = {"i": "í", "a": "á", "e": "éě", "o": "ó", "u": "úů", "y": "ý", "c": "č", "d": "ď", "n": "ň", "r": "ř",
             "s": "š", "t": "ť", "z": "ž"}
LOOKALIKE = {frozenset(p) for p in ("0O", "0o", "1l", "1I", "lI", "5S", "8B", "2Z", "6G", "rn")}


def _pair_ok(a: str, b: str) -> bool:
    """Znaky, které se při čtení pletou: diakritika téhož písmene, podobné tvary. Velikost písmene ne („Podpis“ na
    začátku věty a „podpis“ uprostřed jsou obojí správně)."""
    if a.isdigit() and b.isdigit():
        return True                                    # číslice: jen se označí, nikdy neopraví
    la, lb = a.lower(), b.lower()
    for base, acc in SAME_BASE.items():
        if {la, lb} <= {base, *acc}:
            return True
    return frozenset((a, b)) in LOOKALIKE


def _code(t: str) -> bool:
    """Kód s písmeny i číslicemi (SPZ, VIN, číslo dokladu): stejný kód na více stranách je táž věc."""
    return len(t) >= 6 and any(c.isdigit() for c in t) and sum(c.isalpha() for c in t) >= 1 and t.isalnum()


def _sure(w: M.Word, i: int) -> bool:
    return w.chars[i].state in (M.OK, M.FIXED) if i < len(w.chars) else False


def document(doc: M.Document) -> int:
    """Hlasování opakovaných slov napříč stranami (a v rámci strany). → počet dotčených slov."""
    occ: dict[tuple[int, str], list[tuple[int, M.Word]]] = defaultdict(list)
    for p in doc.pages:
        if p.prep.get("zdroj") == "vrstva":
            continue                                   # přesný text z PDF se neopravuje, ale je svědkem
        for w in p.words():
            if len(w.text) >= MIN_LEN and len(w.chars) == len(w.text) and w.kind != "rukou":
                occ[(len(w.text), w.text.lower()[:1])].append((p.index, w))
    witnesses: dict[str, int] = defaultdict(int)       # jistá čtení (všechny znaky OK), i z digitálních stran
    for p in doc.pages:
        for w in p.words():
            if len(w.text) >= MIN_LEN and all(ch.state in (M.OK, M.FIXED) for ch in w.chars):
                witnesses[w.text] += 1
    n = 0
    for group in occ.values():
        texts = {w.text for _pi, w in group}
        if len(texts) < 2:
            continue
        for _pi, w in group:
            n += _vote(w, texts, witnesses)
    return n


def _vote(w: M.Word, texts: set[str], witnesses: dict[str, int]) -> int:
    mine = witnesses.get(w.text, 0)
    best = None
    for t in texts:
        if t == w.text or len(t) != len(w.text):
            continue
        diff = [i for i, (a, b) in enumerate(zip(w.text, t)) if a != b]
        if len(diff) != 1 or not _pair_ok(w.text[diff[0]], t[diff[0]]):
            continue
        if (t[diff[0]].isdigit() or w.text[diff[0]].isdigit()) and not _code(t):
            continue                                   # data a částky se mezi stranami liší právem; jen kódy (SPZ, VIN)
        if diff[0] >= len(t) - 2 and t[diff[0]].isalpha():
            continue                                   # koncovka: jiný pád („bulbu“/„bulbů“, „části“/„částí“), ne chyba
        k = witnesses.get(t, 0)
        if k >= 2 and k >= 2 * max(1, mine) and (best is None or k > best[1]):
            best = (t, k, diff[0])
    if best is None:
        return 0
    t, k, i = best
    ch, new = w.chars[i], t[i]
    note = f"jinde v dokumentu {k}× „{t}“"
    if new.isdigit() or ch.c.isdigit():
        ch.state = M.UNSURE                             # číslice nikdy potichu
        ch.alts = [(new, 0.0)] + [a for a in ch.alts if a[0] != new]
    elif not _sure(w, i) and lexicon.valid(t) and (not lexicon.valid(w.text)
                                                   or accents.zipf(t) > accents.zipf(w.text) + 0.3):
        ch.alts = [(ch.c, 0.0)] + [a for a in ch.alts if a[0] != ch.c]
        ch.c, ch.state = new, M.VOTED
        w.text = "".join(c.c for c in w.chars)
    else:
        return 0                                        # obě čtení jistá: šablona čtená shodně špatně je stejně častá jako
        # správně (2026-12-11: označení dalo +0,9 b. označených slov za −0,003 % tiché chybovosti), proto nic
    w.note = (w.note + " " if w.note else "") + note
    return 1


# --- svědci na stránce ------------------------------------------------------------------------------------------------
RC = re.compile(r"(?<![\d/])(\d{2})(\d{2})(\d{2})\s?/?\s?(\d{3,4})(?![\d/])")
DATE = re.compile(r"(?<!\d)(\d{1,2})\.\s?(\d{1,2})\.\s?(\d{4})(?!\d)")
VIN = re.compile(r"(?<![A-Z0-9])[A-Z0-9]{17}(?![A-Z0-9])")


def _rc_date(m) -> tuple[int, int, int]:
    yy, mm, dd = int(m.group(1)), int(m.group(2)), int(m.group(3))
    mm = mm - 50 if mm > 50 else mm
    mm = mm - 20 if mm > 20 else mm
    return dd, mm, yy


def _chars_at(page_text: list[tuple[str, M.Word]], a: int, b: int) -> list[M.Char]:
    out, pos = [], 0
    for text, w in page_text:
        for k, ch in enumerate(w.chars):
            if a <= pos + k < b:
                out.append(ch)
        pos += len(text) + 1
    return out


def page(p: M.Page) -> list[dict]:
    """RČ proti datu narození a stavba VIN. → nálezy (přidají se do page.checks)."""
    found = []
    for ln in p.lines:
        for m in VIN.finditer(ln.text):
            s = m.group(0)
            if sum(c.isdigit() for c in s) < 3 or sum(c.isalpha() for c in s) < 3:
                continue
            bad = [i for i, c in enumerate(s) if c in "IOQ"]
            chars = _chars_at([(w.text, w) for w in ln.words], m.start(), m.end())
            for i in bad:
                if i < len(chars):
                    chars[i].state = M.UNSURE
                    chars[i].alts = [("1" if s[i] == "I" else "0", 0.0)] + chars[i].alts
            found.append({"druh": "VIN", "ok": not bad, "text": s})
    dates = [(m, ln) for ln in p.lines for m in DATE.finditer(ln.text)]
    for ln in p.lines:
        for m in RC.finditer(ln.text):
            if len(m.group(4)) == 3 and "/" not in m.group(0):
                continue                               # devět číslic bez lomítka může být cokoli
            dd, mm, yy = _rc_date(m)
            if not (1 <= mm <= 12 and 1 <= dd <= 31):
                continue
            for dm, dln in dates:
                d2, m2, y2 = int(dm.group(1)), int(dm.group(2)), int(dm.group(3))
                same = (d2, m2, y2 % 100) == (dd, mm, yy)
                diff = sum(a != b for a, b in zip(f"{d2:02d}{m2:02d}{y2 % 100:02d}", f"{dd:02d}{mm:02d}{yy:02d}"))
                if same:
                    for ch in _chars_at([(w.text, w) for w in ln.words], m.start(), m.start() + 6) + \
                            _chars_at([(w.text, w) for w in dln.words], dm.start(), dm.end()):
                        if ch.state in (M.UNSURE, M.ONE) and ch.c.isdigit():
                            ch.state = M.VOTED
                    found.append({"druh": "RČ a datum narození", "ok": True, "text": f"{m.group(0)} ~ {dm.group(0)}"})
                    break
                if diff == 1 and abs(y2 % 100 - yy) <= 9:
                    for ch in _chars_at([(w.text, w) for w in ln.words], m.start(), m.start() + 6) + \
                            _chars_at([(w.text, w) for w in dln.words], dm.start(), dm.end()):
                        if ch.c.isdigit() and ch.state in (M.OK, M.VOTED):
                            ch.state = M.UNSURE
                    found.append({"druh": "RČ a datum narození", "ok": False, "text": f"{m.group(0)} ≠ {dm.group(0)}"})
                    break
    p.checks = list(p.checks) + found
    return found
