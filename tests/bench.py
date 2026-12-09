"""Měření na vymyšlených stránkách se známou pravdou → docs/MERENI.md (a JSON s podrobnostmi).

    python tests/bench.py                       # rychlá sada (40 případů, ~6 min)
    python tests/bench.py --plna                # všechny (240 případů)
    python tests/bench.py --kalibrace           # naučí dvojice neshod motorů → src/ocrboy/data/pairs.json
    python tests/bench.py --jen tabulka/sans/foto   # jeden případ s výpisem nejistých a chybných míst
    python tests/bench.py --profil rychly       # rychlý profil (D-022) → docs/MERENI_RYCHLY.md
    python tests/bench.py --vystup SOUBOR       # zapsat jinam (pokusy, aby nepřepsaly docs/MERENI.md)

Kalibrace se učí na písmech dejavu a mono a měří na sans a serif (nepřekrývají se), aby měření nebylo naučené na sebe."""
from __future__ import annotations

import json
import os
import sys
import time
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import numpy as np  # noqa: E402

import damage  # noqa: E402
import gen_cases as G  # noqa: E402
import metrics  # noqa: E402
from ocrboy.core import load, pipeline  # noqa: E402

ROOT = os.path.dirname(HERE)
PAIRS = os.path.join(ROOT, "src", "ocrboy", "data", "pairs.json")


def run_cases(cases, eng, pairs=None, verbose=False):
    rows = []
    for kind, fam, dmg in cases:
        img, truth, _ext = G.make(kind, fam, dmg)
        t = time.perf_counter()
        page, _p = pipeline.run_page(load.Source(np.asarray(img), 0, 0, "obrazek"), eng)
        r = metrics.evaluate(truth, page, pairs)
        r.update({"pripad": f"{kind}/{fam}/{dmg}", "druh": kind, "pismo": fam, "poskozeni": dmg,
                  "cas": round(time.perf_counter() - t, 2), "semafor": page.stats.get("semafor")})
        rows.append(r)
        print(f"{r['pripad']:32s} znaky {100 - 100 * r['chyb'] / max(1, r['znaku']):6.2f} %  tiché {r['tichych']:3d}  "
              f"označ. {r['slov_oznac']:3d}/{r['slov']:3d}  čísla {r['cisel_ok']}/{r['cisel']} (tichá {r['cisel_tichych']})  "
              f"buňky {r['bunek_ok']}/{r['bunek']}  odst {r['odst_ok']}/{r['odst_pravda']}  {r['cas']} s", flush=True)
        if verbose:
            show(truth, page)
    return rows


def show(truth, page):
    pred, flag, *_ = metrics.flat(page)
    print("--- nejistá slova:", [w.text for w in page.words() if w.unsure])
    print("--- řádky s příznakem:", [(ln.flags, ln.text) for ln in page.lines if ln.flags])
    from rapidfuzz import fuzz
    for tl in truth["lines"]:
        t = metrics.norm(tl["text"])
        al = fuzz.partial_ratio_alignment(t, pred, score_cutoff=0)
        sub = pred[al.dest_start:al.dest_end] if al else ""
        if sub != t:
            print(f"  P: {t}\n  V: {sub}  ({al.score if al else 0:.0f})")
    for b in page.blocks:
        print("  BLOK", b.kind, b.role, b.rows, b.cols, b.align, "|", b.text[:120].replace("\n", " / "))


def summary(rows, key):
    groups = defaultdict(list)
    for r in rows:
        groups[r[key]].append(r)
    out = []
    for g, rs in sorted(groups.items()):
        s = lambda k: sum(r[k] for r in rs)  # noqa: E731
        out.append({key: g, "pripadu": len(rs), "znaky": 100 - 100 * s("chyb") / max(1, s("znaku")),
                    "ticha": 100 * s("tichych") / max(1, s("znaku")), "oznac": 100 * s("slov_oznac") / max(1, s("slov")),
                    "cisla": 100 * s("cisel_ok") / max(1, s("cisel")), "cisla_ticha": s("cisel_tichych"),
                    "bunky": 100 * s("bunek_ok") / max(1, s("bunek")) if s("bunek") else None,
                    "odst": 100 * s("odst_ok") / max(1, s("odst_pravda")) if s("odst_pravda") else None,
                    "znaku": s("znaku"), "cas": sum(r["cas"] for r in rs) / len(rs)})
    return out


def table_md(rows, key, title):
    lines = [f"### {title}", "", f"| {key} | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in summary(rows, key):
        f = lambda v: "—" if v is None else f"{v:.1f}"  # noqa: E731
        lines.append(f"| {s[key]} | {s['pripadu']} | {s['znaky']:.2f} | **{s['ticha']:.3f}** | {s['oznac']:.1f} | {s['cisla']:.1f} | "
                     f"{s['cisla_ticha']} | {f(s['bunky'])} | {f(s['odst'])} | {s['znaku']} | {s['cas']:.1f} |")
    return "\n".join(lines)


def report(rows, path, note):
    tot = summary([dict(r, vse="vše") for r in rows], "vse")[0]
    md = [f"# Měření OCR-boy na vymyšlených stránkách", "", note, "",
          f"**Celkem {tot['pripadu']} stran, {tot['znaku']} znaků:** znaky {tot['znaky']:.2f} %, "
          f"**tichá chybovost {tot['ticha']:.3f} %** (cíl ≤ 0,1 %), označeno slov {tot['oznac']:.1f} % (cíl ≤ 5 %), "
          f"čísla {tot['cisla']:.1f} %, tichá chybná čísla {tot['cisla_ticha']}, {tot['cas']:.1f} s na stranu.", "",
          "Tichá chybovost = chybné znaky, které nástroj neoznačil, / všechny znaky. Označeno = slova ke kontrole.", "",
          table_md(rows, "poskozeni", "Podle poškození"), "", table_md(rows, "druh", "Podle druhu dokumentu"), "",
          table_md(rows, "pismo", "Podle písma"), ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    with open(path.replace(".md", ".json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=0)


def main() -> int:
    args = sys.argv[1:]
    profile = args[args.index("--profil") + 1] if "--profil" in args else "plny"
    eng = pipeline.Engines(profile=profile)
    if "--jen" in args:
        kind, fam, dmg = args[args.index("--jen") + 1].split("/")
        run_cases([(kind, fam, dmg)], eng, verbose=True)
        return 0
    if "--kalibrace" in args:
        pairs = metrics.new_pairs()
        old = os.path.exists(PAIRS)
        if old:
            os.replace(PAIRS, PAIRS + ".old")          # učit bez naučených dvojic (jinak se neshody skryjí)
        from ocrboy.core import vote
        vote._PAIRS = {}
        cases = [(k, f, d) for k in G.KINDS for f in ("dejavu", "mono") for d in damage.DAMAGES]
        run_cases(cases, eng, pairs)
        keep = {k: dict(v) for k, v in pairs.items() if sum(v.values()) >= 3}
        with open(PAIRS, "w", encoding="utf-8") as f:
            json.dump(keep, f, ensure_ascii=False, indent=0, sort_keys=True)
        if old:
            os.remove(PAIRS + ".old")
        print("dvojic:", len(keep), "→", PAIRS)
        return 0
    full = "--plna" in args
    cases = [c for c in G.case_list(not full) if c[1] in ("sans", "serif")] if not full else G.case_list(False)
    rows = run_cases(cases, eng)
    note = (f"Vygenerováno `python tests/bench.py{' --plna' if full else ''}` dne {time.strftime('%Y-%m-%d %H:%M')}; "
            "stránky z `tests/gen_cases.py`, poškození z `tests/damage.py`. Jsou to vymyšlené dokumenty – skutečné skeny "
            "mají jiná písma, razítka přes text a ruční poznámky.")
    out = (args[args.index("--vystup") + 1] if "--vystup" in args
           else os.path.join(ROOT, "docs", "MERENI.md" if profile == "plny" else "MERENI_RYCHLY.md"))
    if profile != "plny":
        note = f"Profil **{profile}** (D-022). " + note
    report(rows, out, note)
    print(open(out, encoding="utf-8").read()[:1500])
    return 0


if __name__ == "__main__":
    sys.exit(main())
