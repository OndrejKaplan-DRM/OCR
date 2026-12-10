"""Sazba výstupu: kam a jak velké nakreslit každé slovo, aby výstup vypadal jako zdroj.

Pravidla (Ondřej 2026-12-08: „Velikost písma můžeš fitovat mnoha způsoby, ale jemně“):
- jedno písmo pro celou stránku; velikost tak, aby **výška malých písmen** písma = naměřené výšce řádku (třída stránky);
- všechna slova řádku na **společném účaří** (z jádra, `Line.base`);
- šířka se přizpůsobuje **celému úseku řádku** jedním koeficientem v mezích ±12 %, ne každému slovu zvlášť;
- slovo stojí na svém místě ze zdroje, přikotvené ke straně vodítka (vlevo, vpravo, střed – `Line.anchor`);
- slovo, které by přerostlo do souseda, se zúží jen samo (nejvýš na 70 %).
Výsledek je seznam umístění; kreslí ho pageview, čísla kvality počítá `stats` (snímkovač tests/snap.py)."""
from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtGui import QFont, QFontMetricsF

from ..core import model as M

K_PAGE = (0.72, 1.20)              # šíře písma stránky proti našemu písmu (úzké písmo výplatnice ~0,8)
K_RUN = 0.07                       # úsek smí od šíře stránky odbočit jen o ±7 % (jemně)
K_WORD_MIN = 0.70                  # nejužší slovo při kolizi se sousedem
RUN_GAP = 1.6                      # mezera větší než 1,6 em dělí řádek na samostatné úseky (sloupce)
DESC = set("gjpqyýĝ,;()[]{}|")     # ocásek pod účařím: spodek slova je níž než účaří


@dataclass
class Placed:
    word: M.Word
    line: int
    x: float              # levý okraj nakresleného slova
    base: float           # účaří
    px: int               # velikost písma v obrazových bodech
    k: float              # vodorovné měřítko
    w: float              # šířka nakresleného slova
    asc: float
    desc: float

    @property
    def rect(self) -> tuple[float, float, float, float]:
        return self.x, self.base - self.asc, self.x + self.w, self.base + self.desc


class Fonts:
    """Písma jedné rodiny po velikostech (cache metrik); poměr výšky malých písmen k velikosti."""

    def __init__(self, family: str):
        self.family = family
        f = QFont(family)
        f.setPixelSize(200)
        fm = QFontMetricsF(f)
        self.x_ratio = max(0.4, min(0.62, fm.xHeight() / 200))
        self._fm: dict[tuple[int, bool, bool], QFontMetricsF] = {}

    def font(self, px: int, bold: bool = False, italic: bool = False) -> QFont:
        f = QFont(self.family)
        f.setPixelSize(max(4, px))
        f.setBold(bold)
        f.setItalic(italic)
        f.setKerning(True)
        return f

    def fm(self, px: int, bold: bool = False, italic: bool = False) -> QFontMetricsF:
        key = (px, bold, italic)
        if key not in self._fm:
            self._fm[key] = QFontMetricsF(self.font(px, bold, italic))
        return self._fm[key]


def _xh(ln: M.Line, page: M.Page) -> float:
    if ln.xh:
        return ln.xh
    h = ln.box[3] - ln.box[1]                                   # starý model bez měření: odhad z velikosti a řádku
    return min((ln.size or 10) * page.dpi / 72.0 * 0.52, h * 0.42)


def _runs(words: list[M.Word], em: float) -> list[list[M.Word]]:
    out: list[list[M.Word]] = []
    for w in sorted(words, key=lambda w: w.box[0]):
        if out and w.box[0] - out[-1][-1].box[2] <= RUN_GAP * em:
            out[-1].append(w)
        else:
            out.append([w])
    return out


def page_width_k(page: M.Page, fonts: Fonts) -> float:
    """Šíře písma dokumentu proti našemu písmu: vážený medián (zdrojová šířka / přirozená šířka) víceslovných úseků.
    Úzké nebo široké písmo zdroje se tak napodobí jedním měřítkem pro celou stránku, ne natahováním každého slova."""
    rs, ws = [], []
    for ln in page.lines:
        if not ln.words:
            continue
        px = max(4, int(round(_xh(ln, page) / fonts.x_ratio)))
        fm = fonts.fm(px)
        for run in _runs(ln.words, px):
            n = sum(len(w.text) for w in run)
            if n < 6:
                continue
            nat = sum(fm.horizontalAdvance(w.text) for w in run) + fm.horizontalAdvance(" ") * (len(run) - 1)
            rs.append((run[-1].box[2] - run[0].box[0]) / max(1.0, nat))
            ws.append(n)
    if not rs:
        return 1.0
    o = sorted(range(len(rs)), key=lambda i: rs[i])
    half, acc = sum(ws) / 2, 0.0
    for i in o:
        acc += ws[i]
        if acc >= half:
            return min(K_PAGE[1], max(K_PAGE[0], rs[i]))
    return 1.0


def typeset(page: M.Page, fonts: Fonts) -> list[Placed]:
    placed: list[Placed] = []
    kp = page_width_k(page, fonts)
    k_min, k_max = kp * (1 - K_RUN), kp * (1 + K_RUN)
    for li, ln in enumerate(page.lines):
        if not ln.words:
            continue
        xh = _xh(ln, page)
        px = max(4, int(round(xh / fonts.x_ratio)))
        base = ln.base or (ln.box[3] - 0.22 * (ln.box[3] - ln.box[1]))
        mine: list[Placed] = []
        for run in _runs(ln.words, px):
            fm0 = fonts.fm(px)
            nat = [fonts.fm(px, w.bold, w.italic).horizontalAdvance(w.text) for w in run]
            span = run[-1].box[2] - run[0].box[0]
            total = sum(nat) + fm0.horizontalAdvance(" ") * (len(run) - 1)
            k = min(k_max, max(k_min, span / max(1.0, total)))
            for w, n in zip(run, nat):
                ww = n * k
                if ln.anchor == "r":
                    x = w.box[2] - ww
                elif ln.anchor == "c":
                    x = (w.box[0] + w.box[2]) / 2 - ww / 2
                else:
                    x = w.box[0]
                fm = fonts.fm(px, w.bold, w.italic)
                wb = w.box[3] - (0.45 * xh if any(c in DESC for c in w.text) else 0.0)
                b = wb if abs(wb - base) > 1.2 * xh else base   # slité řádky dvou sloupců: slovo na svém účaří
                mine.append(Placed(w, li, x, b, px, k, ww, fm.ascent(), fm.descent()))
        mine.sort(key=lambda p: p.x)
        gap = 0.6 * kp * fonts.fm(px).horizontalAdvance(" ")
        for a, b in zip(mine, mine[1:]):                         # kolize se sousedem: zúžit jen to slovo
            if abs(a.base - b.base) > xh:
                continue
            room = b.x - gap - a.x
            if a.w > room and a.w > 0:
                k2 = max(K_WORD_MIN * a.k, a.k * room / a.w)
                a.w *= k2 / a.k
                a.k = k2
        placed.extend(mine)
    return placed


def stats(placed: list[Placed]) -> dict:
    """Klid výstupu: počet velikostí písma, podíl slov mimo jemné přizpůsobení, překryvy slov, rozptyl účaří v řádku."""
    if not placed:
        return {}
    sizes = sorted({p.px for p in placed})
    ks = sorted(p.k for p in placed)
    kp = ks[len(ks) // 2]
    squeezed = sum(1 for p in placed if p.k < kp * (1 - K_RUN) - 1e-6) / len(placed)
    at_limit = sum(1 for p in placed if abs(p.k - kp * (1 - K_RUN)) < 1e-3 or abs(p.k - kp * (1 + K_RUN)) < 1e-3) / len(placed)
    over = 0
    by_line: dict[int, list[Placed]] = {}
    for p in placed:
        by_line.setdefault(p.line, []).append(p)
    rows = sorted(placed, key=lambda p: p.base)
    for i, a in enumerate(rows):                                # překryvy: obdélníky dvou slov se protínají
        ax0, ay0, ax1, ay1 = a.rect
        for b in rows[i + 1:]:
            bx0, by0, bx1, by1 = b.rect
            if by0 > ay1:
                break
            if min(ax1, bx1) - max(ax0, bx0) > 1 and min(ay1, by1) - max(ay0, by0) > 0.5 * (ay1 - ay0):
                over += 1
    bold = sum(1 for p in placed if p.word.bold)
    mixed = sum(1 for ps in by_line.values() if len({p.word.bold for p in ps}) > 1)
    return {"sire_stranky": round(kp, 3), "velikosti_px": sizes, "pocet_velikosti": len(sizes), "slov": len(placed),
            "tucne_pct": round(100 * bold / len(placed), 1), "radku_smisenych": mixed,
            "zuzeno_pod_mez_pct": round(100 * squeezed, 1), "na_mezi_pct": round(100 * at_limit, 1), "prekryvy": over}
