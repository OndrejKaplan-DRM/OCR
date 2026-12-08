"""Vymyšlené zkušební stránky se známou pravdou (text po řádcích, odstavce, buňky tabulek, razítka, podpisy).

    python tests/gen_cases.py SLOŽKA [--rychle]       # obrázky + pravda (JSON) do složky

Druhy: dopis s razítkem a podpisem, formulář, tabulka s linkami, tabulka bez linek, dvousloupcový článek, laboratorní výsledky.
Poškození (tests/damage.py): čistý sken, 150 DPI JPEG, sklon, otočení, fotka, vybledlé, kopie kopie, 100 DPI, zvlnění.
Všechno je deterministické (semínko z názvu případu), takže měření jde opakovat."""
from __future__ import annotations

import json
import os
import random
import sys
import zlib

from PIL import Image, ImageChops, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import damage  # noqa: E402
import gen_text as T  # noqa: E402

DPI = 300
W, H = 2480, 3508                    # A4 při 300 DPI
MARGIN = 280
FONTS = {
    "sans": ("liberation/LiberationSans-Regular", "liberation/LiberationSans-Bold", "liberation/LiberationSans-Italic"),
    "serif": ("liberation/LiberationSerif-Regular", "liberation/LiberationSerif-Bold", "liberation/LiberationSerif-Italic"),
    "dejavu": ("dejavu/DejaVuSans", "dejavu/DejaVuSans-Bold", "dejavu/DejaVuSans-Oblique"),
    "mono": ("liberation/LiberationMono-Regular", "liberation/LiberationMono-Bold", "liberation/LiberationMono-Italic"),
}
FONT_DIR = "/usr/share/fonts/truetype/"
WIN_FONTS = {"sans": ("arial", "arialbd", "ariali"), "serif": ("times", "timesbd", "timesi"),
             "dejavu": ("verdana", "verdanab", "verdanai"), "mono": ("cour", "courbd", "couri")}


def font_path(family: str, style: int) -> str:
    """Písma Liberation/DejaVu (Linux, kde se měří); ve Windows (CI) metricky stejná Arial, Times, Courier a Verdana."""
    p = FONT_DIR + FONTS[family][style] + ".ttf"
    if os.path.exists(p):
        return p
    return os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", WIN_FONTS[family][style] + ".ttf")
VOWELS = set("aeiouyáéěíóúůýAEIOUY")


def pt(size: float) -> int:
    return round(size / 72 * DPI)


class Page:
    """Kreslí stránku a zapisuje pravdu: řádky v pořadí čtení, odstavce, tabulky, razítka, podpisy."""

    def __init__(self, family: str, rng: random.Random):
        self.img = Image.new("RGB", (W, H), "white")
        self.d = ImageDraw.Draw(self.img)
        self.family, self.rng = family, rng
        self.lines: list[dict] = []
        self.paras: list[str] = []
        self.tables: list[dict] = []
        self.stamps: list[list[int]] = []
        self.sigs: list[list[int]] = []
        self.y = MARGIN
        self.used: set[str] = set()

    def para_text(self, n: int) -> str:
        return T.paragraph(self.rng, n, self.used)

    def font(self, size: float, style: int = 0) -> ImageFont.FreeTypeFont:
        return ImageFont.truetype(font_path(self.family, style), pt(size))

    def text(self, x: float, y: float, s: str, f, fill=(0, 0, 0), record=True) -> list[int]:
        self.d.text((x, y), s, font=f, fill=fill)
        x0, y0, x1, y1 = self.d.textbbox((x, y), s, font=f)
        if record and s.strip():
            self.lines.append({"text": s, "box": [x0, y0, x1, y1]})
        return [x0, y0, x1, y1]

    # --- odstavce -------------------------------------------------------------------------------------------------
    def wrap(self, words: list[str], width: float, f, hyphen: bool) -> list[list[str]]:
        lines, cur = [], []
        sp = f.getlength(" ")
        i = 0
        words = list(words)
        while i < len(words):
            w = words[i]
            cand = " ".join(cur + [w])
            if f.getlength(cand) <= width or not cur:
                cur.append(w)
                i += 1
                continue
            if hyphen and len(w) >= 8:
                room = width - f.getlength(" ".join(cur)) - sp
                for k in range(len(w) - 3, 2, -1):
                    if w[k - 1] in VOWELS and w[k] not in VOWELS and f.getlength(w[:k] + "-") <= room:
                        cur.append(w[:k] + "-")
                        words[i] = w[k:]
                        break
            lines.append(cur)
            cur = []
        if cur:
            lines.append(cur)
        return lines

    def paragraph(self, s: str, x0: float, x1: float, size: float = 10.5, style: int = 0, align: str = "left",
                  hyphen: bool = False, indent: float = 0, gap: float = 0.6) -> None:
        f = self.font(size, style)
        lh = pt(size) * 1.32
        rows = self.wrap(s.split(), x1 - x0 - indent, f, hyphen)
        for n, words in enumerate(rows):
            xs = x0 + (indent if n == 0 else 0)
            line = " ".join(words)
            width = f.getlength(line)
            if align == "justify" and n < len(rows) - 1 and len(words) > 1:
                extra = (x1 - xs - width) / (len(words) - 1)
                x = xs
                boxes = []
                for w in words:
                    boxes.append(self.text(x, self.y, w, f, record=False))
                    x += f.getlength(w) + f.getlength(" ") + extra
                self.lines.append({"text": line, "box": [boxes[0][0], min(b[1] for b in boxes), boxes[-1][2],
                                                         max(b[3] for b in boxes)]})
            else:
                x = {"left": xs, "center": (x0 + x1 - width) / 2, "right": x1 - width}.get(align, xs)
                self.text(x, self.y, line, f)
            self.y += lh
        self.paras.append(s)
        self.y += pt(size) * gap

    # --- tabulky ---------------------------------------------------------------------------------------------------
    def table(self, x0: float, widths: list[float], rows: list[list[str]], size: float = 9.5, ruled: bool = True,
              aligns: str = "", header: bool = True) -> None:
        f, fb = self.font(size), self.font(size, 1)
        rh = pt(size) * 2.0
        xs = [x0]
        for w in widths:
            xs.append(xs[-1] + w)
        top = self.y
        for r, row in enumerate(rows):
            for c, cell in enumerate(row):
                ff = fb if header and r == 0 else f
                a = aligns[c] if c < len(aligns) else "l"
                tw = ff.getlength(cell)
                x = xs[c] + 18 if a == "l" else (xs[c + 1] - 18 - tw if a == "r" else (xs[c] + xs[c + 1] - tw) / 2)
                if cell:
                    self.text(x, self.y + rh * 0.22, cell, ff)
            self.y += rh
        if ruled:
            for k in range(len(rows) + 1):
                yy = top + k * rh
                self.d.line([(xs[0], yy), (xs[-1], yy)], fill=0, width=3)
            for xx in xs:
                self.d.line([(xx, top), (xx, self.y)], fill=0, width=3)
        elif header:
            self.d.line([(xs[0], top + rh), (xs[-1], top + rh)], fill=0, width=3)
        self.tables.append({"cells": rows, "ruled": ruled, "box": [xs[0], top, xs[-1], self.y]})
        self.y += pt(size) * 1.2

    # --- razítko, podpis, linka ----------------------------------------------------------------------------------
    def stamp(self, cx: float, cy: float, lines: list[str]) -> None:
        color = self.rng.choice([(40, 60, 175), (150, 40, 140), (190, 45, 45)])
        size = 900
        layer = Image.new("L", (size, size), 0)
        d = ImageDraw.Draw(layer)
        if self.rng.random() < 0.5:
            d.ellipse([60, 60, size - 60, size - 60], outline=255, width=10)
            d.ellipse([110, 110, size - 110, size - 110], outline=255, width=5)
        else:
            d.rounded_rectangle([60, 240, size - 60, size - 240], radius=30, outline=255, width=10)
        f = ImageFont.truetype(font_path("sans", 1), pt(9))
        y = size / 2 - len(lines) * pt(9) * 0.7
        for s in lines:
            d.text(((size - f.getlength(s)) / 2, y), s, font=f, fill=255)
            y += pt(9) * 1.4
        layer = layer.rotate(self.rng.uniform(-14, 14), resample=Image.Resampling.BICUBIC)
        alpha = layer.point(lambda v: int(v * 0.8))
        x0, y0 = int(cx - size / 2), int(cy - size / 2)
        region = self.img.crop((x0, y0, x0 + size, y0 + size))
        ink = Image.composite(Image.new("RGB", (size, size), color), Image.new("RGB", (size, size), "white"), alpha)
        self.img.paste(ImageChops.multiply(region, ink), (x0, y0))      # razítko přes tisk: černá zůstane černá
        bb = layer.getbbox() or (0, 0, size, size)
        self.stamps.append([x0 + bb[0], y0 + bb[1], x0 + bb[2], y0 + bb[3]])

    def signature(self, x: float, y: float, w: float = 520, h: float = 170) -> None:
        pts = []
        for i in range(9):
            pts.append((x + w * i / 8 + self.rng.uniform(-30, 30), y + h * self.rng.uniform(0.1, 0.9)))
        path = []
        for i in range(len(pts) - 1):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            mx, my = (ax + bx) / 2 + self.rng.uniform(-60, 60), (ay + by) / 2 + self.rng.uniform(-80, 80)
            for t in range(13):
                u = t / 12
                path.append(((1 - u) ** 2 * ax + 2 * (1 - u) * u * mx + u * u * bx,
                             (1 - u) ** 2 * ay + 2 * (1 - u) * u * my + u * u * by))
        self.d.line(path, fill=(25, 35, 110), width=6, joint="curve")
        self.sigs.append([int(min(p[0] for p in path)) - 4, int(min(p[1] for p in path)) - 4,
                          int(max(p[0] for p in path)) + 4, int(max(p[1] for p in path)) + 4])

    def rule(self, x0: float, x1: float, width: int = 3) -> None:
        self.d.line([(x0, self.y), (x1, self.y)], fill=0, width=width)
        self.y += 40

    def truth(self) -> dict:
        text = "\n".join(ln["text"] for ln in self.lines)
        return {"lines": self.lines, "paragraphs": self.paras, "tables": self.tables, "stamps": self.stamps,
                "signatures": self.sigs, "text": text, "size": [W, H], "dpi": DPI}


# --- druhy dokumentů -------------------------------------------------------------------------------------------------
def doc_letter(p: Page) -> None:
    r = p.rng
    for s in T.address(r):
        p.text(1450, p.y, s, p.font(10.5))
        p.y += pt(10.5) * 1.35
    p.y += 120
    p.text(MARGIN, p.y, f"V Praze dne {T.date(r)}", p.font(10.5))
    p.y += 140
    p.text(MARGIN, p.y, f"Věc: {r.choice(T.HEADINGS)} – č. j. {r.randint(100, 9999)}/{r.choice([2025, 2026])}", p.font(11, 1))
    p.y += 130
    for _ in range(3):
        p.paragraph(p.para_text(3), MARGIN, W - MARGIN, align=r.choice(["left", "justify"]), indent=r.choice([0, 90]))
    p.y += 60
    p.text(MARGIN, p.y, "S pozdravem", p.font(10.5))
    p.y += 120
    sig_y = p.y
    p.y += 190
    name = r.choice(T.NAMES)
    p.text(MARGIN, p.y, name, p.font(10.5))
    p.signature(MARGIN + 20, sig_y)
    p.stamp(MARGIN + 1050, sig_y + 120, ["ZKUŠEBNÍ ÚŘAD", "PRAHA 1", T.date(r)])


def doc_form(p: Page) -> None:
    r = p.rng
    p.text(MARGIN, p.y, "Žádost o vydání potvrzení", p.font(15, 1))
    p.y += 160
    fields = [("Jméno a příjmení", r.choice(T.NAMES)), ("Datum narození", T.date(r)),
              ("Číslo dokladu", f"{r.randint(100000, 999999)}"), ("Adresa", ", ".join(T.address(r)[1:])),
              ("Telefon", f"+420 {r.randint(600, 799)} {r.randint(100, 999)} {r.randint(100, 999)}"),
              ("Počet příloh", str(r.randint(0, 9)))]
    p.table(MARGIN, [700, W - 2 * MARGIN - 700], [[a, b] for a, b in fields], size=10, header=False)
    p.y += 40
    p.text(MARGIN, p.y, "Účel potvrzení:", p.font(10.5, 1))
    p.y += 80
    for opt in ["zaměstnavatel", "škola", "úřad", "jiné"]:
        p.d.rectangle([MARGIN, p.y + 8, MARGIN + 40, p.y + 48], outline=0, width=3)
        on = r.random() < 0.3
        if on:
            p.d.line([(MARGIN + 6, p.y + 28), (MARGIN + 18, p.y + 44), (MARGIN + 36, p.y + 12)], fill=0, width=4)
        box = p.text(MARGIN + 70, p.y, opt, p.font(10.5), record=False)
        p.lines.append({"text": ("☒ " if on else "☐ ") + opt, "box": [MARGIN, box[1], box[2], box[3]]})
        p.y += 72
    p.y += 50
    p.paragraph(p.para_text(2), MARGIN, W - MARGIN, size=9.5)
    rows = [["Položka", "Počet", "Poplatek"]] + [[r.choice(T.ITEMS), str(r.randint(1, 5)), T.money(r.choice([50, 100, 200, 500]))]
                                                 for _ in range(4)]
    p.table(MARGIN, [1200, 300, 420], rows, size=9.5, aligns="lrr")
    p.text(MARGIN, p.y + 60, f"Dne {T.date(r)}", p.font(10.5))
    p.signature(1500, p.y + 10)


def doc_table(p: Page, ruled: bool = True) -> None:
    r = p.rng
    p.text(MARGIN, p.y, f"Faktura č. {r.randint(2026000, 2026999)}", p.font(15, 1))
    p.y += 150
    p.paragraph(f"Datum vystavení: {T.date(r)}    Splatnost: {T.date(r)}    Variabilní symbol: {r.randint(10**7, 10**8 - 1)}",
                MARGIN, W - MARGIN, size=10)
    rows = [["Č.", "Položka", "Množství", "Cena za kus", "Celkem"]] + T.invoice_rows(r, r.randint(9, 14))
    total = sum(float(x[4].replace(" ", "").replace(",", ".")) for x in rows[1:])
    rows.append(["", "Celkem bez DPH", "", "", T.money(total)])
    p.table(MARGIN, [130, 900, 270, 330, 290], rows, size=9.5, ruled=ruled, aligns="llrrr")
    p.paragraph(p.para_text(2), MARGIN, W - MARGIN, size=10)


def doc_article(p: Page) -> None:
    r = p.rng
    p.paragraph(r.choice(T.TITLES), MARGIN, W - MARGIN, size=16, style=1, align="center")
    p.paragraph(", ".join(r.sample(T.NAMES, 3)), MARGIN, W - MARGIN, size=10.5, style=2, align="center")
    p.paragraph("Abstrakt: " + p.para_text(3), MARGIN + 120, W - MARGIN - 120, size=9.5, align="justify")
    top = p.y
    gutter = 80
    mid = (W - 2 * MARGIN - gutter) / 2
    cols = [(MARGIN, MARGIN + mid), (MARGIN + mid + gutter, W - MARGIN)]
    for ci, (x0, x1) in enumerate(cols):
        p.y = top
        for k in range(2):
            p.paragraph(T.HEADINGS[ci * 2 + k], x0, x1, size=11, style=1, gap=0.3)
            p.paragraph(p.para_text(4), x0, x1, size=9.5, align="justify", hyphen=True, indent=60)
    p.y = max(p.y, top) + 40


def doc_lab(p: Page) -> None:
    r = p.rng
    p.text(MARGIN, p.y, "Výsledky laboratorního vyšetření", p.font(14, 1))
    p.y += 140
    p.text(MARGIN, p.y, f"Odběr: {T.date(r)} 7:{r.randint(10, 59)}    Vzorek č. {r.randint(10**6, 10**7 - 1)}", p.font(10))
    p.y += 120
    rows = [["Vyšetření", "Výsledek", "Jednotka", "Referenční mez", ""]] + T.lab_rows(r, r.randint(10, 15))
    p.table(MARGIN, [620, 300, 300, 520, 120], rows, size=9.5, ruled=r.random() < 0.5, aligns="lrllc")
    p.paragraph("Poznámka: " + p.para_text(2), MARGIN, W - MARGIN, size=9.5, style=2)


KINDS = {"dopis": doc_letter, "formular": doc_form, "tabulka": doc_table,
         "tabulka_bez": lambda p: doc_table(p, ruled=False), "clanek": doc_article, "lab": doc_lab}
FAMILIES = ["sans", "serif", "dejavu", "mono"]


def make(kind: str, family: str, dmg: str):
    """→ (obraz RGB, pravda, přípona souboru). Semínko je z názvu, takže stejný případ vyjde vždy stejně."""
    seed = zlib.crc32(f"{kind}/{family}".encode())
    p = Page(family, random.Random(seed))
    KINDS[kind](p)
    truth = p.truth()
    img, ext, info = damage.apply(p.img, dmg, random.Random(seed ^ zlib.crc32(dmg.encode())))
    truth.update({"kind": kind, "font": family, "damage": dmg, "damage_info": info})
    return img, truth, ext


def case_list(quick: bool = False) -> list[tuple[str, str, str]]:
    fams = FAMILIES[:2] if quick else FAMILIES
    out = []
    for i, kind in enumerate(KINDS):
        for j, fam in enumerate(fams):
            for k, dmg in enumerate(damage.DAMAGES):
                if quick and (i + j + k) % 3:
                    continue
                out.append((kind, fam, dmg))
    return out


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    cases = case_list("--rychle" in sys.argv)
    for kind, fam, dmg in cases:
        name = f"{kind}_{fam}_{dmg}"
        img, truth, ext = make(kind, fam, dmg)
        img.save(os.path.join(out, name + ext), quality=72) if ext == ".jpg" else img.save(os.path.join(out, name + ext))
        with open(os.path.join(out, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(truth, f, ensure_ascii=False)
    print(len(cases), "případů do", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
