"""Text, Markdown a JSON. Text: odstavce bez tvrdých zalomení, tabulky s tabulátory (vložení do Excelu rozdělí sloupce)."""
from __future__ import annotations

import json

from ..core import model as M
from . import clean, form


def plain(doc: M.Document) -> str:
    out = []
    for pi, page in enumerate(doc.pages):
        if pi:
            out.append("\f")
        for b in page.blocks:
            if b.kind in ("image", "rule"):
                continue
            if b.kind == "table" and not b.ruled:       # formulář: řady a sloupce podle zdroje, oddělené tabulátory
                out.append("\n".join("\t".join(r) for r in form.grid(b)))
                continue
            out.append(clean.text(b.text))
    return "\n\n".join(out).replace("\n\n\f\n\n", "\n\f\n") + "\n"


def markdown(doc: M.Document) -> str:
    out = []
    for pi, page in enumerate(doc.pages):
        if pi:
            out.append("---")
        for b in page.blocks:
            if b.kind == "heading":
                out.append("## " + clean.text(b.text))
            elif b.kind == "para":
                t = clean.text(b.text)
                out.append(t.replace("\n", "  \n") if b.breaks else t)
            elif b.kind == "table":
                grid = [[""] * b.cols for _ in range(b.rows)]
                for c in b.cells:
                    grid[c.r][c.c] = clean.text(c.text).replace("|", "\\|")
                rows = ["| " + " | ".join(r) + " |" for r in grid]
                rows.insert(1, "|" + "---|" * b.cols)
                out.append("\n".join(rows))
            elif b.kind == "image":
                out.append(f"*[{'razítko' if b.role == 'stamp' else 'podpis' if b.role == 'signature' else 'obrázek'}]*")
            elif b.kind == "rule":
                out.append("***")
    return "\n\n".join(out) + "\n"


def to_json(doc: M.Document, profile: str = "") -> str:
    """Model dokumentu (okno, `from_dict`) + smlouva pro PDF-boy pod klíčem „pdf“ a verze smlouvy (docs/SMLOUVA.md)."""
    from ..core import contract
    d = doc.to_dict()
    c = contract.contract(doc, profile)
    d["smlouva"], d["pdf"] = c.pop("smlouva"), c
    return json.dumps(d, ensure_ascii=False, default=float)
