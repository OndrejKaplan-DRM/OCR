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

    @property
    def unsure(self) -> bool:
        return any(ch.state in (UNSURE, ONE) for ch in self.chars)


@dataclass
class Line:
    box: Box
    words: list[Word] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)   # "chybi" (méně znaků než v obraze), "navic", "jen_a", "jen_b"
    ink: int = 0              # odhad počtu znaků z obrazu (bez rozpoznávání)
    size: float = 0.0         # výška písma v bodech (odhad)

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
                                                  for c in w["chars"]], w["conf"], w["bold"], w["italic"])
                 for w in x["words"]]
        return Line(box(x["box"]), words, x["flags"], x["ink"], x["size"])
    doc = Document(d["source"], engines=d.get("engines", {}), schema=d.get("schema", SCHEMA))
    for p in d["pages"]:
        page = Page(p["index"], p["width"], p["height"], p["dpi"], flags=p["flags"], prep=p["prep"], stats=p["stats"],
                    times=p["times"])
        page.lines = [line(x) for x in p["lines"]]
        for b in p["blocks"]:
            cells = [Cell(c["r"], c["c"], box(c["box"]), c["rs"], c["cs"], [line(x) for x in c["lines"]]) for c in b["cells"]]
            page.blocks.append(Block(b["kind"], box(b["box"]), [line(x) for x in b["lines"]], cells, b["rows"], b["cols"],
                                     b["ruled"], b["align"], b["indent"], b["left"], b["role"], b["column"],
                                     b.get("breaks", False)))
        doc.pages.append(page)
    return doc
