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


def convert(src: str, outdir: str | None, want: set[str], pages=None, progress=None, profile: str = "plny") -> dict:
    from .core import pipeline
    from .export import docx_out, text_out, xlsx_out
    t = time.perf_counter()
    if progress:
        progress("motory")
    eng = pipeline.Engines(profile=profile)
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
    from .core import witness
    witness.document(doc)                               # opakování napříč stranami (krok A)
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
        out["json"] = _atomic(base + ".json", lambda p: open(p, "w", encoding="utf-8").write(text_out.to_json(doc, profile)))
    stats = [pg.stats for pg in doc.pages]
    return {"vystupy": out, "stran": len(doc.pages), "cas_s": round(time.perf_counter() - t, 1), "strany": stats}


def status() -> dict:
    from . import __version__, paths
    files = {}
    for rel in ("tessdata/ces.traineddata", "tessdata/eng.traineddata", "tessdata/osd.traineddata",
                "tessdata_fast/ces.traineddata", "paddle/latin_rec.onnx",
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
    pv.add_argument("--profil", choices=["plny", "rychly"], default="plny",
                    help="plny = oba motory na každém řádku; rychly = asi 2× rychlejší (D-022), pro vložení do jiných nástrojů")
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
        return _process(a.soubor, a.proces, _pages(a.strany), a.profil)
    want = {k for k in ("docx", "xlsx", "txt", "md", "json") if getattr(a, k)} or {"docx", "xlsx"}
    try:
        res = convert(a.soubor, a.vystup, want, _pages(a.strany), progress=lambda m: print("…", m, flush=True),
                      profile=a.profil)
    except Exception as e:                                   # chyba vstupu (heslo, poškozený soubor) → čitelná věta, kód 1
        print("Chyba:", e)
        return 1
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


def _process(src: str, out_json: str, pages, profile: str = "plny") -> int:
    """Běh pro okno: průběh jako řádky JSON na stdout (a do prubeh.jsonl pro přehrání), model dokumentu a obrazy stran
    do složky vedle out_json. Obrazy v průběhu: původní stránka (zmenšená), upravená stránka, mapa detektoru."""
    import threading

    import numpy as np
    from PIL import Image

    from .core import load, pipeline, witness
    from .core import model as M
    folder = os.path.dirname(os.path.abspath(out_json))
    log = open(os.path.join(folder, "prubeh.jsonl"), "w", encoding="utf-8")
    lock = threading.Lock()
    t0 = time.perf_counter()
    cur = {"strana": 0}

    def say(krok, **kw):
        kw = {k: v for k, v in kw.items() if not isinstance(v, np.ndarray)} | _images(krok, kw, folder, cur["strana"])
        msg = json.dumps(dict(krok=krok, t=round(time.perf_counter() - t0, 3), strana=cur["strana"], **kw),
                         ensure_ascii=False, default=float)
        with lock:
            print(msg, flush=True)
            log.write(msg + "\n")
    try:
        say("motory")
        eng = pipeline.Engines(profile=profile)
        sources = load.load(src, pages)
        doc = M.Document(src, engines=eng.info())
        say("nacteno", stran=len(sources), soubor=os.path.basename(src), velikost=os.path.getsize(src))
        for k, s in enumerate(sources):
            cur["strana"] = k + 1
            say("strana", stran=len(sources))
            page, p = pipeline.run_page(s, eng, say)
            doc.pages.append(page)
            Image.fromarray(np.ascontiguousarray(p.rgb)).save(os.path.join(folder, f"strana_{k + 1}.png"))
            part = os.path.join(folder, f"strana_{k + 1}.json")
            with open(part, "w", encoding="utf-8") as f:
                json.dump(M.Document(src, [page], doc.engines).to_dict(), f, ensure_ascii=False)
            say("strana_hotova", stran=len(sources), model=part, obraz=os.path.join(folder, f"strana_{k + 1}.png"),
                cas=sum(page.times.values()), ke_kontrole=page.stats.get("slov_ke_kontrole", 0))
        eng.close()
        witness.document(doc)                       # opakování napříč stranami (krok A)
        from .export import text_out
        with open(out_json + ".part", "w", encoding="utf-8") as f:
            f.write(text_out.to_json(doc, profile))
        os.replace(out_json + ".part", out_json)
        say("hotovo", stran=len(doc.pages))
        return 0
    except Exception as e:
        say("chyba", zprava=str(e))
        return 1
    finally:
        log.close()


def _images(krok: str, kw: dict, folder: str, page: int) -> dict:
    """Obrazy z průběhu → soubory (okno je čte z disku): původní stránka zmenšená na 1600 bodů, upravená stránka JPEG,
    mapa detektoru jako šedý PNG. Vrátí cesty a rozměry pro JSON."""
    import cv2
    import numpy as np
    out: dict = {}
    if krok == "puvodni" and isinstance(kw.get("obraz"), np.ndarray):
        im = kw["obraz"]
        k = min(1.0, 1600 / max(im.shape[:2]))
        small = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im
        path = os.path.join(folder, f"puvodni_{page}.jpg")
        cv2.imwrite(path, cv2.cvtColor(np.ascontiguousarray(small), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 85])
        out = {"obraz": path, "w": int(im.shape[1]), "h": int(im.shape[0]), "meritko": k}
    elif krok == "upraveno" and isinstance(kw.get("obraz"), np.ndarray):
        im = kw["obraz"]
        path = os.path.join(folder, f"nahled_{page}.jpg")
        cv2.imwrite(path, cv2.cvtColor(np.ascontiguousarray(im), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
        out = {"obraz": path, "w": int(im.shape[1]), "h": int(im.shape[0])}
    elif krok == "mapa" and isinstance(kw.get("mapa"), np.ndarray):
        path = os.path.join(folder, f"mapa_{page}.png")
        cv2.imwrite(path, np.clip(kw["mapa"] * 255, 0, 255).astype(np.uint8))
        out = {"obraz": path}
    if "rohy" in kw and kw["rohy"] is not None:
        out["rohy"] = [[round(float(x), 1), round(float(y), 1)] for x, y in kw["rohy"]]
    return out


if __name__ == "__main__":
    sys.exit(main())
