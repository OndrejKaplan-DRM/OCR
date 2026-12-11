"""Měření na Ondřejových skutečných dokumentech s ručně ověřenou pravdou → souhrn bez názvů a bez obsahu.

    OCR_TESTDATA=/home/claude/ocr-testdata python tests/bench_real.py              # změří a vypíše po stranách
    ... python tests/bench_real.py --zapsat docs/MERENI_SKUTECNE.md                 # souhrn do repa (jen čísla)
    ... python tests/bench_real.py --profil rychly                                  # rychlý profil (D-022)
    ... python tests/bench_real.py --jen Nomina_1 --show                            # chybějící a navíc slova

Dokumenty i pravda leží v soukromém repu OCR-testdata (`dokumenty/`, `pravda/<dokument>_s<strana>.grid`), výstupy
a mezipaměť v OCR_PRIVATE (výchozí /home/claude/ocr-private/bench_real) – nikdy v tomto repu. `--show` vypisuje obsah
dokumentu: jen do terminálu, nikam neukládat.

Formát pravdy `.grid` (převzatý z PDF-boy `tests/real_bench.py`, aby šla oba nástroje změřit na téže pravdě):
  jeden vizuální řádek dokumentu na řádek; `||` odděluje skupiny vedle sebe, `|` buňky ve skupině; skupina se dvěma
  a více buňkami je dvojice popisek → hodnoty (první buňka popisek). Useknuté nebo nečitelné slovo se nepíše.
  Řádek `# druh: …` (sken, foto, …) určuje skupinu v souhrnu; jiné řádky začínající `#` jsou poznámky.

Co se počítá:
  - znaky a **tichá chybovost** po slovech (`token_errors`): formulář na fotce se rozpadá na řádky jinak než pravda,
    takže zarovnání po řádcích jako v `tests/bench.py` počítalo sousední slova jako chyby (11 % místo 3 % na skenu);
  - slova F1, čísla, falešná čísla jako PDF-boy (počty slov bez ohledu na pořadí);
  - dvojice popisek → hodnota v textu, ve Wordu a v Excelu (v Excelu čísla jako čísla).
Mezipaměť stran má v klíči otisk zdrojů jádra: po změně kódu se strana přečte znovu sama."""
from __future__ import annotations

import argparse
import glob
import hashlib
import os
import pickle
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

import metrics  # noqa: E402

DATA = os.environ.get("OCR_TESTDATA", "/home/claude/ocr-testdata")
PRIVATE = os.environ.get("OCR_PRIVATE", "/home/claude/ocr-private/bench_real")


# ---------- normalizace (shodná s PDF-boy real_bench.py a skillem ocr-skeny) ----------

def norm_text(s: str) -> str:
    s = unicodedata.normalize("NFC", s).replace(" ", " ").replace(" ", " ").replace("…", "...")
    for _ in range(3):
        s = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "", s)
    s = re.sub(r"\s*/\s*", "/", s)
    s = re.sub(r"(?<=\d) (h\.|d\.|h|d)(?=\s|$)", r"\1", s)
    return s


def tokens(s: str) -> list[str]:
    out = []
    for t in norm_text(s).split():
        t = t.strip("|—_“”\"‘’'`[]{}")
        t = re.sub(r"\.{2,}$", "", t)
        if t and re.search(r"\w", t):
            out.append(t)
    return out


def is_num(t: str) -> bool:
    return bool(re.search(r"\d", t))


def as_number(s):
    """„11 000“, „11000“, „128,91“, „2 074 Kč“ → float; jinak None."""
    t = re.sub(r"\s*(Kč|CZK|EUR|€|%)$", "", norm_text(str(s)).strip()).replace(" ", "")
    if re.fullmatch(r"-?\d+(,\d+)?", t):
        return float(t.replace(",", "."))
    return None


# ---------- pravda ----------

def read_grid(path: str, optional: list | None = None):
    """→ (text po řádcích, dvojice [(popisek, [hodnoty])], skupiny jako řádky pravdy, druh).
    `# nejisté: slova` = useknutá slova na okraji snímku: ve výsledku se nepočítají jako navíc ani jako chyba."""
    text_lines, pairs, groups, kind = [], [], [], "ostatní"
    for raw in open(path, encoding="utf-8-sig"):
        line = raw.rstrip("\n")
        if line.startswith("#"):
            m = re.match(r"#\s*druh:\s*(\S+)", line)
            kind = m.group(1) if m else kind
            m = re.match(r"#\s*nejisté:\s*(.+)", line)
            if m and optional is not None:
                optional += m.group(1).split()
            continue
        if not line.strip():
            continue
        flat = []
        for g in line.split("||"):
            cells = [c.strip() for c in g.split("|") if c.strip()]
            if not cells:
                continue
            flat += cells
            groups.append(" ".join(cells))
            if len(cells) >= 2:
                pairs.append((cells[0], cells[1:]))
        text_lines.append(" ".join(flat))
    return "\n".join(text_lines), pairs, groups, kind


# ---------- výstupy ----------

def docx_lines(path: str) -> list[list[str]]:
    import docx
    rows = []
    for el in docx.Document(path).element.body.iterchildren():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "p":                                 # tabulátor (formulář jako řádky s tabulátory, 0.3.2) = mezera
            t = "".join((x.text or "") if x.tag.endswith("}t") else " " for x in el.iter()
                        if x.tag.endswith("}t") or x.tag.endswith("}tab") and not x.getparent().tag.endswith("}tabs"))
            if t.strip():
                rows.append([t])
        elif tag == "tbl":
            for tr in el.iter():
                if tr.tag.endswith("}tr"):
                    rows.append([" ".join("".join(x.text or "" for x in p.iter() if x.tag.endswith("}t"))
                                          for p in tc.iter() if p.tag.endswith("}p")).strip()
                                 for tc in tr if tc.tag.endswith("}tc")])
    return rows


def xlsx_rows(path: str) -> list[list]:
    import openpyxl
    rows = []
    for ws in openpyxl.load_workbook(path, data_only=True).worksheets:
        rows += [list(r) for r in ws.iter_rows(values_only=True) if any(v not in (None, "") for v in r)]
    return rows


def _n(s) -> str:
    return " ".join(tokens(str(s)))


def pair_in_line(label: str, values: list[str], line: str) -> bool:
    L, lab = _n(line), _n(label)
    i = L.find(lab)
    if i < 0 or not lab:
        return False
    pos = i + len(lab)
    for v in values:
        j = L.find(_n(v), pos)
        if j < 0:
            return False
        pos = j + len(_n(v))
    return True


def pair_in_cells(label: str, values: list[str], row: list) -> bool:
    """Popisek v buňce (nebo jako číslo kódu položky) a hodnoty v pořadí vpravo; číslo uložené jako text neplatí."""
    lab, lnum = _n(label), as_number(label)
    cells = ["" if c is None else c for c in row]
    for k, c in enumerate(cells):
        if isinstance(c, (int, float)) and lnum is not None and abs(float(c) - lnum) < 1e-6:
            rest = cells[k + 1:]
        elif isinstance(c, str) and lab and lab in _n(c):
            rest = [_n(c)[_n(c).find(lab) + len(lab):]] + cells[k + 1:]
        else:
            continue
        pos, ok = 0, True
        for v in values:
            vnum, found = as_number(v), False
            while pos < len(rest):
                cell = rest[pos]
                pos += 1
                if cell in ("", None):
                    continue
                if vnum is not None and isinstance(cell, (int, float)) and abs(float(cell) - vnum) < 1e-6:
                    found = True
                    break
                if isinstance(cell, str) and _n(v) and _n(v) in _n(cell):
                    found = not (vnum is not None and _n(cell) == _n(v))     # číslo jako text: v Excelu nespočítáš
                    break
            if not found:
                ok = False
                break
        if ok:
            return True
    return False


# ---------- běh OCR-boy s mezipamětí ----------

def code_hash() -> str:
    h = hashlib.sha1()
    for p in sorted(glob.glob(os.path.join(ROOT, "src", "ocrboy", "core", "*.py"))
                    + glob.glob(os.path.join(ROOT, "src", "ocrboy", "data", "*.json"))):
        h.update(open(p, "rb").read())
    return h.hexdigest()[:12]


_ENG: dict = {}


def engines(profile: str):
    from ocrboy.core import pipeline
    if profile not in _ENG:
        _ENG[profile] = pipeline.Engines(profile=profile) if profile != "plny" else pipeline.Engines()
    return _ENG[profile]


def read_page(pdf: str, page_no: int, profile: str, fresh: bool):
    """→ (Page, upravený obraz, sekundy). Mezipaměť: OCR_PRIVATE/cache/<profil>/<otisk>."""
    import cv2
    from ocrboy.core import load, pipeline
    key = hashlib.sha1(f"{os.path.basename(pdf)}|{page_no}|{profile}|{code_hash()}".encode()).hexdigest()[:16]
    cdir = os.path.join(PRIVATE, "cache", profile)
    os.makedirs(cdir, exist_ok=True)
    pk, im = os.path.join(cdir, key + ".pkl"), os.path.join(cdir, key + ".png")
    if not fresh and os.path.exists(pk) and os.path.exists(im):
        with open(pk, "rb") as f:
            page, secs = pickle.load(f)
        return page, cv2.imread(im)[:, :, ::-1].copy(), secs, True
    src = load.load(pdf, [page_no - 1])[0]
    eng = engines(profile)
    t = time.perf_counter()
    page, p = pipeline.run_page(src, eng)                # profil nese eng (Engines(profile=…))
    secs = time.perf_counter() - t
    with open(pk, "wb") as f:
        pickle.dump((page, secs), f)
    cv2.imwrite(im, p.rgb[:, :, ::-1])
    return page, p.rgb, secs, False


def outputs(name: str, page, rgb, profile: str) -> tuple[str, str, str]:
    from ocrboy.core import model as M
    from ocrboy.export import docx_out, text_out, xlsx_out
    out = os.path.join(PRIVATE, profile)
    os.makedirs(out, exist_ok=True)
    doc = M.Document(name)
    doc.pages.append(page)
    base = os.path.join(out, name)
    txt = text_out.plain(doc)
    with open(base + ".txt", "w", encoding="utf-8") as f:
        f.write(txt)
    docx_out.write(doc, base + ".docx", [rgb])
    if os.path.exists(base + ".xlsx"):
        os.remove(base + ".xlsx")
    xlsx_out.write(doc, base + ".xlsx")
    return txt, base + ".docx", base + ".xlsx"


# ---------- hodnocení ----------

STRIP = "|—_“”\"‘’'`[]{}"


def flagged_tokens(text: str, flags: list[bool]) -> list[tuple[str, bool]]:
    """Text řádku → tokeny s příznakem (některý znak tokenu označený). Mezery se ruší stejně jako v `norm_text`
    (tisíce, jednotka za číslem, kolem „/“), aby pravda a výsledek dělily slova stejně."""
    t = unicodedata.normalize("NFC", text) if len(unicodedata.normalize("NFC", text)) == len(flags) else text
    fl = flags if len(flags) == len(t) else [any(flags)] * len(t)
    chars = []
    for c, f in zip(t, fl):
        c = " " if c in "\u00a0\u202f" else c
        chars += [(".", f)] * 3 if c == "…" else [(c, f)]
    keep = []
    for i, (c, f) in enumerate(chars):
        if c == " ":
            prev = keep[-1][0] if keep else " "
            nxt = "".join(ch for ch, _ in chars[i + 1:i + 5])
            if prev == " " or prev == "/" or nxt[:1] == "/" or nxt[:1] == " ":
                continue
            if prev.isdigit() and re.match(r"[\dOoIl]{3}(?![\dOoIl])", nxt):  # 15 987 (i 15 7o0: chyba čtení se nerozdělí)
                continue
            if prev.isdigit() and re.match(r"(h\.?|d\.?)(\s|$)", nxt + " "):  # 8 d, 0 h.
                continue
        keep.append((c, f))
    out, cur = [], []
    for c, f in keep + [(" ", False)]:
        if c.isspace():
            if cur:
                tok = "".join(ch for ch, _ in cur).strip(STRIP)
                tok = re.sub(r"\.{2,}$", "", tok)
                if tok and re.search(r"\w", tok):
                    out.append((tok, any(fl for _, fl in cur)))
            cur = []
        else:
            cur.append((c, f))
    return out


def ocr_tokens(page) -> list[tuple[str, bool]]:
    """Slova výsledku po řádcích s příznakem: slovo ke kontrole, znak nejistý nebo řádek s příznakem."""
    from ocrboy.core import model as M
    out = []
    for ln in page.lines:
        text, flags = [], []
        for k, w in enumerate(ln.words):
            if k:
                text.append(" ")
                flags.append(False)
            for ch in w.chars:
                text.append(ch.c)
                flags.append(bool(ln.flags) or w.unsure or ch.state in (M.UNSURE, M.ONE))
        out += flagged_tokens("".join(text), flags)
    return out


def token_errors(truth_text: str, page, optional: list | None = None) -> dict:
    """Znaky a tiché chyby po slovech, nezávisle na rozvržení (formulář na fotce se rozpadá na řádky jinak než pravda).

    1. shodná slova (multimnožina) jsou správně;
    2. zbylé slovo pravdy se spáruje s nejpodobnějším zbylým slovem výsledku (podobnost ≥ 0,5): chyby = editační
       vzdálenost, tiché, když slovo výsledku není označené;
    3. slovo pravdy bez páru = chybějící znaky (tiché: nevíme, kde by měl být příznak);
    4. slovo výsledku bez páru = znaky navíc (tiché, když není označené).
    Mezery se nepočítají; tisíce „15 987“ = „15987“ (normalizace jako PDF-boy)."""
    from rapidfuzz.distance import Levenshtein
    truth = Counter(t for line in truth_text.splitlines() for t, _f in flagged_tokens(line, [False] * len(line)))
    out = ocr_tokens(page)
    n = sum(len(t) * c for t, c in truth.items())
    left_t = Counter(truth)
    left_o = []
    opt = Counter(optional or [])
    for t, fl in out:
        if left_t[t] > 0:
            left_t[t] -= 1
        elif opt[t] > 0:
            opt[t] -= 1                                  # useknuté slovo z okraje snímku: přečíst ho smí, nemusí
        else:
            left_o.append((t, fl))
    rest_t = sorted(left_t.elements(), key=len, reverse=True)
    err = silent = num_silent = 0
    shown = []                                               # (pravda, výsledek, označeno) – jen pro --show
    for t in rest_t:
        best, bi = 0.0, -1
        for i, (o, _fl) in enumerate(left_o):
            sim = Levenshtein.normalized_similarity(t, o)
            if sim > best:
                best, bi = sim, i
        if bi < 0 or best < 0.5:                          # krátký token (0 → o): stejně dlouhý zbytek do 2 znaků
            bi = next((i for i, (o, _f) in enumerate(left_o) if len(o) == len(t) <= 2), -1)
            best = 1.0 if bi >= 0 else best
        if bi >= 0 and best >= 0.5:
            o, fl = left_o.pop(bi)
            d = Levenshtein.distance(t, o)
            shown.append((t, o, fl))
            err += d
            silent += 0 if fl else d
            num_silent += 1 if (not fl and is_num(t)) else 0
        else:
            err += len(t)
            silent += len(t)
            num_silent += 1 if is_num(t) else 0
            shown.append((t, "∅", False))
    shown += [("∅", o, fl) for o, fl in left_o]
    extra = sum(len(o) for o, _fl in left_o)
    extra_silent = sum(len(o) for o, fl in left_o if not fl)
    num_silent += sum(1 for o, fl in left_o if not fl and is_num(o))
    return {"znaku": n, "chyb": err + extra, "tichych": silent + extra_silent, "znaku_navic": extra,
            "cisel_tichych": num_silent, "shown": shown}


def score(grid: str, page, txt: str, docx_path: str, xlsx_path: str) -> dict:
    optional: list = []
    truth_text, pairs, groups, kind = read_grid(grid, optional)
    truth = {"lines": [{"text": g} for g in groups], "text": truth_text, "tables": [], "paragraphs": [],
             "stamps": [], "signatures": []}
    r = metrics.evaluate(truth, page)                 # počet slov a označených slov
    r.update(token_errors(truth_text, page, optional))         # znaky, tiché chyby, tichá čísla – po slovech, bez vlivu rozvržení
    T, O = Counter(tokens(truth_text)), Counter(tokens(txt))
    hit = sum((T & O).values())
    tn = Counter({k: v for k, v in T.items() if is_num(k)})
    on = Counter({k: v for k, v in O.items() if is_num(k)})
    r.update(druh=kind, w_truth=sum(T.values()), w_out=sum(O.values()), w_hit=hit,
             n_truth=sum(tn.values()), n_hit=sum((tn & on).values()), n_false=sum((on - tn).values()),
             missing=T - O, extra=O - T, pairs=len(pairs))
    lines = txt.splitlines()
    r["p_text"] = sum(1 for lab, v in pairs if any(pair_in_line(lab, v, ln) for ln in lines))
    rows = docx_lines(docx_path) if os.path.exists(docx_path) else []
    r["p_docx"] = sum(1 for lab, v in pairs if any(pair_in_line(lab, v, " | ".join(row)) for row in rows))
    rows = xlsx_rows(xlsx_path) if os.path.exists(xlsx_path) else []
    r["p_xlsx"] = sum(1 for lab, v in pairs if any(pair_in_cells(lab, v, row) for row in rows))
    return r


def f1(hit: float, t: float, o: float) -> float:
    rec, prec = hit / max(1, t), hit / max(1, o)
    return 2 * rec * prec / max(1e-9, rec + prec)


SUM_KEYS = ("znaku", "chyb", "tichych", "slov", "slov_oznac", "w_truth", "w_out", "w_hit", "n_truth", "n_hit",
            "n_false", "cisel_tichych", "pairs", "p_text", "p_docx", "p_xlsx", "secs", "stran")


def summarize(rows: list[dict]) -> dict:
    s = defaultdict(float)
    for r in rows:
        for k in SUM_KEYS:
            s[k] += r.get(k, 0)
    return {"stran": int(s["stran"]), "znaky": 100 - 100 * s["chyb"] / max(1, s["znaku"]),
            "ticha": 100 * s["tichych"] / max(1, s["znaku"]), "oznac": 100 * s["slov_oznac"] / max(1, s["slov"]),
            "f1": 100 * f1(s["w_hit"], s["w_truth"], s["w_out"]), "cisla": 100 * s["n_hit"] / max(1, s["n_truth"]),
            "falesna": int(s["n_false"]), "ticha_cisla": int(s["cisel_tichych"]), "dvojic": int(s["pairs"]),
            "p_text": 100 * s["p_text"] / max(1, s["pairs"]), "p_docx": 100 * s["p_docx"] / max(1, s["pairs"]),
            "p_xlsx": 100 * s["p_xlsx"] / max(1, s["pairs"]), "s_str": s["secs"] / max(1, s["stran"]),
            "znaku": int(s["znaku"]), "slov": int(s["w_truth"]), "cisel": int(s["n_truth"])}


HEAD = ("| {k} | stran | znaky % | **tichá chybovost %** | označeno slov % | slova F1 % | čísla % | falešná čísla | "
        "tichá čísla | dvojice text / Word / Excel % | s/str |")


def md_row(label: str, s: dict) -> str:
    return (f"| {label} | {s['stran']} | {s['znaky']:.2f} | **{s['ticha']:.3f}** | {s['oznac']:.1f} | {s['f1']:.1f} | "
            f"{s['cisla']:.1f} | {s['falesna']} | {s['ticha_cisla']} | {s['p_text']:.0f} / {s['p_docx']:.0f} / "
            f"{s['p_xlsx']:.0f} | {s['s_str']:.1f} |")


def report(rows: list[dict], path: str, profile: str) -> None:
    import platform
    from ocrboy import __version__
    tot = summarize(rows)
    by = defaultdict(list)
    for r in rows:
        by[r["druh"]].append(r)
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    keep = re.findall(r"(?ms)^## Profil (?!" + re.escape(profile) + r"\b).*?(?=^## |\Z)", old)
    lines = [f"## Profil {profile}", "",
             f"OCR-boy {__version__}, {time.strftime('%Y-%m-%d %H:%M')}, {platform.system()} ({os.cpu_count()} jádra), "
             f"{tot['stran']} stran, {tot['znaku']} znaků, {tot['slov']} slov, {tot['cisel']} čísel, {tot['dvojic']} dvojic. "
             f"**Tichá chybovost {tot['ticha']:.3f} %** (cíl ≤ 0,1 %), slova F1 {tot['f1']:.1f} %, "
             f"čísla {tot['cisla']:.1f} %, falešná čísla {tot['falesna']} (z toho tichá {tot['ticha_cisla']}).", "",
             HEAD.format(k="druh"), "|---" * 11 + "|"]
    lines += [md_row(k, summarize(v)) for k, v in sorted(by.items())]
    lines += [md_row("**celkem**", tot), ""]
    head = ["# Měření na skutečných dokumentech", "",
            "Generuje `python tests/bench_real.py --zapsat docs/MERENI_SKUTECNE.md` (dokumenty a pravda jsou soukromé,",
            "repo `OCR-testdata`; tady jen souhrnná čísla bez názvů a obsahu). Metriky jako `docs/MERENI.md`; slova F1,",
            "čísla a dvojice jako PDF-boy `tests/real_bench.py`. Druhy: *sken* = sken mobilní aplikací, *foto* = fotka",
            "mobilem na stole.", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(head + lines) + ("\n" + "".join(keep) if keep else ""))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--profil", default="plny", choices=["plny", "rychly"])
    ap.add_argument("--jen", help="čárkou oddělené začátky jmen souborů pravdy")
    ap.add_argument("--znovu", action="store_true", help="nepoužít mezipaměť stran")
    ap.add_argument("--bez-dokumentu", action="store_true", help="bez svědků napříč stranami (krok A), pro srovnání")
    ap.add_argument("--zapsat", help="souhrn (bez názvů) do souboru, např. docs/MERENI_SKUTECNE.md")
    ap.add_argument("--show", action="store_true", help="chybějící a navíc slova (OBSAH DOKUMENTU – jen terminál)")
    a = ap.parse_args(argv)
    grids = sorted(glob.glob(os.path.join(DATA, "pravda", "*.grid")))
    if a.jen:
        grids = [g for g in grids if any(os.path.basename(g).startswith(j) for j in a.jen.split(","))]
    if not grids:
        print(f"žádná pravda v {DATA}/pravda (OCR_TESTDATA?)")
        return 1
    rows, count = [], Counter()
    print(f"{'strana':10} {'znaky':>7} {'tichá':>7} {'označ':>6} {'F1':>6} {'čísla':>9} {'fal':>4} {'tich':>4} "
          f"{'dvojice t/W/X':>14} {'s':>5}")
    read = {}
    for g in grids:                                    # nejdřív všechny strany, pak svědci napříč dokumentem (krok A)
        m = re.match(r"(.+)_s(\d+)\.grid$", os.path.basename(g))
        pdf = os.path.join(DATA, "dokumenty", m.group(1) + ".pdf")
        read[g] = read_page(pdf, int(m.group(2)), a.profil, a.znovu)
    if not a.bez_dokumentu:
        from ocrboy.core import model as M
        from ocrboy.core import witness
        by_doc = defaultdict(list)
        for g, (page, *_r) in read.items():
            by_doc[re.match(r"(.+)_s\d+\.grid$", os.path.basename(g)).group(1)].append(page)
        for name, pages in by_doc.items():
            witness.document(M.Document(name, pages))
    for g in grids:
        page, rgb, secs, cached = read[g]
        txt, dx, xx = outputs(os.path.basename(g)[:-5], page, rgb, a.profil)
        r = score(g, page, txt, dx, xx)
        r.update(secs=secs, stran=1)
        rows.append(r)
        count[r["druh"]] += 1
        label = f"{r['druh']} {count[r['druh']]}"           # bez jmen: na obrazovce i v souboru jen druh a pořadí
        print(f"{label:10} {100 - 100 * r['chyb'] / max(1, r['znaku']):6.2f}% {100 * r['tichych'] / max(1, r['znaku']):6.3f}% "
              f"{100 * r['slov_oznac'] / max(1, r['slov']):5.1f}% {100 * f1(r['w_hit'], r['w_truth'], r['w_out']):5.1f}% "
              f"{r['n_hit']:4}/{r['n_truth']:<4} {r['n_false']:4} {r['cisel_tichych']:4} "
              f"{r['p_text']:4}/{r['p_docx']:<3}/{r['p_xlsx']:<3} z {r['pairs']:<3} {secs:5.1f}{' (mezipaměť)' if cached else ''}")
        if a.show:
            print("   tiché:   ", "  ".join(f"{t}→{o}" for t, o, fl in r["shown"] if not fl))
            print("   označené:", "  ".join(f"{t}→{o}" for t, o, fl in r["shown"] if fl))
    s = summarize(rows)
    print(f"CELKEM {s['stran']} str.: znaky {s['znaky']:.2f} %, tichá chybovost {s['ticha']:.3f} %, označeno {s['oznac']:.1f} %, "
          f"slova F1 {s['f1']:.1f} %, čísla {s['cisla']:.1f} %, falešná {s['falesna']} (tichá {s['ticha_cisla']}), "
          f"dvojice text {s['p_text']:.1f} % / Word {s['p_docx']:.1f} % / Excel {s['p_xlsx']:.1f} %, {s['s_str']:.1f} s/str")
    if a.zapsat:
        report(rows, a.zapsat, a.profil)
        print("zapsáno:", a.zapsat)
    return 0


if __name__ == "__main__":
    sys.exit(main())
