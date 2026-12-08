"""Celý běh: soubor → stránky → předúprava → značky a linky → řádky → dva motory → hlasování → kontroly → rozvržení.

Motory se vytvoří jednou (`Engines`) a čtou stránku po stránce. Tesseract a PP-OCRv5 běží souběžně ve dvou vláknech
(obě knihovny pouštějí GIL), takže na dvou jádrech T460 je stránka zhruba tak rychlá jako pomalejší z motorů."""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from .. import paths
from . import checks, layout, load, prep, sums, typo, vote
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


def _band(gray: np.ndarray, ch: float) -> tuple[int, int]:
    """Pás ~6 řádků v nejhustším místě stránky, oříznutý v mezerách mezi řádky (pás přes půl řádku čte nesmysly)."""
    h = gray.shape[0]
    rows = (gray < 128).sum(1)
    band = int(ch * 9)
    best_y, best = h // 3, -1
    for y in range(h // 6, max(h // 6 + 1, h - h // 6 - band), max(1, band // 3)):
        v = int(rows[y:y + band].sum())
        if v > best:
            best_y, best = y, v
    gap = rows <= max(1, rows.max() * 0.01)
    y0, y1 = best_y, min(h, best_y + band)
    while y0 > 0 and not gap[y0] and best_y - y0 < ch * 2:
        y0 -= 1
    while y1 < h - 1 and not gap[y1] and y1 - best_y - band < ch * 2:
        y1 += 1
    return y0, y1


def _strip_score(eng: Engines, gray: np.ndarray, ch: float) -> float:
    """Kvalita čtení pásu uprostřed stránky (průměrná jistota slov × podíl slov ze slovníku) – zkouška otočení a sklonu."""
    y0, y1 = _band(gray, ch)
    words = eng.tess.read_line(gray[y0:y1], psm=6)
    if not words:
        return 0.0
    conf = float(np.mean([w.p for w in words]))
    ok = sum(1 for w in words if len(w.text) > 2 and eng.tess.valid_word(w.text.strip(".,;:()")))
    return conf * (0.5 + 0.5 * ok / max(1, len(words)))


def _decide_skew(p: prep.Prepared, eng: Engines) -> prep.Prepared:
    a = p.info.get("sklon", 0.0)
    if abs(a) < 0.15:
        return p
    if abs(a) >= 1.0:                       # zřetelný sklon rovnat vždy (šikmé řádky kazí výřezy řádků víc než převzorkování)
        return prep.apply_skew(p, a)
    ch = p.info.get("vyska_tahu") or 30
    before = _strip_score(eng, p.gray, ch)
    cand = prep.Prepared(p.rgb, p.gray, p.dpi, dict(p.info, kroky=list(p.info["kroky"])))
    cand = prep.apply_skew(cand, a)
    after = _strip_score(eng, cand.gray, ch)
    p.info["sklon_zkouska"] = [round(before, 3), round(after, 3)]
    if after + 0.01 >= before:
        return cand
    p.info["kroky"].append(f"sklon {a:+.2f}° ponechán (narovnání čtení zhoršilo)")
    return p


def _union(b, words) -> tuple[int, int, int, int]:
    xs0 = [w.box[0] for w in words] + [b[0]]
    xs1 = [w.box[2] for w in words] + [b[2]]
    return (min(xs0), b[1], max(xs1), b[3])


def _pad_all(boxes, shape) -> list[tuple[int, int, int, int]]:
    """Okraj výřezu do stran: detektor obdélník řádku občas začne až za prvním písmenem s čárkou („Účastník“ → „častník“
    u obou motorů, měření 2). Okraj nejvýš 0,3 výšky a nejvýš do půli mezery k sousednímu kusu téhož řádku (jinak
    se v tabulce přečte písmeno ze sousední buňky – měření 3, laboratorní tabulka 18/55 buněk)."""
    out = []
    for i, b in enumerate(boxes):
        h = b[3] - b[1]
        left, right = int(0.3 * h), int(0.3 * h)
        for j, o in enumerate(boxes):
            if j == i or min(b[3], o[3]) - max(b[1], o[1]) < 0.4 * min(h, o[3] - o[1]):
                continue
            if o[2] <= b[0]:
                left = min(left, max(0, (b[0] - o[2]) // 2 - 2))
            elif o[0] >= b[2]:
                right = min(right, max(0, (o[0] - b[2]) // 2 - 2))
        dy = int(0.04 * h)
        out.append((max(0, b[0] - left), max(0, b[1] - dy), min(shape[1], b[2] + right), min(shape[0], b[3] + dy)))
    return out


def _merge_boxes(boxes, mark_boxes) -> list[tuple[int, int, int, int]]:
    """Řádky z detektoru bez těch, které leží celé v barevné značce (razítko, podpis se čtou zvlášť)."""
    out = []
    for b in boxes:
        inside = any(b[0] >= m[0] - 5 and b[1] >= m[1] - 5 and b[2] <= m[2] + 5 and b[3] <= m[3] + 5 for m in mark_boxes)
        if not inside:
            out.append(b)
    return out


def run_page(src: load.Source, eng: Engines, say=None) -> tuple[M.Page, prep.Prepared]:
    """say(druh, **údaje) hlásí průběh (okno ho kreslí jako čtecí rámečky; data jsou souřadnice upravené stránky)."""
    t0 = time.perf_counter()
    say = say or (lambda *_a, **_k: None)
    times: dict[str, float] = {}
    def choose(a, b) -> bool:
        ch = prep.char_height(a) or 32
        return _strip_score(eng, b, ch) > _strip_score(eng, a, ch) + 0.02
    p = prep.prepare(src.rgb, src.dpi, eng.tessdata, choose, say)
    times["predúprava"] = time.perf_counter() - t0
    t = time.perf_counter()
    p = _decide_skew(p, eng)
    times["sklon"] = time.perf_counter() - t
    say("upraveno", obraz=p.rgb, kroky=list(p.info.get("kroky", [])), sklon=p.info.get("sklon", 0.0))
    t = time.perf_counter()
    line_h = (p.info.get("vyska_tahu") or 30) * 1.6
    marks, mmask = checks.colored_marks(p.rgb, line_h)
    text = p.gray.copy()
    text[mmask > 0] = 255                                 # barevný inkoust pryč (černý tisk pod razítkem zůstane)
    hs, vs, rmask = checks.rules(text, line_h)
    inside = lambda r: any(m.box[0] <= r[0] and r[2] <= m.box[2] and m.box[1] <= r[1] and r[3] <= m.box[3] for m in marks)  # noqa: E731
    hs, vs = [r for r in hs if not inside(r)], [r for r in vs if not inside(r)]
    text[rmask > 0] = 255
    boxes_cb = checks.checkboxes(text, p.info.get("vyska_tahu") or 30)
    for (x0, y0, x1, y1), _on in boxes_cb:
        text[y0:y1, x0:x1] = 255
    times["značky"] = time.perf_counter() - t
    say("znacky", znacky=[[*m.box, m.role] for m in marks if m.role != "edge"], linky=[list(r) for r in hs + vs],
        policka=[list(b) for b, _on in boxes_cb])
    t = time.perf_counter()
    boxes = eng.det.boxes(text)
    boxes = _merge_boxes(boxes, [m.box for m in marks])
    boxes.sort(key=lambda b: ((b[1] + b[3]) // 2, b[0]))
    times["detekce"] = time.perf_counter() - t
    say("mapa", mapa=getattr(eng.det, "last_map", None))
    say("radky", boxy=[list(b) for b in boxes])
    t = time.perf_counter()
    cboxes = _pad_all(boxes, text.shape)                 # výřezy s okrajem; geometrie řádku zůstává z detektoru
    crops = [text[b[1]:b[3], b[0]:b[2]] for b in cboxes]
    fut_b = eng.pool.submit(eng.rec.read, crops, 8,
                            lambda idx, rs: say("cte_b", radky=idx, texty=[r.text if r else "" for r in rs]))
    reads_a = []
    for i, c in enumerate(crops):
        ta = time.perf_counter()
        r = eng.tess.read_line(cv2.copyMakeBorder(c, PAD_A, PAD_A, PAD_A, PAD_A, cv2.BORDER_CONSTANT, value=255))
        reads_a.append(r)
        say("cte_a", i=i, text=" ".join(w.text for w in r), ms=int(1000 * (time.perf_counter() - ta)))
    reads_b = fut_b.result()
    times["motory"] = time.perf_counter() - t
    t = time.perf_counter()
    page = M.Page(src.index, p.gray.shape[1], p.gray.shape[0], p.dpi, prep=p.info)
    for k, (b0, b, crop, ra, rb) in enumerate(zip(boxes, cboxes, crops, reads_a, reads_b)):
        for w in ra:                                    # souřadnice výřezu A → výřezu B
            w.box = (w.box[0] - PAD_A, w.box[1] - PAD_A, w.box[2] - PAD_A, w.box[3] - PAD_A)
            for ch in w.chars:
                ch.box = (ch.box[0] - PAD_A, ch.box[1] - PAD_A, ch.box[2] - PAD_A, ch.box[3] - PAD_A)
        if rb is not None and not rb.text.strip() and (not ra or max(w.p for w in ra) < 0.75):
            continue                                       # B nečte nic, A nejistě: šum, šipka, okraj razítka (měření 3)
        words = vote.merge_line(ra, rb, crop.shape[0], eng.tess.valid_word)
        if not words:
            continue
        for w in words:
            w.box = (w.box[0] + b[0], w.box[1] + b[1], w.box[2] + b[0], w.box[3] + b[1])
            for ch in w.chars:
                ch.box = (ch.box[0] + b[0], ch.box[1] + b[1], ch.box[2] + b[0], ch.box[3] + b[1])
        ln = M.Line(_union(b0, words), words, size=_font_pt(words, b0, p.dpi))
        ln.ink = checks.glyph_count(crop)
        n = sum(len(w.text) for w in words)
        n_a = sum(len(w.text) for w in ra)
        n_b = len(rb.text.replace(" ", "")) if rb is not None else n
        flag = _count_flag(ln.ink, n, n_a, n_b)
        if flag:
            ln.flags.append(flag)
        page.lines.append(ln)
        say("hlas", i=k, slova=[[w.text, list(w.box), w.unsure] for w in words], n=n, ink=ln.ink, flag=flag)
    _place_checkboxes(page, boxes_cb)
    times["hlasování"] = time.perf_counter() - t
    t = time.perf_counter()
    miss = checks.uncovered_ink(text, boxes, line_h)
    if miss:
        page.flags.append(f"nepřečtený inkoust: {len(miss)} míst")
    shown = [m for m in marks if m.role != "edge"]
    page.blocks = layout.build(page, hs, vs, shown)
    page.rules = [list(map(int, r)) for r in hs + vs]
    page.marks = [{"box": list(map(int, m.box)), "role": m.role} for m in shown]
    finish_page(page, text)
    sums.apply(page)
    say("kontroly", kontroly=page.checks)
    say("rozvrzeni", voditka=page.guides, bloky=[[b.kind, *b.box] for b in page.blocks],
        bunky=[list(c.box) for b in page.blocks if b.kind == "table" for c in b.cells])
    times["rozvržení"] = time.perf_counter() - t
    page.times = {k: round(v, 2) for k, v in times.items()}
    page.stats = stats(page)
    return page, p


def finish_page(page: M.Page, text: np.ndarray) -> None:
    """Po rozvržení: typografie (účaří, třídy velikostí, tučné, vodítka) a počet znaků z obrazu u řádků, které vznikly
    rozdělením do buněk tabulky (do té doby měly 0 – v okně pak „počty“ nesouhlasily všude, měření 2026-12-08)."""
    typo.measure(page, text)
    for ln in page.lines:
        if ln.ink == 0 and ln.words:
            x0, y0, x1, y1 = ln.box
            pad = int(0.2 * (y1 - y0))
            ln.ink = checks.glyph_count(text[max(0, y0 - pad):y1 + pad, max(0, x0 - 2):x1 + 2])


def _count_flag(ink: int, n: int, n_a: int, n_b: int) -> str:
    """Počet znaků z obrazu proti výsledku. Příznak jen když obrazu dává za pravdu aspoň jeden motor (svědek) – samotný
    odhad z obrazu se na stínu a slitém písmu fotek mýlí o 5–20 % (měření 2026-12-08), oba motory naráz málokdy."""
    if ink < 0:
        return ""                                      # zrnitý obraz: počet z obrazu nespolehlivý
    witness = min(abs(ink - n_a), abs(ink - n_b)) < abs(ink - n)
    if ink - n >= max(2, 0.08 * n) and witness:
        return "chybi"
    if n - ink >= max(3, 0.2 * n) and witness:
        return "navic"
    return ""


XH = set("acemnorsuvwxz")
CAP = set("ABCDEFGHIJKLMNOPRSTUVZ0123456789")


def _font_pt(words, b, dpi: float) -> float:
    """Velikost písma v bodech z výšky malých písmen bez akcentů (x ≈ 0,48 em) nebo verzálek a číslic (≈ 0,70 em);
    výška obdélníku řádku z detektoru se s písmem nemění úměrně (měřeno: 15 b. → 94 bodů obrazu, 10 b. → 85)."""
    xs = [c.box[3] - c.box[1] for w in words for c in w.chars if c.c in XH]
    if len(xs) >= 3:
        return round(prep.dpi_to_pt(float(np.median(xs)) / 0.48, dpi), 1)
    cs = [c.box[3] - c.box[1] for w in words for c in w.chars if c.c in CAP]
    if cs:
        return round(prep.dpi_to_pt(float(np.median(cs)) / 0.70, dpi), 1)
    return round(prep.dpi_to_pt((b[3] - b[1]) / 1.6, dpi), 1)


def _place_checkboxes(page: M.Page, cbs) -> None:
    """☐/☒ na začátek řádku, který je vpravo od políčka ve stejné výšce; jinak samostatný řádek."""
    for box, on in cbs:
        sym = "☒" if on else "☐"
        word = M.Word(sym, box, [M.Char(sym, box)])
        cy = (box[1] + box[3]) / 2
        best = None
        for ln in page.lines:
            if ln.box[1] <= cy <= ln.box[3] and 0 <= ln.box[0] - box[2] < 4 * (box[3] - box[1]):
                if best is None or ln.box[0] < best.box[0]:
                    best = ln
        if best is not None:
            best.words.insert(0, word)
            best.box = (box[0], min(best.box[1], box[1]), best.box[2], max(best.box[3], box[3]))
        else:
            page.lines.append(M.Line(box, [word]))


stats = M.page_stats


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
