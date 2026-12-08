"""Celý běh: soubor → stránky → předúprava → značky a linky → řádky → dva motory → hlasování → kontroly → rozvržení.

Motory se vytvoří jednou (`Engines`) a čtou stránku po stránce. Tesseract a PP-OCRv5 běží souběžně ve dvou vláknech
(obě knihovny pouštějí GIL), takže na dvou jádrech T460 je stránka zhruba tak rychlá jako pomalejší z motorů."""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from .. import paths
from . import checks, layout, load, prep, vote
from . import model as M
from .eng_pp import Detector, Recognizer
from .eng_tess import Tess

PAD_A = 10                 # bílý okraj výřezu pro Tesseract (PP chce těsný výřez, Tesseract trochu okraje)


class Engines:
    def __init__(self, lang: str = "ces", threads: int = 2):
        self.tessdata = paths.tessdata()
        self.tess = Tess(self.tessdata, lang)
        self.det = Detector(paths.paddle(""), threads)
        self.rec = Recognizer(paths.paddle(""), threads)
        self.pool = ThreadPoolExecutor(2)
        self.lang = lang

    def info(self) -> dict:
        import tesserocr
        return {"A": f"Tesseract {tesserocr.tesseract_version().split()[1]} tessdata_best {self.lang}",
                "B": "PP-OCRv5 latin mobile (ONNX)", "detekce": "PP-OCRv5 mobile det (ONNX)"}

    def close(self) -> None:
        self.pool.shutdown()
        self.tess.close()


def _strip_score(eng: Engines, gray: np.ndarray, ch: float) -> float:
    """Kvalita čtení pásu uprostřed stránky (průměrná jistota slov × podíl platných slov) – zkouška před narovnáním."""
    h = gray.shape[0]
    rows = (gray < 128).sum(1)
    band = int(ch * 9)
    best_y, best = h // 3, -1
    for y in range(h // 5, max(h // 5 + 1, h - h // 5 - band), max(1, band // 2)):
        v = int(rows[y:y + band].sum())
        if v > best:
            best_y, best = y, v
    strip = gray[best_y:best_y + band]
    words = eng.tess.read_line(strip, psm=6)
    if not words:
        return 0.0
    conf = float(np.mean([w.p for w in words]))
    ok = sum(1 for w in words if len(w.text) > 2 and eng.tess.valid_word(w.text.strip(".,;:()")))
    return conf * (0.5 + 0.5 * ok / max(1, len(words)))


def _decide_skew(p: prep.Prepared, eng: Engines) -> prep.Prepared:
    a = p.info.get("sklon", 0.0)
    if abs(a) < 0.15:
        return p
    ch = p.info.get("vyska_tahu") or 30
    before = _strip_score(eng, p.gray, ch * p.info.get("meritko", 1))
    cand = prep.Prepared(p.rgb, p.gray, p.dpi, dict(p.info, kroky=list(p.info["kroky"])))
    cand = prep.apply_skew(cand, a)
    after = _strip_score(eng, cand.gray, ch * p.info.get("meritko", 1))
    p.info["sklon_zkouska"] = [round(before, 3), round(after, 3)]
    if after + 0.01 >= before:
        return cand
    p.info["kroky"].append(f"sklon {a:+.2f}° ponechán (narovnání čtení zhoršilo)")
    return p


def _merge_boxes(boxes, mark_boxes) -> list[tuple[int, int, int, int]]:
    """Řádky z detektoru bez těch, které leží celé v barevné značce (razítko, podpis se čtou zvlášť)."""
    out = []
    for b in boxes:
        inside = any(b[0] >= m[0] - 5 and b[1] >= m[1] - 5 and b[2] <= m[2] + 5 and b[3] <= m[3] + 5 for m in mark_boxes)
        if not inside:
            out.append(b)
    return out


def run_page(src: load.Source, eng: Engines) -> tuple[M.Page, prep.Prepared]:
    t0 = time.perf_counter()
    times: dict[str, float] = {}
    p = prep.prepare(src.rgb, src.dpi, eng.tessdata)
    times["predúprava"] = time.perf_counter() - t0
    t = time.perf_counter()
    p = _decide_skew(p, eng)
    times["sklon"] = time.perf_counter() - t
    t = time.perf_counter()
    line_h = (p.info.get("vyska_tahu") or 30) * p.info.get("meritko", 1.0) * 1.6
    marks, mmask = checks.colored_marks(p.rgb, line_h)
    text = p.gray.copy()
    text[mmask > 0] = 255                                 # barevný inkoust pryč (černý tisk pod razítkem zůstane)
    hs, vs, rmask = checks.rules(text, line_h)
    inside = lambda r: any(m.box[0] <= r[0] and r[2] <= m.box[2] and m.box[1] <= r[1] and r[3] <= m.box[3] for m in marks)  # noqa: E731
    hs, vs = [r for r in hs if not inside(r)], [r for r in vs if not inside(r)]
    text[rmask > 0] = 255
    times["značky"] = time.perf_counter() - t
    t = time.perf_counter()
    boxes = eng.det.boxes(text)
    boxes = _merge_boxes(boxes, [m.box for m in marks])
    boxes.sort(key=lambda b: ((b[1] + b[3]) // 2, b[0]))
    times["detekce"] = time.perf_counter() - t
    t = time.perf_counter()
    crops = [text[b[1]:b[3], b[0]:b[2]] for b in boxes]
    fut_b = eng.pool.submit(eng.rec.read, crops)
    reads_a = [eng.tess.read_line(cv2.copyMakeBorder(c, PAD_A, PAD_A, PAD_A, PAD_A, cv2.BORDER_CONSTANT, value=255))
               for c in crops]
    reads_b = fut_b.result()
    times["motory"] = time.perf_counter() - t
    t = time.perf_counter()
    page = M.Page(src.index, p.gray.shape[1], p.gray.shape[0], p.dpi, prep=p.info)
    for b, crop, ra, rb in zip(boxes, crops, reads_a, reads_b):
        for w in ra:                                    # souřadnice výřezu A → výřezu B
            w.box = (w.box[0] - PAD_A, w.box[1] - PAD_A, w.box[2] - PAD_A, w.box[3] - PAD_A)
            for ch in w.chars:
                ch.box = (ch.box[0] - PAD_A, ch.box[1] - PAD_A, ch.box[2] - PAD_A, ch.box[3] - PAD_A)
        words = vote.merge_line(ra, rb, crop.shape[0], eng.tess.valid_word)
        if not words:
            continue
        for w in words:
            w.box = (w.box[0] + b[0], w.box[1] + b[1], w.box[2] + b[0], w.box[3] + b[1])
            for ch in w.chars:
                ch.box = (ch.box[0] + b[0], ch.box[1] + b[1], ch.box[2] + b[0], ch.box[3] + b[1])
        ln = M.Line(b, words, size=round(prep.dpi_to_pt((b[3] - b[1]) / 1.35, p.dpi), 1))
        ln.ink = checks.glyph_count(crop)
        n = sum(len(w.text) for w in words)
        if ln.ink - n >= max(2, 0.08 * n):
            ln.flags.append("chybi")
        elif n - ln.ink >= max(3, 0.12 * n):
            ln.flags.append("navic")
        page.lines.append(ln)
    times["hlasování"] = time.perf_counter() - t
    t = time.perf_counter()
    miss = checks.uncovered_ink(text, boxes, line_h)
    if miss:
        page.flags.append(f"nepřečtený inkoust: {len(miss)} míst")
    page.blocks = layout.build(page, hs, vs, marks)
    times["rozvržení"] = time.perf_counter() - t
    page.times = {k: round(v, 2) for k, v in times.items()}
    page.stats = stats(page)
    return page, p


def stats(page: M.Page) -> dict:
    chars = [c for w in page.words() for c in w.chars]
    words = list(page.words())
    by = {s: sum(1 for c in chars if c.state == s) for s in (M.OK, M.VOTED, M.UNSURE, M.ONE)}
    unsure_w = sum(1 for w in words if w.unsure)
    flagged_l = sum(1 for ln in page.lines if ln.flags)
    agree = by[M.OK] / max(1, len(chars))
    light = "zelena"
    if unsure_w / max(1, len(words)) > 0.15 or flagged_l / max(1, len(page.lines)) > 0.3:
        light = "cervena"
    elif unsure_w or flagged_l or page.flags:
        light = "zluta"
    return {"znaku": len(chars), "slov": len(words), "radku": len(page.lines), "stavy": by,
            "slov_ke_kontrole": unsure_w, "radku_ke_kontrole": flagged_l, "shoda": round(agree, 4), "semafor": light}


def run(path: str, eng: Engines | None = None, pages: list[int] | None = None, keep_images: bool = False):
    """→ (Document, [obrázky upravených stran]) – obrázky jen s keep_images (okno je ukazuje vlevo)."""
    own = eng is None
    eng = eng or Engines()
    try:
        doc = M.Document(path, engines=eng.info())
        images = []
        for src in load.load(path, pages):
            page, p = run_page(src, eng)
            doc.pages.append(page)
            if keep_images:
                images.append(p.rgb)
        return doc, images
    finally:
        if own:
            eng.close()
