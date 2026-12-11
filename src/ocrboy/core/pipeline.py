"""Celý běh: soubor → stránky → předúprava → značky a linky → řádky → dva motory → hlasování → kontroly → rozvržení.

Motory se vytvoří jednou (`Engines`) a čtou stránku po stránce. Tesseract a PP-OCRv5 běží souběžně ve dvou vláknech
(obě knihovny pouštějí GIL), takže na dvou jádrech T460 je stránka zhruba tak rychlá jako pomalejší z motorů."""
from __future__ import annotations

import os
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from .. import paths
from . import accents, checks, context, digital, digits, flip, hand, layout, load, prep, sums, typo, underprint, vote, witness
from . import model as M
from .eng_pp import Detector, Recognizer
from .eng_tess import Tess

PAD_A = 10                 # bílý okraj výřezu pro Tesseract (PP chce těsný výřez, Tesseract trochu okraje)
FAST_SURE = 0.90           # primár „pp“: řádek bez znaku pod touto jistotou PP-OCR čte jen PP-OCR …
FAST_DIGIT = 0.98          # … a bez číslice pod touto jistotou (číslice se nerozhodují potichu)
SURE_A = 0.90              # primár „tess“: totéž pro jistotu znaku Tesseractu
DIGIT_A = 0.95
# Profily (D-022). target_h = výška písma po zvětšení stránky; det_char = výška písma pro detektor (None = obraz do 2048 bodů);
# tess = sada Tesseractu; primar = kdo čte každý řádek („oba“; „pp“ nebo „tess“ = druhý motor jen na sporných řádcích);
# zkouska = otočení a sklon se zkouškou čtením (plný) nebo podle jistoty OSD a úhlu (rychlý).
PROFILES = {
    "plny": {"target_h": 32.0, "det_char": None, "tess": "best", "choices": False, "primar": "oba", "zkouska": True,
             "nula": True},
    "rychly": {"target_h": 24.0, "det_char": 16.0, "tess": "fast", "choices": False, "primar": "oba", "zkouska": False,
               "nula": False},             # samotná 0 proti o: v rychlém profilu 1 tichá chyba navíc (dvoumístné číslo → 0), 2026-12-10
}


class Engines:
    """profile „plny“: oba motory na každém řádku; „rychly“ (D-022): PP-OCR na všem, Tesseract jen na sporných řádcích,
    detekce na menším obraze, sklon a otočení bez zkoušky čtením."""

    def __init__(self, lang: str = "ces", threads: int = 2, profile: str = "plny"):
        if profile not in PROFILES:
            raise ValueError(f"neznámý profil {profile!r}")
        self.profile = profile
        self.cfg = dict(PROFILES[profile])
        self.tessdata = paths.tessdata()
        fast_dir = paths.tessdata_fast()
        use_fast = self.cfg["tess"] == "fast" and os.path.isfile(os.path.join(fast_dir, lang + ".traineddata"))
        self.tess = Tess(fast_dir if use_fast else self.tessdata, lang, self.cfg["choices"])
        self.tess_set = "tessdata_fast" if use_fast else "tessdata_best"
        self.det = Detector(paths.paddle(""), threads)
        self.rec = Recognizer(paths.paddle(""), threads)
        self.pool = ThreadPoolExecutor(2)
        self.lang = lang

    def info(self) -> dict:
        import tesserocr
        return {"A": f"Tesseract {tesserocr.tesseract_version().split()[1]} {self.tess_set} {self.lang}",
                "B": "PP-OCRv5 latin mobile (ONNX)", "detekce": "PP-OCRv5 mobile det (ONNX)", "profil": self.profile}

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
    ch = p.info.get("vyska_tahu") or 30
    rise = abs(np.tan(np.radians(a))) * p.gray.shape[1] * 0.8          # o kolik šikmý řádek přes šířku textu stoupne
    if abs(a) >= 1.0 or rise >= 0.6 * ch or not eng.cfg["zkouska"]:
        # zřetelný sklon rovnat vždy: šikmé řádky kazí výřezy víc než převzorkování; dlouhý řádek, který stoupne
        # o víc než 0,6 výšky písma, detektor slije se sousedním (22stránková fotka 2026-12-10, str. 19: −0,7° na 3 000 bodech,
        # zkouška čtením pásu to nepoznala a ztratily se celé řádky)
        return prep.apply_skew(p, a)
    before = _strip_score(eng, p.gray, ch)
    cand = prep.Prepared(p.rgb, p.gray, p.dpi, dict(p.info, kroky=list(p.info["kroky"]), geom=list(p.info["geom"])))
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


ONLY_B = 0.6               # řádek, který Tesseract nepřečetl vůbec, PP-OCR aspoň s touto jistotou: vzít, ale ke kontrole
LOW_AGREEMENT = 0.75       # rychlý profil: pod touto shodou motorů (vzpřímené strany 0,88–0,98) zkusit otočení podle OSD


def run_page(src: load.Source, eng: Engines, say=None) -> tuple[M.Page, prep.Prepared]:
    """say(druh, **údaje) hlásí průběh (okno ho kreslí jako čtecí rámečky; data jsou souřadnice upravené stránky).
    Rychlý profil vynechá určení otočení (OSD, 0,4 s na stranu); otočenou stránku pozná až podle nízké shody motorů
    a přečte ji znovu s OSD. Digitální stránka PDF (viditelná textová vrstva) se nečte vůbec (D-026)."""
    if src.layer is not None:
        return digital.run_page(src, say)
    if eng.cfg["zkouska"]:
        return _run_page(src, eng, say, True)
    page, p = _run_page(src, eng, say, False)
    if page.stats.get("shoda", 1.0) < LOW_AGREEMENT:
        page2, p2 = _run_page(src, eng, say, True)
        if page2.prep.get("osd", [0])[0] and page2.stats.get("shoda", 0.0) > page.stats.get("shoda", 0.0):
            return page2, p2
    return page, p


def _run_page(src: load.Source, eng: Engines, say, osd: bool) -> tuple[M.Page, prep.Prepared]:
    t0 = time.perf_counter()
    say = say or (lambda *_a, **_k: None)
    times: dict[str, float] = {}
    def choose(a, b) -> bool:
        ch = prep.char_height(a) or 32
        return _strip_score(eng, b, ch) > _strip_score(eng, a, ch) + 0.02
    cfg = eng.cfg
    p = prep.prepare(src.rgb, src.dpi, eng.tessdata, choose if cfg["zkouska"] else None, say, cfg["target_h"], osd)
    times["predúprava"] = time.perf_counter() - t0
    t = time.perf_counter()
    p = _decide_skew(p, eng)
    times["sklon"] = time.perf_counter() - t
    say("upraveno", obraz=p.rgb, kroky=list(p.info.get("kroky", [])), sklon=p.info.get("sklon", 0.0))
    t = time.perf_counter()
    line_h = (p.info.get("vyska_tahu") or 30) * 1.6
    up = underprint.detect(p.rgb)                         # ochranný podtisk dokladu (2a): ne razítko, ne text
    rgb_m, text = p.rgb, p.gray.copy()
    if up is not None:
        upm = underprint.mask(p.rgb, up) > 0
        rgb_m = p.rgb.copy()
        rgb_m[upm] = 255
        p.info["podtisk"] = up.as_info()
        p.info["kroky"].append("ochranný podtisk: není razítko")
    marks, mmask = _marks(rgb_m, line_h, cfg["zkouska"])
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
    ch = p.info.get("vyska_tahu") or cfg["target_h"]
    eng.det.long_side = int(np.clip(max(text.shape) * cfg["det_char"] / ch, 960, 2048)) if cfg["det_char"] else 2048
    boxes = _detect(eng, text, cfg["zkouska"])
    boxes = _merge_boxes(boxes, [m.box for m in marks])
    boxes.sort(key=lambda b: ((b[1] + b[3]) // 2, b[0]))
    times["detekce"] = time.perf_counter() - t
    say("mapa", mapa=getattr(eng.det, "last_map", None))
    say("radky", boxy=[list(b) for b in boxes])
    t = time.perf_counter()
    cboxes = _pad_all(boxes, text.shape)                 # výřezy s okrajem; geometrie řádku zůstává z detektoru
    crops = [text[b[1]:b[3], b[0]:b[2]] for b in cboxes]
    if cfg["primar"] == "pp":
        reads_b, reads_a = _read_fast(eng, crops, say)
    elif cfg["primar"] == "tess":
        reads_b, reads_a = _read_tess_first(eng, crops, say)
    else:
        reads_b, reads_a = _read_both(eng, crops, say)
    times["motory"] = time.perf_counter() - t
    if cfg["zkouska"]:
        t = time.perf_counter()
        up = flip.find(eng.tess, crops, reads_a, PAD_A)
        if up:
            up = flip.widen(eng.tess, crops, reads_a, cboxes, up, PAD_A)                                             # část listu vzhůru nohama (D-031): přečíst otočenou znovu
            for k in up:
                crops[k] = cv2.rotate(crops[k], cv2.ROTATE_180)
            rb2, ra2 = _read_both(eng, [crops[k] for k in up], lambda *_a, **_k: None)
            for j, k in enumerate(up):
                reads_b[k], reads_a[k] = rb2[j], ra2[j]
            g = flip.group(cboxes, up)
            boxes, cboxes = flip.mirror(boxes, up, g), flip.mirror(cboxes, up, g)
            p.info["kroky"].append(f"{len(up)} řádků vzhůru nohama, čteny otočené")
        times["otočené řádky"] = time.perf_counter() - t
    t = time.perf_counter()
    page = M.Page(src.index, p.gray.shape[1], p.gray.shape[0], p.dpi, prep=p.info)
    sdpi = src.dpi or p.dpi / max(1e-6, float(p.info.get("meritko") or 1.0))
    p.info["body"] = dict(src.info.get("body", {}), dpi=round(sdpi, 3))     # zdroj → body stránky PDF (smlouva B)
    for k, (b0, b, crop, ra, rb) in enumerate(zip(boxes, cboxes, crops, reads_a, reads_b)):
        for w in ra or []:                              # souřadnice výřezu A → výřezu B
            w.box = (w.box[0] - PAD_A, w.box[1] - PAD_A, w.box[2] - PAD_A, w.box[3] - PAD_A)
            for ch in w.chars:
                ch.box = (ch.box[0] - PAD_A, ch.box[1] - PAD_A, ch.box[2] - PAD_A, ch.box[3] - PAD_A)
        if ra is None:                                     # rychlý profil: řádek jen z PP-OCR (jistý, bez sporných číslic)
            words = vote.single_b(rb, crop.shape[0], eng.tess.valid_word) if rb is not None else []
        elif rb is None and cfg["primar"] == "tess":       # rychlý profil: řádek jen z Tesseractu (jistý)
            words = vote.single_a(ra, crop.shape[0], SURE_A, DIGIT_A)
        elif rb is not None and not rb.text.strip() and (not ra or max(w.p for w in ra) < 0.75):
            continue                                       # B nečte nic, A nejistě: šum, šipka, okraj razítka (měření 3)
        elif only_b(ra, rb):
            words = vote.single_b(rb, crop.shape[0], None, sure=2.0, sure_digit=2.0)
        else:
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
        n_a = sum(len(w.text) for w in ra) if ra is not None else n
        n_b = len(rb.text.replace(" ", "")) if rb is not None else n
        flag = _count_flag(ln.ink, n, n_a, n_b)
        if flag:
            ln.flags.append(flag)
        elif cfg.get("nula") and 0 <= ln.ink <= n:
            vote.lone_zero(words)                          # samotná 0 proti o: jen když obraz nemá víc znaků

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
    page.prep["rukou"] = hand.apply(page, text)          # rukopis ve formuláři: nečitelný, ne tichý šum (2a)
    page.prep["carky_i"] = accents.apply(page, accents.source_height(p.info))   # drobné písmo: í/i podle četnosti (D-032),
    # až v pořadí čtení: kus rozděleného slova („vý-chozímu“) se pozná podle konce předchozího řádku
    page.prep["pad"] = context.apply(page)                # pád podle souseda: návrh, ne přepis (krok C)
    page.prep["cislice"] = digits.apply(page, text)        # písmena místo číslic, čárka/tečka podle tvaru
    sums.apply(page)
    witness.page(page)                                    # RČ proti datu narození, stavba VIN (krok A)
    say("kontroly", kontroly=page.checks)
    say("rozvrzeni", voditka=page.guides, bloky=[[b.kind, *b.box] for b in page.blocks],
        bunky=[list(c.box) for b in page.blocks if b.kind == "table" for c in b.cells])
    times["rozvržení"] = time.perf_counter() - t
    page.times = {k: round(v, 2) for k, v in times.items()}
    page.stats = stats(page)
    return page, p


def _detect(eng: Engines, text: np.ndarray, full: bool) -> list[tuple[int, int, int, int]]:
    """Detekce řádků. Rychlý profil ji pouští jen na obdélník s inkoustem (výplatní páska nahoře na prázdné A4:
    detektor jinak počítá i prázdný papír, čas roste s plochou)."""
    if full:
        return eng.det.boxes(text)
    k = 8
    small = text[::k, ::k]
    ys, xs = np.nonzero(small < 160)
    if ys.size < 50:
        return eng.det.boxes(text)
    pad = 6 * k
    y0, y1 = max(0, int(ys.min()) * k - pad), min(text.shape[0], int(ys.max() + 1) * k + pad)
    x0, x1 = max(0, int(xs.min()) * k - pad), min(text.shape[1], int(xs.max() + 1) * k + pad)
    if (y1 - y0) * (x1 - x0) > 0.8 * text.size:
        return eng.det.boxes(text)
    long_side = eng.det.long_side
    eng.det.long_side = max(256, int(long_side * max(y1 - y0, x1 - x0) / max(text.shape)))   # stejné měřítko jako celá strana
    try:
        boxes = eng.det.boxes(np.ascontiguousarray(text[y0:y1, x0:x1]))
    finally:
        eng.det.long_side = long_side
    return [(b[0] + x0, b[1] + y0, b[2] + x0, b[3] + y0) for b in boxes]


def _marks(rgb: np.ndarray, line_h: float, full: bool):
    """Barevné značky; rychlý profil je hledá v polovičním rozlišení (maska se zvětší zpět)."""
    if full or min(rgb.shape[:2]) < 800:
        return checks.colored_marks(rgb, line_h)
    marks, mask = checks.colored_marks(np.ascontiguousarray(rgb[::2, ::2]), line_h / 2)
    for m in marks:
        m.box = tuple(int(v * 2) for v in m.box)
    mask = cv2.resize(mask, (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_NEAREST)
    return marks, mask


def _read_both(eng: Engines, crops: list, say):
    """Plný profil: PP-OCR ve vlákně po dávkách, Tesseract řádek po řádku v hlavním vlákně (obě knihovny pouštějí GIL)."""
    fut_b = eng.pool.submit(eng.rec.read, crops, 8,
                            lambda idx, rs: say("cte_b", radky=idx, texty=[r.text if r else "" for r in rs]))
    reads_a = []
    for i, c in enumerate(crops):
        ta = time.perf_counter()
        r = eng.tess.read_line(cv2.copyMakeBorder(c, PAD_A, PAD_A, PAD_A, PAD_A, cv2.BORDER_CONSTANT, value=255))
        reads_a.append(r)
        say("cte_a", i=i, text=" ".join(w.text for w in r), ms=int(1000 * (time.perf_counter() - ta)))
    return fut_b.result(), reads_a


def needs_second(rb) -> bool:
    """Rychlý profil: řádek jde i Tesseractu, když ho PP-OCR nepřečetl, má nejistý znak nebo nejistou číslici."""
    if rb is None or not rb.text.strip():
        return True
    return any(c.p < FAST_SURE or (c.c.isdigit() and c.p < FAST_DIGIT) for c in rb.chars)


def _read_fast(eng: Engines, crops: list, say):
    reads_b = eng.rec.read(crops, 16, lambda idx, rs: say("cte_b", radky=idx, texty=[r.text if r else "" for r in rs]))
    reads_a: list = [None] * len(crops)
    for i, (c, rb) in enumerate(zip(crops, reads_b)):
        if needs_second(rb):
            ta = time.perf_counter()
            reads_a[i] = eng.tess.read_line(cv2.copyMakeBorder(c, PAD_A, PAD_A, PAD_A, PAD_A, cv2.BORDER_CONSTANT,
                                                               value=255))
            say("cte_a", i=i, text=" ".join(w.text for w in reads_a[i]), ms=int(1000 * (time.perf_counter() - ta)))
    return reads_b, reads_a


def only_b(ra, rb) -> bool:
    """Tesseract nepřečetl nic, PP-OCR jistě: celá buňka („990“ na skenu) by jinak tiše zmizela (merge_line znak jen
    u B nevkládá) → vzít čtení B, všechny znaky ke kontrole (skutečné dokumenty 2026-12-09)."""
    return not ra and rb is not None and rb.score >= ONLY_B and any(c.isalnum() for c in rb.text)


def disputed_a(ra, valid) -> bool:
    """Primár „tess“: řádek jde i PP-OCR, když ho Tesseract nepřečetl, má nejistý znak, nejistou číslici, slovo mimo
    slovník (háčky a čárky: „čislo“) nebo slovo míchající číslice s písmeny („7o0“)."""
    if not ra:
        return True
    for w in ra:
        if any(c.p < SURE_A or (c.c.isdigit() and c.p < DIGIT_A) for c in w.chars):
            return True
        core = w.text.strip(".,;:()[]\"'„“-–")
        if any(ch.isdigit() for ch in core) and any(ch.isalpha() for ch in core) and not core[-1:].isalpha():
            return True
        if len(core) >= 3 and core.isalpha() and not valid(core):
            return True
    return False


def _read_tess_first(eng: Engines, crops: list, say):
    reads_a = []
    for i, c in enumerate(crops):
        ta = time.perf_counter()
        reads_a.append(eng.tess.read_line(cv2.copyMakeBorder(c, PAD_A, PAD_A, PAD_A, PAD_A, cv2.BORDER_CONSTANT,
                                                             value=255)))
        say("cte_a", i=i, text=" ".join(w.text for w in reads_a[-1]), ms=int(1000 * (time.perf_counter() - ta)))
    need = [i for i, ra in enumerate(reads_a) if disputed_a(ra, eng.tess.valid_word)]
    reads_b: list = [None] * len(crops)
    if need:
        got = eng.rec.read([crops[i] for i in need], 16,
                           lambda idx, rs: say("cte_b", radky=[need[j] for j in idx], texty=[r.text if r else "" for r in rs]))
        for i, rb in zip(need, got):
            reads_b[i] = rb
    return reads_b, reads_a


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
        witness.document(doc)
        return doc, images
    finally:
        if own:
            eng.close()
