"""Snímky okna bez okna: zdroj | výstup vedle sebe do PNG a čísla sazby výstupu (vývojový nástroj).

  python tests/snap.py SOUBOR... --slozka OUT [--znovu] [--sirka 1100] [--strany 1,3]

Rozpoznání jde přes `ocrboy.cli prevod --proces` (stejně jako okno) a ukládá se do OUT/<jméno>/ (model.json + strana_N.png);
další běh ho jen načte (`--znovu` = rozpoznat znovu). Čísla sazby (`sazba.json`) říkají, jak klidně výstup vypadá:
počet velikostí písma, rozptyl účaří v řádku, překryvy slov, podíl řádků mimo jemné přizpůsobení šířky."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def recognize(path: str, folder: str, again: bool) -> str:
    os.makedirs(folder, exist_ok=True)
    model = os.path.join(folder, "model.json")
    if again or not os.path.exists(model):
        env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"))
        r = subprocess.run([sys.executable, "-m", "ocrboy.cli", "prevod", path, "--proces", model], env=env,
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(r.stdout[-500:] + r.stderr[-1500:])
    return model


def render(model: str, out_png: str, width: int, pages: list[int] | None, retypo: bool) -> list[dict]:
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QColor, QImage, QPainter, QPixmap
    from PySide6.QtGui import QImageReader
    from PySide6.QtWidgets import QApplication
    QImageReader.setAllocationLimit(0)

    from ocrboy.core import model as M
    from ocrboy.ui import theme
    from ocrboy.ui.mainwin import _family
    from ocrboy.ui.pageview import PageView
    app = QApplication.instance() or QApplication([])
    theme.init() if hasattr(theme, "init") else None
    with open(model, encoding="utf-8") as f:
        doc = M.from_dict(json.load(f))
    folder = os.path.dirname(model)
    if retypo:
        import cv2

        from ocrboy.core import pipeline
        for k, page in enumerate(doc.pages):
            gray = cv2.imread(os.path.join(folder, f"strana_{k + 1}.png"), cv2.IMREAD_GRAYSCALE)
            pipeline.finish_page(page, gray)
    fam = _family()
    res = []
    for k, page in enumerate(doc.pages):
        if pages and k + 1 not in pages:
            continue
        pm = QPixmap(os.path.join(folder, f"strana_{k + 1}.png"))
        src, out = PageView("zdroj"), PageView("vystup")
        src.show_source(page, pm, True)
        out.show_output(page, pm, True, False, fam)
        sc = width / page.width
        h = int(page.height * sc)
        img = QImage(2 * width + 12, h, QImage.Format.Format_RGB32)
        img.fill(QColor("#9AA3AE"))
        p = QPainter(img)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
                         | QPainter.RenderHint.TextAntialiasing)
        rs, ro = src.scene().sceneRect(), out.scene().sceneRect()
        rs.setTop(0), rs.setBottom(page.height), ro.setTop(0), ro.setBottom(page.height)
        ws, wo = int(rs.width() * sc), int(ro.width() * sc)
        p.end()
        img = QImage(ws + wo + 12, h, QImage.Format.Format_RGB32)
        img.fill(QColor("#9AA3AE"))
        p = QPainter(img)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
                         | QPainter.RenderHint.TextAntialiasing)
        src.scene().render(p, QRectF(0, 0, ws, h), rs, Qt.AspectRatioMode.KeepAspectRatio)
        out.scene().render(p, QRectF(ws + 12, 0, wo, h), ro, Qt.AspectRatioMode.KeepAspectRatio)
        p.end()
        name = out_png.replace(".png", f"_s{k + 1}.png")
        img.save(name)
        st = out.typeset_stats() if hasattr(out, "typeset_stats") else {}
        st["snimek"] = os.path.basename(name)
        res.append(st)
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("soubory", nargs="+")
    ap.add_argument("--slozka", required=True)
    ap.add_argument("--znovu", action="store_true")
    ap.add_argument("--typo", action="store_true", help="znovu změřit typografii z uloženého obrazu (bez rozpoznání)")
    ap.add_argument("--sirka", type=int, default=1100)
    ap.add_argument("--strany")
    ap.add_argument("--znacka", default="", help="přípona jména snímku (např. pred, po)")
    a = ap.parse_args()
    pages = [int(x) for x in a.strany.split(",")] if a.strany else None
    allst = {}
    for path in a.soubory:
        stem = os.path.splitext(os.path.basename(path))[0]
        folder = os.path.join(a.slozka, stem)
        model = recognize(path, folder, a.znovu)
        png = os.path.join(a.slozka, f"{stem}{'_' + a.znacka if a.znacka else ''}.png")
        allst[stem] = render(model, png, a.sirka, pages, a.typo)
        print(stem, json.dumps(allst[stem], ensure_ascii=False))
    with open(os.path.join(a.slozka, f"sazba{'_' + a.znacka if a.znacka else ''}.json"), "w", encoding="utf-8") as f:
        json.dump(allst, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
