"""Příkazová řádka OCR-boy (a rozhraní pro okno i PDF-boy).

    python -m ocrboy.cli prevod SOUBOR [--docx] [--xlsx] [--txt] [--md] [--json] [--strany 1-3] [--vystup SLOŽKA]
    python -m ocrboy.cli prevod SOUBOR --proces VÝSTUP.json     # pro okno: průběh po řádcích na stdout, výsledek do souboru
    python -m ocrboy.cli stav                                   # motory, modely, verze

Bez voleb výstupu vznikne DOCX i XLSX vedle originálu jako „název (ocr).docx“. Existující soubor se nikdy nepřepíše
(přidá se „ (2)“). Návratový kód: 0 hotovo, 1 chyba, 2 špatné volby."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time


def _pages(spec: str | None) -> list[int] | None:
    if not spec:
        return None
    out = []
    for part in spec.replace(" ", "").split(","):
        if "-" in part:
            a, b = part.split("-", 1)
            out += list(range(int(a) - 1, int(b)))
        elif part:
            out.append(int(part) - 1)
    return out


def free_path(path: str) -> str:
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    k = 2
    while os.path.exists(f"{base} ({k}){ext}"):
        k += 1
    return f"{base} ({k}){ext}"


def _atomic(path: str, writer) -> str:
    path = free_path(path)
    tmp = path + ".part"
    writer(tmp)
    os.replace(tmp, path)
    return path


def convert(src: str, outdir: str | None, want: set[str], pages=None, progress=None) -> dict:
    from .core import pipeline
    from .export import docx_out, text_out, xlsx_out
    t = time.perf_counter()
    if progress:
        progress("motory")
    eng = pipeline.Engines()
    try:
        from .core import load
        sources = load.load(src, pages)
        from .core import model as M
        doc = M.Document(src, engines=eng.info())
        images = []
        for k, s in enumerate(sources):
            if progress:
                progress(f"strana {k + 1}/{len(sources)}")
            page, p = pipeline.run_page(s, eng)
            doc.pages.append(page)
            images.append(p.rgb)
    finally:
        eng.close()
    base = os.path.join(outdir or os.path.dirname(os.path.abspath(src)), os.path.splitext(os.path.basename(src))[0] + " (ocr)")
    out = {}
    if "docx" in want:
        out["docx"] = _atomic(base + ".docx", lambda p: docx_out.write(doc, p, images))
    if "xlsx" in want:
        out["xlsx"] = _atomic(base + ".xlsx", lambda p: xlsx_out.write(doc, p))
    if "txt" in want:
        out["txt"] = _atomic(base + ".txt", lambda p: open(p, "w", encoding="utf-8").write(text_out.plain(doc)))
    if "md" in want:
        out["md"] = _atomic(base + ".md", lambda p: open(p, "w", encoding="utf-8").write(text_out.markdown(doc)))
    if "json" in want:
        out["json"] = _atomic(base + ".json", lambda p: open(p, "w", encoding="utf-8").write(text_out.to_json(doc)))
    stats = [pg.stats for pg in doc.pages]
    return {"vystupy": out, "stran": len(doc.pages), "cas_s": round(time.perf_counter() - t, 1), "strany": stats}


def status() -> dict:
    from . import __version__, paths
    files = {}
    for rel in ("tessdata/ces.traineddata", "tessdata/eng.traineddata", "tessdata/osd.traineddata", "paddle/latin_rec.onnx",
                "paddle/det_mobile.onnx"):
        p = os.path.join(paths.models_dir(), rel)
        files[rel] = os.path.getsize(p) if os.path.exists(p) else None
    try:
        import tesserocr
        tv = tesserocr.tesseract_version().split()[1]
    except Exception as e:                                    # chybí knihovna: stav to má říct, ne spadnout
        tv = f"chybí ({e})"
    return {"verze": __version__, "modely": paths.models_dir(), "soubory": files, "tesseract": tv}


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")     # Windows cp1252 neunese „ě“ (lekce PDF-boy)
    ap = argparse.ArgumentParser(prog="OCRboy-cli", description="OCR se dvěma motory a kontrolou jistoty")
    sub = ap.add_subparsers(dest="cmd")
    pv = sub.add_parser("prevod", help="rozpoznat soubor a uložit výstupy")
    pv.add_argument("soubor")
    for k in ("docx", "xlsx", "txt", "md", "json"):
        pv.add_argument("--" + k, action="store_true")
    pv.add_argument("--strany")
    pv.add_argument("--vystup")
    pv.add_argument("--proces", help="pro okno: model dokumentu do tohoto souboru, průběh na stdout")
    sub.add_parser("stav", help="motory a modely")
    a = ap.parse_args(argv)
    if a.cmd == "stav":
        print(json.dumps(status(), ensure_ascii=False, indent=1))
        return 0
    if a.cmd != "prevod":
        ap.print_help()
        return 2
    if not os.path.exists(a.soubor):
        print("Soubor neexistuje:", a.soubor)
        return 1
    if a.proces:
        return _process(a.soubor, a.proces, _pages(a.strany))
    want = {k for k in ("docx", "xlsx", "txt", "md", "json") if getattr(a, k)} or {"docx", "xlsx"}
    try:
        res = convert(a.soubor, a.vystup, want, _pages(a.strany), progress=lambda m: print("…", m, flush=True))
    except Exception as e:                                   # chyba vstupu (heslo, poškozený soubor) → čitelná věta, kód 1
        print("Chyba:", e)
        return 1
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


def _process(src: str, out_json: str, pages) -> int:
    """Běh pro okno: průběh jako řádky JSON na stdout; model dokumentu a upravené obrazy stran do složky vedle out_json."""
    import numpy as np
    from PIL import Image

    from .core import load, pipeline
    from .core import model as M
    folder = os.path.dirname(os.path.abspath(out_json))
    def say(**kw):
        print(json.dumps(kw, ensure_ascii=False), flush=True)
    try:
        say(krok="motory")
        eng = pipeline.Engines()
        sources = load.load(src, pages)
        doc = M.Document(src, engines=eng.info())
        for k, s in enumerate(sources):
            say(krok="strana", strana=k + 1, stran=len(sources))
            page, p = pipeline.run_page(s, eng)
            doc.pages.append(page)
            Image.fromarray(np.ascontiguousarray(p.rgb)).save(os.path.join(folder, f"strana_{k + 1}.png"))
        eng.close()
        with open(out_json + ".part", "w", encoding="utf-8") as f:
            json.dump(doc.to_dict(), f, ensure_ascii=False)
        os.replace(out_json + ".part", out_json)
        say(krok="hotovo", stran=len(doc.pages))
        return 0
    except Exception as e:
        say(krok="chyba", zprava=str(e))
        return 1


if __name__ == "__main__":
    sys.exit(main())
