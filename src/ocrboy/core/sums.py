"""Kontroly čísel bez čtení písmen: součty v tabulkách, kontrolní číslice identifikátorů, platná data a časy.

Ondřej 2026-12-08: „U čísel a znaků přidej různé kontrolní součty.“ Číslo, které sedí do součtu nebo má správnou
kontrolní číslici, je potvrzené nezávislým svědkem; číslo, které nesedí, se označí, i když se oba motory shodly.

- **součet:** částka = součet souvislé řady čísel pod ní nebo nad ní ve stejném sloupci (1 175 = 425 + 150 + 600),
  nebo součet 2–3 čísel téhož sloupce, nebo dvou čtyřmístných čísel v okolí (11 285 + 4 946 = 16 231). Potvrzení
  odznačí nejisté číslice jen u souvislé řady ve sloupci (nejsilnější struktura, náhoda ~0); ostatní je informace.
- **IČO** (vážený součet mod 11), **rodné číslo** (dělitelné 11), **číslo účtu** (váhy ČNB 6,3,7,9,10,5,8,4,2,1),
  **IBAN** (mod 97 = 1): jedna špatná číslice se pozná vždy → nesedí = označit, sedí = potvrdit.
- **datum, měsíc, čas:** neplatný den, měsíc nebo hodina = označit."""
from __future__ import annotations

import itertools
import re
from dataclasses import dataclass

from . import model as M

LABEL_TOTAL = re.compile(r"(celkem|součet|suma|total|σ)", re.I)


@dataclass
class Num:
    value: float
    text: str
    words: list[M.Word]
    line: M.Line
    x1: int = 0
    y: int = 0
    digits: int = 0
    unsure: bool = False


def _parse(text: str) -> float | None:
    t = text.replace(" ", " ").replace(" ", "").replace("Kč", "").rstrip(".,;:")
    if not re.fullmatch(r"[-–]?\d{1,3}(\d{3})*([.,]\d{1,2})?|[-–]?\d+([.,]\d{1,2})?", t):
        return None
    return float(t.replace("–", "-").replace(",", "."))


def numbers(page: M.Page) -> list[Num]:
    """Čísla stránky; tisíce oddělené mezerou jsou v modelu zvláštní slova („16“ „231“) → slít podle mezery < 1 em."""
    out: list[Num] = []
    for ln in page.lines:
        ws = ln.words
        i = 0
        while i < len(ws):
            w = ws[i]
            if not re.fullmatch(r"[-–]?\d{1,3}([.,]\d{1,2})?|[-–]?\d+([.,]\d{1,2})?", w.text):
                i += 1
                continue
            group = [w]
            em = max(8.0, (ln.xh or 10) / 0.52)
            while (i + len(group) < len(ws) and re.fullmatch(r"\d{3}([.,]\d{1,2})?", ws[i + len(group)].text)
                   and re.fullmatch(r"[-–]?\d{1,3}", group[-1].text)
                   and ws[i + len(group)].box[0] - group[-1].box[2] < 0.6 * em):
                group.append(ws[i + len(group)])
            text = " ".join(g.text for g in group)
            v = _parse(text)
            if v is not None:
                out.append(Num(v, text, group, ln, group[-1].box[2], ln.base or ln.box[3],
                               sum(c.isdigit() for c in text), any(g.unsure for g in group)))
            i += len(group)
    return out


def _columns(nums: list[Num], tol: float) -> list[list[Num]]:
    cols: list[list[Num]] = []
    for n in sorted(nums, key=lambda n: n.x1):
        if cols and n.x1 - cols[-1][0].x1 <= tol:
            cols[-1].append(n)
        else:
            cols.append([n])
    return [sorted(c, key=lambda n: n.y) for c in cols]


def _eq(a: float, b: float) -> bool:
    return abs(a - b) < 0.005


def _fmt(v: float) -> str:
    s = f"{v:,.2f}".replace(",", " ").replace(".", ",")
    return s[:-3] if s.endswith(",00") else s


def table_sums(page: M.Page) -> list[dict]:
    nums = [n for n in numbers(page) if n.value != 0]
    if len(nums) < 3:
        return []
    xh = sorted(ln.xh for ln in page.lines if ln.xh) or [12.0]
    lh = 2.6 * xh[len(xh) // 2]                        # výška řádku (odhad)
    found, used = [], set()

    def add(t: Num, items: list[Num], kind: str, strong: bool):
        key = (id(t), tuple(sorted(id(i) for i in items)))
        if key in used or any(id(t) == u[0] for u in used):
            return
        used.add(key)
        found.append({"druh": "součet", "ok": True, "silne": strong,
                      "text": f"{t.text} = " + " + ".join(i.text for i in items) + (" (" + kind + ")" if kind else ""),
                      "cislo": t, "polozky": items})
    for col in _columns(nums, 0.8 * xh[len(xh) // 2]):
        for k, t in enumerate(col):
            if t.value < 10:
                continue
            for direction in (1, -1):                  # souvislá řada pod / nad číslem
                run, s, prev = [], 0.0, t.y
                j = k + direction
                while 0 <= j < len(col) and len(run) < 12 and abs(col[j].y - prev) <= 2.2 * lh:
                    run.append(col[j])
                    s += col[j].value
                    prev = col[j].y
                    if len(run) >= 2 and _eq(s, t.value):
                        add(t, list(run), "sloupec", True)
                        break
                    j += direction
            near = [n for n in col if n is not t and abs(n.y - t.y) <= 12 * lh and n.value < t.value]
            if len(near) <= 10:
                for r in (2, 3):
                    for combo in itertools.combinations(near, r):
                        if _eq(sum(c.value for c in combo), t.value):
                            add(t, list(combo), "sloupec", False)
    big = [n for n in nums if n.digits >= 4]
    for t in big:
        near = [n for n in big if n is not t and abs(n.y - t.y) <= 8 * lh and n.value < t.value]
        for a, b in itertools.combinations(near, 2):
            if _eq(a.value + b.value, t.value):
                add(t, [a, b], "řádky", False)
    return found


# --- identifikátory -------------------------------------------------------------------------------------------------
def ico_ok(d: str) -> bool:
    if len(d) != 8 or not d.isdigit():
        return False
    s = sum(int(d[i]) * (8 - i) for i in range(7))
    c = (11 - s % 11) % 10 if s % 11 not in (0, 1) else (1 if s % 11 == 0 else 0)
    return c == int(d[7])


def rc_ok(a: str, b: str) -> bool:
    n = a + b
    if not n.isdigit() or len(a) != 6 or len(b) not in (3, 4):
        return False
    mm = int(a[2:4]) % 50
    mm = mm - 20 if mm > 20 else mm
    if not 1 <= mm <= 12 or not 1 <= int(a[4:6]) <= 31:
        return False
    if len(b) == 3:
        return True                                    # před rokem 1954 bez kontrolní číslice
    return int(n) % 11 == 0 or (int(n[:9]) % 11 == 10 and n[9] == "0")


def account_ok(prefix: str, number: str) -> bool:
    w = [6, 3, 7, 9, 10, 5, 8, 4, 2, 1]
    num = number.zfill(10)
    if len(num) > 10 or sum(int(num[i]) * w[i] for i in range(10)) % 11:
        return False
    if prefix:
        p = prefix.zfill(6)
        return sum(int(p[i]) * w[i + 4] for i in range(6)) % 11 == 0
    return True


def iban_ok(s: str) -> bool:
    s = s.replace(" ", "").upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", s):
        return False
    t = s[4:] + s[:4]
    return int("".join(str(int(c, 36)) for c in t)) % 97 == 1


BANKS = {"0100", "0300", "0600", "0710", "0800", "2010", "2060", "2070", "2100", "2200", "2220", "2250", "2260", "2600",
         "2700", "3030", "3050", "3060", "3500", "4000", "4300", "5500", "5800", "6000", "6100", "6200", "6210", "6300",
         "6363", "6700", "6800", "7910", "7950", "7960", "7970", "7990", "8030", "8040", "8060", "8090", "8150", "8190",
         "8198", "8199", "8200", "8220", "8250", "8255", "8265", "8270", "8280", "8293", "8299", "8500"}
# kódy bank ČNB: „89/2012“ (číslo zákona) nebo „6/2025“ (měsíc) nejsou účty – rok není kód banky


IDS = [
    ("IČO", re.compile(r"\bIČO?\s*:?\s*(\d{8})\b"), lambda m: ico_ok(m.group(1))),
    ("DIČ", re.compile(r"\bCZ(\d{8})\b"), lambda m: ico_ok(m.group(1))),
    ("rodné číslo", re.compile(r"\b(\d{6})\s?/\s?(\d{3,4})\b"), lambda m: rc_ok(m.group(1), m.group(2))),
    ("účet", re.compile(r"\b(?:(\d{1,6})-)?(\d{6,10})/(\d{4})\b"),
     lambda m: m.group(3) in BANKS and account_ok(m.group(1) or "", m.group(2))),
    ("IBAN", re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,4})?\b"), lambda m: iban_ok(m.group(0))),
]
DATES = [
    ("datum", re.compile(r"\b(\d{1,2})\.\s?(\d{1,2})\.\s?((?:19|20)\d{2})\b"), "dmy"),
    ("měsíc", re.compile(r"(?<![\d.])(\d{1,2})[./]((?:19|20)\d{2})\b"), "my"),
    ("datum", re.compile(r"(?<![\d/])(\d{2})/(\d{2})(?![\d/])"), "dm"),          # od-do:16/06 (ne „0/0“)
    ("čas", re.compile(r"\b(\d{1,2}):(\d{2})(?::(\d{2}))?\b"), "hms"),
]


def _date_ok(kind: str, g) -> bool:
    import calendar
    v = [int(x) for x in g if x is not None]
    if kind == "dmy":
        d, m, y = v
        return 1 <= m <= 12 and 1 <= d <= calendar.monthrange(y, m)[1]
    if kind == "my":
        return 1 <= v[0] <= 12
    if kind == "dm":
        return 1 <= v[1] <= 12 and 1 <= v[0] <= 31
    return v[0] <= 23 and v[1] <= 59 and (len(v) < 3 or v[2] <= 59)


def _words_at(ln: M.Line, a: int, b: int) -> list[M.Word]:
    out, pos = [], 0
    for w in ln.words:
        s, e = pos, pos + len(w.text)
        if s < b and a < e:
            out.append(w)
        pos = e + 1
    return out


def identifiers(page: M.Page) -> list[dict]:
    found = []
    for ln in page.lines:
        text = ln.text
        for name, rx, check in IDS:
            for m in rx.finditer(text):
                if name == "účet" and m.group(3) not in BANKS:
                    continue                           # číslo zákona, spisová značka: není to účet
                found.append({"druh": name, "ok": bool(check(m)), "text": m.group(0), "slova": _words_at(ln, *m.span())})
        if any(f["druh"] == "účet" for f in found if f["slova"] and f["slova"][0] in ln.words):
            continue                                   # číslo účtu „…/2010“ není datum
        for name, rx, kind in DATES:
            for m in rx.finditer(text):
                ok = _date_ok(kind, m.groups())
                if kind == "my" and not ok:
                    continue                           # „89/2012“ je číslo zákona, ne měsíc: neplatný měsíc nic neznačí
                found.append({"druh": name, "ok": ok, "text": m.group(0), "slova": _words_at(ln, *m.span()), "info": ok})
    return found


# --- použití na stránku ---------------------------------------------------------------------------------------------
def apply(page: M.Page, mark: bool = True) -> list[dict]:
    """Najde vztahy a identifikátory, potvrdí nebo označí číslice, zapíše page.checks (pro okno a JSON)."""
    out = []
    for f in table_sums(page):
        t, items = f["cislo"], f["polozky"]
        ws = t.words + [w for i in items for w in i.words]
        if f["silne"] and sum(n.unsure for n in [t] + items) <= 1:
            for w in ws:                               # svědek: součet sedí → nejisté číslice potvrdit
                for ch in w.chars:
                    if ch.state in (M.UNSURE, M.ONE) and ch.c.isdigit():
                        ch.state = M.VOTED
        for w in ws:
            w.note = w.note or "součet ✓"
        out.append({"druh": "součet", "ok": True, "text": f["text"], "boxy": [list(w.box) for w in ws]})
    for f in identifiers(page):
        ws = f["slova"]
        if not ws:
            continue
        if f["ok"] and not f.get("info"):
            for w in ws:
                for ch in w.chars:
                    if ch.state in (M.UNSURE, M.ONE) and ch.c.isdigit():
                        ch.state = M.VOTED
        elif not f["ok"] and mark:                     # mark=False: přesný text z PDF – chyba je v dokumentu, ne ve čtení
            for w in ws:                               # nesedí → označit, i když se motory shodly
                for ch in w.chars:
                    if ch.c.isdigit() and ch.state in (M.OK, M.VOTED):
                        ch.state = M.UNSURE
        for w in ws:
            w.note = f"{f['druh']} {'✓' if f['ok'] else '✗'}"
        if not f.get("info") or not f["ok"]:
            out.append({"druh": f["druh"], "ok": f["ok"], "text": f["text"], "boxy": [list(w.box) for w in ws]})
    page.checks = out
    return out
