"""Uložení modelu dokumentu (i s opravami z okna) do souboru zvoleného formátu; zápis přes dočasný soubor."""
from __future__ import annotations

import os

from ..core import model as M


def write(doc: M.Document, kind: str, path: str, images: list[str], mark: bool) -> None:
    """Výstup ze stávajícího modelu (i s opravami z okna) do souboru; zápis přes dočasný soubor."""
    tmp = path + ".part"
    if kind == "docx":
        import numpy as np
        from PIL import Image

        from ..export import docx_out
        arrays = [np.asarray(Image.open(p).convert("RGB")) if os.path.exists(p) else None for p in images]
        docx_out.write(doc, tmp, arrays, mark)
    elif kind == "xlsx":
        from ..export import xlsx_out
        xlsx_out.write(doc, tmp)
    else:
        from ..export import text_out
        text = {"txt": text_out.plain, "md": text_out.markdown, "json": text_out.to_json}[kind](doc)
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
    os.replace(tmp, path)
