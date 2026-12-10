"""Zarovnání dvou čtení téhož řádku a hlasování po znacích.

Motor A (Tesseract) a motor B (PP-OCRv5) čtou **stejný výřez**. Zarovnání je Levenshtein s cenou podle podobnosti
tvarů (0/O, 1/l/I, ď/d'…) a polohy v řádku. Pak pro každou pozici:
- shoda → OK;
- neshoda → hlasuje se součtem důkazů: pravděpodobnost znaku u motoru, který ho přečetl, + podpora od druhého motoru
  (jeho varianty), vážené spolehlivostí motoru pro třídu znaku (`WEIGHTS`, z měření). Výrazná výhra = VOTED, jinak UNSURE;
- znak jen u jednoho motoru → mezera se rozhodne podle mezery v obraze, ostatní je nejisté (ONE).
Na konec slovník (Tesseract `IsValidWord`): u slova s nejistými písmeny se zkusí varianty; právě jedna platná = rozhodnuto.
Číslice se slovníkem ani vahou nerozhodují nikdy – neshoda v číslu zůstane nejistá (tiché chyby v číslech jsou nejdražší)."""
from __future__ import annotations

import itertools
import unicodedata
from dataclasses import dataclass, field

from . import model as M

# spolehlivost motorů po třídách znaků (A = Tesseract, B = PP-OCRv5); první odhad z ručních zkoušek 2026-12-08,
# kalibrace z měření: tests/bench.py --kalibrace
WEIGHTS = {
    "cz": (1.0, 0.55),       # písmena s háčkem a čárkou: Tesseract má českou jazykovou vrstvu, PP plete ď → d'
    "sym": (0.55, 1.0),      # ° ± § € µ × – … : Tesseract je čte jako % + $
    "letter": (1.0, 0.9),
    "digit": (1.0, 1.0),
    "punct": (0.9, 0.9),
    "space": (1.0, 1.0),
}
WIN = 0.35                    # potřebný náskok vítěze (součet vážených důkazů)
CONFUSABLE = [set(s) for s in ("0OoQD", "1lI|!í", "5S", "8B", "2Z", "6G", "rn", "cCeé", "uúů", "vy", ",.;:", "-–—",
                               "'’`´", "\"„“”", "°º%", "+±", "§$", "µu")]


SYMS = set("°±§€µ×–—…²³½¼¾™©®→↑↓£")


def cls(c: str) -> str:
    if c == " ":
        return "space"
    if c.isdigit():
        return "digit"
    if c in SYMS:
        return "sym"
    if c.isalpha():
        return "cz" if unicodedata.decomposition(c) else "letter"
    return "punct"


def base(c: str) -> str:
    return unicodedata.normalize("NFD", c)[0].lower() if c else c


def sub_cost(a: str, b: str) -> float:
    if a == b:
        return 0.0
    if base(a) == base(b) or any(a in s and b in s for s in CONFUSABLE):
        return 0.4
    return 1.0


@dataclass
class Tok:
    c: str
    p: float
    box: tuple[int, int, int, int] | None       # v bodech výřezu (u B jen vodorovně, svisle celý výřez)
    alts: list[tuple[str, float]] = field(default_factory=list)
    word_bold: bool = False
    word_italic: bool = False


def tokens_a(words) -> list[Tok]:
    out: list[Tok] = []
    for i, w in enumerate(words):
        if i:
            gap = (words[i - 1].box[2], w.box[1], w.box[0], w.box[3])
            out.append(Tok(" ", 1.0, gap))
        for ch in w.chars:
            out.append(Tok(NORM.get(ch.c, ch.c), ch.p, ch.box, ch.alts, w.bold, w.italic))
    return out


CARON = {"d": "ď", "t": "ť", "D": "Ď", "T": "Ť", "l": "ľ", "L": "Ľ"}
NORM = {"μ": "µ", "−": "–"}             # řecké mí → znak mikro (µmol/l), matematické minus → pomlčka (rozsahy „3,9 – 5,6“)
DASH = set("-–—−")


def tokens_b(read, height: int) -> list[Tok]:
    """Znaky motoru B. PP-OCRv5 čte háček u ď, ť (v patkovém písmu vypadá jako apostrof) jako „d'“: spojí se zpět."""
    out: list[Tok] = []
    chars = read.chars
    i = 0
    while i < len(chars):
        ch = chars[i]
        nxt = chars[i + 1] if i + 1 < len(chars) else None
        after = chars[i + 2] if i + 2 < len(chars) else None
        if ch.c in CARON and nxt is not None and nxt.c in "'’`´" and after is not None and after.c.isalpha():
            out.append(Tok(CARON[ch.c], min(ch.p, nxt.p) * 0.9, (int(ch.x0), 0, int(nxt.x1), height),
                           [(ch.c + nxt.c, ch.p)]))
            i += 2
            continue
        out.append(Tok(NORM.get(ch.c, ch.c), ch.p, (int(ch.x0), 0, int(ch.x1), height), ch.alts))
        i += 1
    # mezery na začátku a na konci nic neznamenají
    while out and out[0].c == " ":
        out.pop(0)
    while out and out[-1].c == " ":
        out.pop()
    return out


def align(a: list[Tok], b: list[Tok], cw: float) -> list[tuple[Tok | None, Tok | None]]:
    """Levenshtein s cenou podobnosti a vzdálenosti v řádku (cw = šířka znaku)."""
    n, m = len(a), len(b)
    INF = 1e9
    d = [[INF] * (m + 1) for _ in range(n + 1)]
    bt = [[0] * (m + 1) for _ in range(n + 1)]
    d[0][0] = 0.0
    gap_a = [0.5 if t.c == " " else 0.8 for t in a]
    gap_b = [0.5 if t.c == " " else 0.8 for t in b]
    for i in range(n + 1):
        for j in range(m + 1):
            if i == 0 and j == 0:
                continue
            best, how = INF, 0
            if i and j:
                ta, tb = a[i - 1], b[j - 1]
                cost = sub_cost(ta.c, tb.c)
                if ta.box and tb.box:
                    dx = abs((ta.box[0] + ta.box[2]) / 2 - (tb.box[0] + tb.box[2]) / 2)
                    if dx > 2.5 * cw:
                        cost += 0.6
                v = d[i - 1][j - 1] + cost
                if v < best:
                    best, how = v, 1
            if i:
                v = d[i - 1][j] + gap_a[i - 1]
                if v < best:
                    best, how = v, 2
            if j:
                v = d[i][j - 1] + gap_b[j - 1]
                if v < best:
                    best, how = v, 3
            d[i][j], bt[i][j] = best, how
    out = []
    i, j = n, m
    while i or j:
        how = bt[i][j]
        if how == 1:
            out.append((a[i - 1], b[j - 1]))
            i, j = i - 1, j - 1
        elif how == 2:
            out.append((a[i - 1], None))
            i -= 1
        else:
            out.append((None, b[j - 1]))
            j -= 1
    out.reverse()
    return out


def support(t: Tok | None, c: str) -> float:
    if t is None:
        return 0.0
    if t.c == c:
        return t.p
    return max((p for s, p in t.alts if s == c), default=0.0)


_PAIRS: dict | None = None


def pairs() -> dict:
    """Naučené dvojice neshod „A|B“ → {pravý znak: počet} z měření (data/pairs.json, tests/bench.py --kalibrace)."""
    global _PAIRS
    if _PAIRS is None:
        import json
        import os
        path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "pairs.json")
        try:
            with open(path, encoding="utf-8") as f:
                _PAIRS = json.load(f)
        except OSError:
            _PAIRS = {}
    return _PAIRS


PAIR_MIN, PAIR_SHARE = 12, 0.97     # dvojice viděná aspoň 12× a s jedním výsledkem v ≥ 97 % případů


def decide(ta: Tok | None, tb: Tok | None, between_digits: bool = False) -> tuple[str, str, list[tuple[str, float]]]:
    """→ (znak, stav, varianty). Prázdný znak = vynechat. between_digits: pozice leží mezi dvěma číslicemi."""
    ca, cb = (ta.c if ta else "∅"), (tb.c if tb else "∅")
    if ca in DASH and cb in DASH and ca != cb:
        return "–", M.VOTED, [(ca, 0.5), (cb, 0.5)]      # obě čtení jsou pomlčka, liší se délkou: rozsah → en dash
    if ca != cb and cls(ca) != "digit" and cls(cb) != "digit" and " " not in (ca, cb):
        seen = pairs().get(f"{ca}|{cb}")
        if seen:
            n = sum(seen.values())
            best, k = max(seen.items(), key=lambda kv: kv[1])
            if n >= PAIR_MIN and k / n >= PAIR_SHARE and best in (ca, cb):
                other = cb if best == ca else ca
                return ("" if best == "∅" else best), M.VOTED, [(other, round(1 - k / n, 3))]
    cands = {t.c for t in (ta, tb) if t is not None}
    scores = {}
    for c in cands:
        wa, wb = WEIGHTS[cls(c)]
        scores[c] = wa * support(ta, c) + wb * support(tb, c)
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    win, sw = ranked[0]
    alts = [(c, round(s, 3)) for c, s in ranked[1:]]
    if ta is not None and tb is not None:
        if ta.c == tb.c:
            return ta.c, M.OK, ta.alts[:2]
        lose = ranked[1][1] if len(ranked) > 1 else 0.0
        digit = cls(ta.c) == "digit" or cls(tb.c) == "digit"
        if not digit and sw - lose >= WIN and support(ta, win) > 0 and support(tb, win) > 0:
            return win, M.VOTED, alts
        return win, M.UNSURE, alts
    if ta is None and tb is not None and tb.c != " ":
        if tb.c in ",." and tb.p >= 0.6 and between_digits:
            return tb.c, M.UNSURE, [("bez " + tb.c, 0.5)]   # desetinná čárka mezi číslicemi: Tesseract ji ztrácí (měření 3)
        return "", M.ONE, [("+" + tb.c, round(tb.p, 3))]    # znak jen u B: nevkládat, označit souseda
    t = ta or tb
    return t.c, M.ONE, alts


def merge_line(words_a, read_b, height: int, valid_word=None) -> list[M.Word]:
    """Slova jednoho řádku (souřadnice ve výřezu) z obou čtení."""
    a = tokens_a(words_a)
    b = tokens_b(read_b, height) if read_b is not None else []
    widths = [t.box[2] - t.box[0] for t in a if t.c != " " and t.box]
    cw = sorted(widths)[len(widths) // 2] if widths else height * 0.5
    pairs_ = align(a, b, cw) if b else [(t, None) for t in a]
    chars: list[M.Char] = []
    style: list[tuple[bool, bool]] = []
    pending: list[tuple[str, float]] = []           # znak navíc u B před mezerou: označí se následující znak
    dropped = ""
    for k, (ta, tb) in enumerate(pairs_):
        prev = next((x for x in (pairs_[k - 1] if k else (None, None)) if x is not None), None)
        nxt = next((x for x in (pairs_[k + 1] if k + 1 < len(pairs_) else (None, None)) if x is not None), None)
        dig = prev is not None and nxt is not None and prev.c.isdigit() and nxt.c.isdigit()
        c, state, alts = decide(ta, tb, dig) if b else (ta.c, M.ONE, ta.alts)
        if c == " " and state == M.ONE:
            state = M.VOTED                      # mezeru vidí jen jeden motor: rozhodne mezera v obraze (níže)
        if state == M.ONE and tb is None and ta is not None and ta.c in ".,":
            state = M.UNSURE
        if not c:
            if tb is not None and ta is None:
                dropped += tb.c
            if state == M.ONE:                              # B viděl znak navíc: soused je ke kontrole
                if chars and chars[-1].c != " ":
                    chars[-1].state = M.UNSURE if chars[-1].state in (M.OK, M.VOTED) else chars[-1].state
                    chars[-1].alts = chars[-1].alts + alts
                else:
                    pending += alts
            continue
        box = ta.box if ta is not None and ta.box else (tb.box if tb is not None else (0, 0, 0, height))
        if pending and c != " ":
            state, alts, pending = (M.UNSURE if state in (M.OK, M.VOTED) else state), alts + pending, []
        ch = M.Char(c, tuple(int(v) for v in box), state, alts)
        ca, cb = (ta.c if ta else "∅"), (tb.c if tb else "∅")
        if ca != cb:
            ch.ab = f"{ca}|{cb}"
        if dropped and c != " ":
            ch.drop, dropped = dropped, ""
        chars.append(ch)
        style.append((ta.word_bold, ta.word_italic) if ta is not None else (False, False))
    _spaces_from_image(chars, cw)
    words = _words(chars, style)
    words = _numeric_zero(words)
    if valid_word is not None:
        for w in words:
            _dictionary(w, valid_word)
    return words


def single_b(read_b, height: int, valid_word=None, sure: float = 0.90, sure_digit: float = 0.98) -> list[M.Word]:
    """Rychlý profil (D-022): řádek přečtený jen PP-OCR. Do sem jdou jen řádky bez nejistého znaku (pipeline.needs_second),
    pojistka: znak pod mezí jistoty (číslice přísněji) je nejistý."""
    chars: list[M.Char] = []
    for t in tokens_b(read_b, height):
        if t.c == " ":
            if chars and chars[-1].c != " ":
                chars.append(M.Char(" ", t.box, M.OK))
            continue
        need = sure_digit if t.c.isdigit() else sure
        chars.append(M.Char(t.c, tuple(int(v) for v in t.box), M.OK if t.p >= need else M.UNSURE, t.alts))
    words = _words(chars, [(False, False)] * len(chars))
    if valid_word is not None:
        for w in words:
            _dictionary(w, valid_word)
    return words


def single_a(words_a, height: int, sure: float = 0.90, sure_digit: float = 0.95) -> list[M.Word]:
    """Rychlý profil, primár „tess“: řádek přečtený jen Tesseractem (pipeline.disputed_a ho shledal jistým)."""
    out = []
    for w in words_a:
        chars = [M.Char(NORM.get(c.c, c.c), tuple(int(v) for v in c.box),
                        M.OK if c.p >= (sure_digit if c.c.isdigit() else sure) else M.UNSURE, c.alts) for c in w.chars]
        out.append(M.Word("".join(c.c for c in chars), tuple(int(v) for v in w.box), chars, 1.0, w.bold, w.italic))
    return out


def _spaces_from_image(chars: list[M.Char], cw: float) -> None:
    """Mezera, kterou vidí jen jeden motor: platí, když je mezi sousedními znaky v obraze mezera aspoň 0,3 šířky znaku.
    Uvnitř čísla přísněji (neoznačená mezera navíc nebo chybějící je tichá chyba v čísle): za desetinnou čárkou mezi
    číslicemi nikdy („39, 90“ v neproporcionálním písmu, měření 2), mezi číslicemi (oddělení tisíců) jen s jasnou mezerou
    a jinak se sousední číslice označí."""
    for i, ch in enumerate(chars):
        if ch.c != " " or ch.state != M.VOTED or not (0 < i < len(chars) - 1):
            continue
        a, b = chars[i - 1], chars[i + 1]
        gap = b.box[0] - a.box[2]
        if a.c in ",." and b.c.isdigit() and i >= 2 and chars[i - 2].c.isdigit():
            if a.c == "," or gap < 0.35 * cw:              # „39, 90“ ne; datum „20. 4. 2025“ ano (mezera v obraze)
                ch.c = ""
            continue
        if a.c.isdigit() and b.c.isdigit():
            left = right = 0
            while i - 1 - left >= 0 and chars[i - 1 - left].c.isdigit():
                left += 1
            while i + 1 + right < len(chars) and chars[i + 1 + right].c.isdigit():
                right += 1
            thousands = left <= 3 and right == 3            # „2 400“, „15 987“: tvar českého oddělení tisíců
            if gap >= 0.6 * cw or (thousands and gap >= 0.3 * cw):
                continue
            if gap < 0.15 * cw:
                ch.c = ""
                continue
            for x in (a, b):
                x.state = M.UNSURE
                x.alts = x.alts + [("±mezera", 0.5)]
            continue
        if gap < 0.3 * cw:
            ch.c = ""
    chars[:] = [c for c in chars if c.c]


def _words(chars: list[M.Char], style) -> list[M.Word]:
    words: list[M.Word] = []
    cur: list[M.Char] = []
    st: list[tuple[bool, bool]] = []
    for ch, s in zip(chars + [M.Char(" ", (0, 0, 0, 0))], style + [(False, False)]):
        if ch.c == " ":
            if cur:
                box = (min(c.box[0] for c in cur), min(c.box[1] for c in cur), max(c.box[2] for c in cur),
                       max(c.box[3] for c in cur))
                bold = sum(1 for b, _ in st if b) > len(st) / 2
                ital = sum(1 for _, i in st if i) > len(st) / 2
                words.append(M.Word("".join(c.c for c in cur), box, cur, 1.0, bold, ital))
            cur, st = [], []
        else:
            cur.append(ch)
            st.append(s)
    return words


ZERO_PAIRS = {"0|o", "0|O", "o|0", "O|0"}
NUM_PUNCT = set(".,:/-–+% ")
DROP_BAR = False          # zahodit samotné „|“ jen od Tesseractu: tabulky +, laboratoř − (měření 2026-12-10) → zatím ne


def _numeric_zero(words: list[M.Word]) -> list[M.Word]:
    """Nula proti písmenu o/O v čísle: PP-OCR latin čte nulu jako „o“ (na výplatních páskách 38 ze 108 označených znaků,
    kritika 2026-12-10: „velmi dobrý sken, a tolik nejasností“). Když jeden motor čte 0 a slovo je jinak celé z číslic
    a oddělovačů, platí 0. Samotný znak zůstává ke kontrole: „0“ místo dvoumístného čísla se ztracenou první číslicí by prošlo potichu
    (rychlý profil, měření 2026-12-10), a „o“ může být předložka.
    Samostatná svislá čárka „|“, kterou vidí jen Tesseract, je zbytek linky tabulky: vypadne."""
    out = []
    for w in words:
        if DROP_BAR and w.text == "|" and w.chars[0].state in (M.UNSURE, M.ONE) and w.chars[0].ab == "||∅":
            continue
        zs = [ch for ch in w.chars if ch.ab in ZERO_PAIRS and ch.state in (M.UNSURE, M.ONE)]
        if zs:
            rest = [ch.c for ch in w.chars if ch not in zs]
            ok = all(c.isdigit() or c in NUM_PUNCT for c in rest) and any(c.isdigit() for c in rest)
            if ok:
                for ch in zs:
                    other = ch.c if ch.c != "0" else ch.ab.replace("0", "").replace("|", "")
                    ch.c, ch.state = "0", M.VOTED
                    ch.alts = [(other, 0.0)] + [a for a in ch.alts if a[0] not in ("0", other)]
                w.text = "".join(ch.c for ch in w.chars)
        out.append(w)
    return out


def lone_zero(words: list[M.Word]) -> None:
    """Samotná „0“ proti „o“ (sloupec nul ve formuláři): platí 0, jen když řádek nemá
    méně znaků než obraz (volá pipeline po porovnání s počtem tahů; „0“ místo dvoumístného čísla se ztracenou první číslicí tak projde
    označená) a za ním nestojí slovo malými písmeny (předložka „o“)."""
    for k, w in enumerate(words):
        if len(w.chars) != 1 or w.chars[0].ab not in ZERO_PAIRS or w.chars[0].state not in (M.UNSURE, M.ONE):
            continue
        nxt = words[k + 1].text if k + 1 < len(words) else ""
        prv = words[k - 1].text if k else ""
        if (nxt[:1].isalpha() and nxt[:1].islower()) or prv[-1:].isdigit() or nxt[:1].isdigit():
            continue                                   # předložka, nebo číslice hned vedle (část rozděleného čísla)
        ch = w.chars[0]
        other = ch.c if ch.c != "0" else ch.ab.replace("0", "").replace("|", "")
        ch.c, ch.state = "0", M.VOTED
        ch.alts = [(other, 0.0)] + [a for a in ch.alts if a[0] not in ("0", other)]
        w.text = "0"


def _dictionary(w: M.Word, valid) -> None:
    """Slovo s nejistými písmeny: zkusí varianty (nejvýš 16 kombinací); právě jedna ve slovníku = rozhodnuto."""
    idx = [i for i, ch in enumerate(w.chars) if ch.state in (M.UNSURE, M.ONE)]
    if not idx or len(idx) > 3 or any(cls(w.chars[i].c) == "digit" for i in idx):
        return
    if any(any(a and a[0].isdigit() for a, _p in w.chars[i].alts) for i in idx):
        return                                         # druhý motor četl číslici („l|1“): číslice se slovníkem nerozhoduje
    core = [i for i, ch in enumerate(w.chars) if ch.c.isalpha()]
    if len(core) < 2:
        return                                         # jedno písmeno je ve slovníku skoro vždy („P“, „l“): žádný důkaz
    lo, hi = core[0], core[-1] + 1                     # slovo bez interpunkce na krajích
    if any(i < lo or i >= hi for i in idx):
        return
    opts = []
    for i in range(lo, hi):
        ch = w.chars[i]
        if i in idx:
            o = [ch.c] + [c for c, _ in ch.alts if c and (c.isalpha() or c == "")]
            opts.append(list(dict.fromkeys(o))[:4])
        else:
            opts.append([ch.c])
    found = set()
    for combo in itertools.islice(itertools.product(*opts), 16):
        cand = "".join(combo)
        if cand and (valid(cand) or valid(cand.lower())):
            found.add(combo)
    if len(found) == 1:
        combo = next(iter(found))
        for k, i in enumerate(range(lo, hi)):
            ch = w.chars[i]
            if i in idx:
                if combo[k] != ch.c:
                    ch.alts = [(ch.c, 0.0)] + [a for a in ch.alts if a[0] != combo[k]]
                    ch.c = combo[k]
                ch.state = M.VOTED
        w.chars = [c for c in w.chars if c.c]
        w.text = "".join(c.c for c in w.chars)
