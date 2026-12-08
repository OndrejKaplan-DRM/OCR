"""Porovnání výsledku s pravdou: znaky, tiché chyby, míra označení, čísla, tabulky, odstavce, kalibrace dvojic neshod.

Párování nezávisí na pořadí čtení: každý řádek pravdy se najde v textu výsledku (nejlepší podřetězec) a porovná po znacích.
Chyba je **tichá**, když na jejím místě nic není označeno (znak ani slovo ke kontrole, u vynechaného znaku ani soused
nebo řádek s příznakem „chybí“)."""
from __future__ import annotations

import re
from collections import Counter, defaultdict

from rapidfuzz import fuzz
from rapidfuzz.distance import Levenshtein

from ocrboy.core import model as M

UNSURE = (M.UNSURE, M.ONE)


def flat(page: M.Page):
    """Text stránky po řádcích + pole po znacích: označeno, neshoda motorů, vynechaný znak B, příznak řádku."""
    text, flag, ab, drop, lineflag = [], [], [], [], []
    for ln in page.lines:
        lf = bool(ln.flags)
        for wi, w in enumerate(ln.words):
            if wi:
                text.append(" ")
                flag.append(False)
                ab.append("")
                drop.append("")
                lineflag.append(lf)
            wf = w.unsure
            for ch in w.chars:
                text.append(ch.c)
                flag.append(wf or ch.state in UNSURE)
                ab.append(ch.ab)
                drop.append(ch.drop)
                lineflag.append(lf)
        text.append("\n")
        flag.append(False)
        ab.append("")
        drop.append("")
        lineflag.append(lf)
    return "".join(text), flag, ab, drop, lineflag


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


NUM = re.compile(r"\S*\d\S*")


def numbers(s: str) -> list[str]:
    return [t.strip(".,;:()") for t in NUM.findall(s) if any(c.isdigit() for c in t)]


def evaluate(truth: dict, page: M.Page, pairs: dict | None = None) -> dict:
    pred, flag, ab, drop, lineflag = flat(page)
    n = err = silent = missed = 0
    used = [False] * len(pred)
    for tl in truth["lines"]:
        t = norm(tl["text"])
        if not t:
            continue
        n += len(t)
        exact = _whole(t, pred, used)
        if exact is not None:                          # celé slovo/řádek přesně (krátké buňky „1“ nesmí padnout do „12“)
            for k in range(exact, exact + len(t)):
                used[k] = True
            if pairs is not None:
                for i in range(len(t)):
                    _learn(pairs, ab[exact + i], drop[exact + i], t[i], None)
            continue
        al = fuzz.partial_ratio_alignment(t, pred, score_cutoff=50)
        if al is None or al.score < 60:
            err += len(t)
            silent += len(t)
            missed += 1
            continue
        s0, s1 = al.dest_start, al.dest_end
        # rozšířit na celé slovo (partial alignment umí uříznout okraj)
        while s0 > 0 and pred[s0 - 1] not in " \n":
            s0 -= 1
        while s1 < len(pred) and pred[s1] not in " \n":
            s1 += 1
        sub = pred[s0:s1]
        for k in range(s0, s1):
            used[k] = True
        for op in Levenshtein.opcodes(t, sub):
            if op.tag == "equal":
                if pairs is not None:
                    for i, j in zip(range(op.src_start, op.src_end), range(op.dest_start, op.dest_end)):
                        _learn(pairs, ab[s0 + j], drop[s0 + j], t[i], None)
                continue
            if op.tag == "replace":
                for i, j in zip(range(op.src_start, op.src_end), range(op.dest_start, op.dest_end)):
                    err += 1
                    silent += 0 if flag[s0 + j] else 1
                    if pairs is not None:
                        _learn(pairs, ab[s0 + j], drop[s0 + j], t[i], None)
                extra = (op.src_end - op.src_start) - (op.dest_end - op.dest_start)
                if extra > 0:
                    err += extra
                    silent += extra if not any(flag[s0 + j] for j in range(op.dest_start, op.dest_end)) else 0
            elif op.tag == "insert":                       # znak navíc ve výsledku
                for j in range(op.dest_start, op.dest_end):
                    if pred[s0 + j] in " \n" and op.dest_end - op.dest_start == 1 and pred[s0 + j] == " ":
                        pass
                    err += 1
                    silent += 0 if flag[s0 + j] else 1
                    if pairs is not None:
                        _learn(pairs, ab[s0 + j], "", "∅", None)
            elif op.tag == "delete":                       # znak chybí ve výsledku
                k = s0 + op.dest_start
                near = any(flag[x] or lineflag[x] for x in (k - 1, k) if 0 <= x < len(pred))
                cnt = op.src_end - op.src_start
                err += cnt
                silent += 0 if near else cnt
                if pairs is not None and 0 <= k < len(pred) and drop[k]:
                    _learn(pairs, "", drop[k], None, t[op.src_start:op.src_end])
    # znaky výsledku, které do žádného řádku pravdy nepatří (razítka, šum, vymyšlený text)
    extra_lines = sum(1 for k, c in enumerate(pred) if not used[k] and c not in " \n")
    words = [w for w in page.words()]
    flagged_words = sum(1 for w in words if w.unsure)
    tn, pn = numbers(truth["text"]), numbers(pred)
    tc, pc = Counter(tn), Counter(pn)
    num_ok = sum((tc & pc).values())
    pred_flag_tokens = _flagged_tokens(page)
    false_nums = pc - tc
    silent_nums = sum(c for tok, c in false_nums.items() if tok not in pred_flag_tokens)
    tw, pw = Counter(norm(truth["text"]).split()), Counter(norm(pred).split())
    res = {"znaku": n, "chyb": err, "tichych": silent, "rad_chybi": missed, "znaku_navic": extra_lines,
           "slov": len(words), "slov_oznac": flagged_words, "slov_pravda": sum(tw.values()), "slov_ok": sum((tw & pw).values()),
           "cisel": len(tn), "cisel_ok": num_ok, "cisel_falesnych": sum(false_nums.values()), "cisel_tichych": silent_nums,
           "radku_oznac": sum(1 for ln in page.lines if ln.flags)}
    res.update(tables(truth, page))
    res.update(paragraphs(truth, page))
    res.update(marks(truth, page))
    return res


def _whole(t: str, pred: str, used: list[bool]) -> int | None:
    """Výskyt t jako celých slov (ohraničený mezerou nebo koncem řádku), přednostně nepoužitý."""
    first = None
    for m in re.finditer(r"(?<![^\s])" + re.escape(t) + r"(?![^\s])", pred):
        if not any(used[m.start():m.end()]):
            return m.start()
        first = m.start() if first is None else first
    return first if first is not None and len(t) > 20 else None


def _learn(pairs, abk: str, dropk: str, truth_char, truth_missing):
    if abk:
        pairs[abk][truth_char if truth_char is not None else "∅"] += 1
    if dropk:
        key = f"∅|{dropk}"
        pairs[key][dropk if truth_missing == dropk else "∅"] += 1


def _flagged_tokens(page: M.Page) -> set[str]:
    out = set()
    for w in page.words():
        if w.unsure:
            out.add(w.text.strip(".,;:()"))
    for ln in page.lines:
        if ln.flags:
            out.update(t.strip(".,;:()") for t in ln.text.split())
    return out


def tables(truth: dict, page: M.Page) -> dict:
    pts = [b for b in page.blocks if b.kind == "table"]
    tot = ok = shape = 0
    for tt in truth["tables"]:
        cells = tt["cells"]
        tot += sum(len(r) for r in cells)
        best, best_shape = 0, False
        for b in pts:
            grid = {(c.r, c.c): norm(c.text) for c in b.cells}
            m = sum(1 for r, row in enumerate(cells) for c, v in enumerate(row) if grid.get((r, c), "") == norm(v))
            if m > best:
                best, best_shape = m, (b.rows == len(cells) and b.cols == len(cells[0]))
        ok += best
        shape += 1 if best_shape else 0
    return {"tab_pravda": len(truth["tables"]), "tab_nalez": len(pts), "bunek": tot, "bunek_ok": ok, "tab_tvar_ok": shape}


def paragraphs(truth: dict, page: M.Page) -> dict:
    texts = [norm(b.text) for b in page.blocks if b.kind in ("para", "heading")]
    ok = 0
    for tp in truth["paragraphs"]:
        t = norm(tp)
        best = max((fuzz.ratio(t, x) for x in texts), default=0)
        if best >= 97:
            ok += 1
    return {"odst_pravda": len(truth["paragraphs"]), "odst_ok": ok}


def marks(truth: dict, page: M.Page) -> dict:
    st = sum(1 for b in page.blocks if b.kind == "image" and b.role == "stamp")
    sg = sum(1 for b in page.blocks if b.kind == "image" and b.role == "signature")
    return {"razitek_pravda": len(truth["stamps"]), "razitek": st, "podpisu_pravda": len(truth["signatures"]), "podpisu": sg}


def new_pairs():
    return defaultdict(Counter)
