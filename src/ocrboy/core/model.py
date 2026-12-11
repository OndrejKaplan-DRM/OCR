"""Model dokumentu: stránka → blok → řádek → slovo → znak, se stavem jistoty každého znaku.

Souřadnice jsou v obrazových bodech **upravené** stránky (po narovnání), tedy v obraze, který okno ukazuje vlevo.
Do JSON se ukládá všechno kromě obrazů; `SCHEMA` se zvedá při každé nezpětně kompatibilní změně (čte ho PDF-boy)."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

SCHEMA = 1

# stav znaku
OK = "ok"            # oba motory přečetly totéž
VOTED = "vote"       # motory se lišily, rozhodl silný důkaz
UNSURE = "unsure"    # nejisté: ukázat uživateli
FIXED = "fixed"      # opravil uživatel
ONE = "one"          # četl jen jeden motor (druhý řádek nevidí); bez dalšího důkazu = nejisté

Box = tuple[int, int, int, int]


@dataclass
class Char:
    c: str
    box: Box
    state: str = OK
    alts: list[tuple[str, float]] = field(default_factory=list)   # varianty od motorů (znak, pravděpodobnost 0–1)
    ab: str = ""          # neshoda motorů „znak A|znak B“ (∅ = motor znak neviděl); pro kalibraci a okno
    drop: str = ""        # znak, který před tímto znakem viděl jen motor B a nevložil se


@dataclass
class Word:
    text: str
    box: Box
    chars: list[Char] = field(default_factory=list)
    conf: float = 1.0
    bold: bool = False
    italic: bool = False
    note: str = ""        # výsledek kontroly bez čtení písmen („součet ✓“, „IČO ✗“ …)
    kind: str = ""        # "rukou" = nejspíš rukopis (nečitelný, ke kontrole; krok 2a), jinak tisk

    @property
    def unsure(self) -> bool:
        return any(ch.state in (UNSURE, ONE) for ch in self.chars)


@dataclass
class Line:
    box: Box
    words: list[Word] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)   # "chybi" (méně znaků než v obraze), "navic", "jen_a", "jen_b"
    ink: int = 0              # odhad počtu znaků z obrazu (bez rozpoznávání)
    size: float = 0.0         # výška písma v bodech (z třídy velikosti stránky, po půl bodech)
    base: int = 0             # účaří (y v obraze upravené stránky)
    xh: float = 0.0           # výška malých písmen v obrazových bodech (třída velikosti stránky)
    anchor: str = ""          # l / r / c: ke které straně řádek ve výstupu přikotvit (vodítko zarovnání)

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)

    @property
    def n_chars(self) -> int:
        return sum(len(w.text) for w in self.words)


@dataclass
class Cell:
    r: int
    c: int
    box: Box
    rs: int = 1
    cs: int = 1
    lines: list[Line] = field(default_factory=list)

    @property
    def text(self) -> str:
        return " ".join(ln.text for ln in self.lines)


@dataclass
class Block:
    kind: str                     # "para", "heading", "table", "image", "rule"
    box: Box
    lines: list[Line] = field(default_factory=list)
    cells: list[Cell] = field(default_factory=list)
    rows: int = 0
    cols: int = 0
    ruled: bool = False
    align: str = "left"           # left, center, right, justify
    indent: float = 0.0           # odsazení první řádky (body stránky)
    left: float = 0.0             # levý okraj bloku od okraje stránky (body)
    role: str = ""                # u obrázku: "stamp", "signature", "figure"
    column: int = 0
    breaks: bool = False          # zachovat konce řádků (adresa, seznam krátkých řádků), ne slévat do odstavce

    @property
    def text(self) -> str:
        if self.kind == "table":
            rows = []
            for r in range(self.rows):
                rows.append("\t".join(c.text for c in sorted((c for c in self.cells if c.r == r), key=lambda c: c.c)))
            return "\n".join(rows)
        if self.breaks:
            return "\n".join(ln.text for ln in self.lines)
        return join_lines([ln.text for ln in self.lines])


@dataclass
class Page:
    index: int
    width: int
    height: int
    dpi: float
    blocks: list[Block] = field(default_factory=list)
    lines: list[Line] = field(default_factory=list)     # všechny řádky v pořadí čtení (i ty v tabulkách)
    flags: list[str] = field(default_factory=list)
    prep: dict = field(default_factory=dict)            # co předúprava udělala (otočení, sklon, fotka, zvětšení)
    stats: dict = field(default_factory=dict)
    times: dict = field(default_factory=dict)
    guides: list = field(default_factory=list)          # svislá vodítka zarovnání [{x, k: l/r/c, n, y0, y1}]
    checks: list = field(default_factory=list)          # kontroly bez čtení písmen [{druh, ok, text, slova}]
    typo: dict = field(default_factory=dict)            # třídy velikostí písma, poměr malých písmen a verzálek
    marks: list = field(default_factory=list)           # razítka, podpisy, čárové kódy [{box, role}]
    rules: list = field(default_factory=list)           # linky nalezené v obraze [x0, y0, x1, y1] (tabulky, oddělovače)

    def words(self):
        for ln in self.lines:
            yield from ln.words


@dataclass
class Document:
    source: str
    pages: list[Page] = field(default_factory=list)
    engines: dict = field(default_factory=dict)
    schema: int = SCHEMA

    def to_dict(self) -> dict:
        return asdict(self)


def page_stats(page: Page) -> dict:
    """Souhrn stránky pro okno a semafor (čistý Python: volá ho i okno po ruční opravě)."""
    chars = [c for w in page.words() for c in w.chars]
    words = list(page.words())
    by = {s: sum(1 for c in chars if c.state == s) for s in (OK, VOTED, UNSURE, ONE)}
    unsure_w = sum(1 for w in words if w.unsure)
    flagged_l = sum(1 for ln in page.lines if ln.flags)
    agree = by[OK] / max(1, len(chars))
    light = "zelena"
    if unsure_w / max(1, len(words)) > 0.15 or flagged_l / max(1, len(page.lines)) > 0.3:
        light = "cervena"
    elif unsure_w or flagged_l or page.flags:
        light = "zluta"
    return {"znaku": len(chars), "slov": len(words), "radku": len(page.lines), "stavy": by,
            "slov_ke_kontrole": unsure_w, "radku_ke_kontrole": flagged_l, "shoda": round(agree, 4), "semafor": light}


def join_lines(lines: list[str]) -> str:
    """Řádky odstavce → souvislý text: spojovník na konci řádku a malé písmeno dál = rozdělené slovo (bez mezery)."""
    out = ""
    for s in lines:
        s = s.strip()
        if not s:
            continue
        if not out:
            out = s
        elif out.endswith("-") and len(out) > 1 and out[-2].isalpha() and s[:1].islower():
            out = out[:-1] + s
        else:
            out += " " + s
    return out


def from_dict(d: dict) -> Document:
    def box(b):
        return tuple(int(v) for v in b)

    def line(x):
        words = [Word(w["text"], box(w["box"]), [Char(c["c"], box(c["box"]), c["state"], [tuple(a) for a in c["alts"]],
                                                       c.get("ab", ""), c.get("drop", ""))
                                                  for c in w["chars"]], w["conf"], w["bold"], w["italic"],
                      w.get("note", ""), w.get("kind", ""))
                 for w in x["words"]]
        return Line(box(x["box"]), words, x["flags"], x["ink"], x["size"], x.get("base", 0), x.get("xh", 0.0),
                    x.get("anchor", ""))
    doc = Document(d["source"], engines=d.get("engines", {}), schema=d.get("schema", SCHEMA))
    for p in d["pages"]:
        page = Page(p["index"], p["width"], p["height"], p["dpi"], flags=p["flags"], prep=p["prep"], stats=p["stats"],
                    times=p["times"], guides=p.get("guides", []), checks=p.get("checks", []), typo=p.get("typo", {}),
                    marks=p.get("marks", []), rules=p.get("rules", []))
        page.lines = [line(x) for x in p["lines"]]
        for b in p["blocks"]:
            cells = [Cell(c["r"], c["c"], box(c["box"]), c["rs"], c["cs"], [line(x) for x in c["lines"]]) for c in b["cells"]]
            page.blocks.append(Block(b["kind"], box(b["box"]), [line(x) for x in b["lines"]], cells, b["rows"], b["cols"],
                                     b["ruled"], b["align"], b["indent"], b["left"], b["role"], b["column"],
                                     b.get("breaks", False)))
        doc.pages.append(page)
    return doc
