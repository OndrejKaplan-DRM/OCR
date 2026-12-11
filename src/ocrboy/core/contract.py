"""Smlouva OCR-boy → PDF-boy (krok B): model stránky v bodech stránky PDF, bez obrazů.

PDF-boy volá `OCRboy-cli prevod SOUBOR --proces MODEL.json --profil rychly` a z modelu staví textovou vrstvu kopie
(slovo po slovu na jeho místo), hledání a export. Proto rámečky v **bodech stránky PDF** (1/72 palce, počátek vlevo
nahoře, jako PyMuPDF), ne v obrazových bodech upravené stránky, kde čtou motory (core/geom.py je vrací zpět).

Verze: `"smlouva": 1`. Přidat pole smí OCR-boy kdykoli (PDF-boy neznámá pole přeskočí); přejmenovat nebo změnit význam jen
se zvednutím verze (PDF-boy neznámou hlavní verzi odmítne hláškou, ne pádem). Popis polí: docs/SMLOUVA.md."""
from __future__ import annotations

from . import geom
from . import model as M

VERSION = 1


def word_state(w: M.Word) -> str:
    if w.kind == "rukou":
        return "rukou"
    states = {ch.state for ch in w.chars}
    if states & {M.UNSURE, M.ONE}:
        return "nejiste"
    if M.FIXED in states:
        return "opraveno"
    return "ok"


def why(w: M.Word) -> list[str]:
    """Stopy „proč“: co o slově rozhodlo, krátce a česky (pro okno, PDF-boy a pro ladění)."""
    out = []
    for ch in w.chars:
        if ch.ab:
            a, _sep, b = ch.ab.partition("|")
            out.append(f"„{ch.c}“: motory {a or '∅'} / {b or '∅'}" + (" – rozhodl důkaz" if ch.state == M.VOTED else ""))
        elif ch.state == M.ONE:
            out.append(f"„{ch.c}“: četl jen jeden motor")
        elif ch.state == M.VOTED and ch.alts:
            out.append(f"„{ch.c}“ místo „{ch.alts[0][0]}“ – rozhodla kontrola")
        if ch.drop:
            out.append(f"před „{ch.c}“ vynecháno „{ch.drop}“ (viděl jen motor B)")
    if w.note:
        out.append(w.note)
    return out


def _cells(block: M.Block, steps, src) -> list[dict]:
    return [{"r": c.r, "c": c.c, "rs": c.rs, "cs": c.cs, "box": geom.box_to_points(steps, src, c.box), "text": c.text}
            for c in block.cells]


def page_dict(page: M.Page) -> dict:
    steps, src = page.prep.get("geom", []), dict(page.prep.get("body", {}))
    src.setdefault("dpi", page.dpi)
    to_pt = lambda b: geom.box_to_points(steps, src, b)  # noqa: E731
    lines = []
    for ln in page.lines:
        words = [{"text": w.text, "box": to_pt(w.box), "stav": word_state(w), "jistota": round(float(w.conf), 3),
                  **({"tucne": True} if w.bold else {}), **({"proc": why(w)} if why(w) else {})} for w in ln.words]
        lines.append({"box": to_pt(ln.box), "velikost": ln.size, "slova": words, **({"priznaky": ln.flags} if ln.flags else {})})
    blocks, tables = [], []
    for b in page.blocks:
        if b.kind == "table":
            tables.append({"box": to_pt(b.box), "radku": b.rows, "sloupcu": b.cols, "linky": b.ruled,
                           "bunky": _cells(b, steps, src)})
        else:
            blocks.append({"druh": b.kind, "box": to_pt(b.box), "zarovnani": b.align, "text": b.text})
    k = 72.0 / (src.get("dpi") or 72.0)
    size = [round(src["w"], 2), round(src["h"], 2)] if "w" in src else None
    st = page.stats or M.page_stats(page)
    return {
        "strana": page.index + 1,
        "rozmer": size or _guess_size(page, steps, src, k),
        "zdroj": "vrstva" if page.prep.get("zdroj") == "vrstva" else "ocr",
        "otoceni": int((page.prep.get("osd") or [0])[0]) if any(s.get("k") == "rot90" for s in steps) else 0,
        "semafor": st.get("semafor", ""),
        "radky": lines,
        "bloky": blocks,
        "tabulky": tables,
        "znacky": [{"box": to_pt(m["box"]), "druh": m["role"]} for m in page.marks],
        "kontroly": page.checks,
        "kroky": page.prep.get("kroky", []),
    }


def _guess_size(page: M.Page, steps, src, k: float) -> list[float]:
    """Obrázek bez PDF: rozměr zdroje v bodech podle DPI (rohy upravené stránky zpět)."""
    b = geom.box_to_points(steps, src, (0, 0, page.width, page.height))
    return [round(b[2] - min(0.0, b[0]), 2), round(b[3] - min(0.0, b[1]), 2)]


def contract(doc: M.Document, profile: str = "") -> dict:
    from .. import __version__
    return {"smlouva": VERSION, "nastroj": "OCR-boy", "verze": __version__, "profil": profile,
            "jednotky": "body stránky PDF (1/72 palce), počátek vlevo nahoře",
            "strany": [page_dict(p) for p in doc.pages]}
