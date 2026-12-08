"""Zkouška sestavené aplikace (CI na Windows): `OCRboy.exe --selftest SLOŽKA`.

Nakreslí zkušební stránku (Qt, systémová písma), přečte ji jádrem i přes okno (proces OCRboy-cli), uloží DOCX, XLSX,
text a snímek okna a zapíše selftest.json. Kontroly přes vlastní need() – `assert` by `python -O` vyhodil (lekce PicsViewer)."""
from __future__ import annotations

import json
import os
import sys
import time

TEXT = ["Příliš žluťoučký kůň úpěl ďábelské ódy.", "Cena díla činí 148 390,50 Kč bez DPH, splatnost 14 dní.",
        "Účastník řízení byl poučen podle § 36 odst. 3 správního řádu."]
ROWS = [["Položka", "Množství", "Celkem"], ["Kancelářský papír", "12", "1 290,00"], ["Toner do tiskárny", "3", "8 970,00"]]


def make_page(path: str) -> None:
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen
    img = QImage(2480, 1600, QImage.Format.Format_RGB32)
    img.fill(QColor("white"))
    p = QPainter(img)
    f = QFont("Arial")
    f.setPixelSize(46)
    p.setFont(f)
    p.setPen(QColor("black"))
    y = 200
    for s in TEXT:
        p.drawText(250, y, s)
        y += 80
    y += 60
    xs = [250, 1050, 1450, 1950]
    p.setPen(QPen(QColor("black"), 3))
    for r, row in enumerate(ROWS):
        for c, cell in enumerate(row):
            p.drawText(QRectF(xs[c] + 20, y, xs[c + 1] - xs[c] - 40, 90),
                       Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignRight if c else Qt.AlignmentFlag.AlignLeft), cell)
        y += 90
    top = y - 90 * len(ROWS)
    for k in range(len(ROWS) + 1):
        p.drawLine(xs[0], top + 90 * k, xs[-1], top + 90 * k)
    for x in xs:
        p.drawLine(x, top, x, y)
    p.end()
    img.save(path)


def main(out: str) -> int:
    os.makedirs(out, exist_ok=True)
    res: dict = {"verze": None, "kroky": [], "chyby": []}

    def need(ok: bool, what: str) -> None:
        res["kroky"].append(("✓ " if ok else "✗ ") + what)
        if not ok:
            res["chyby"].append(what)

    from PySide6.QtWidgets import QApplication

    from . import __version__, cli
    res["verze"] = __version__
    app = QApplication.instance() or QApplication(sys.argv[:1])
    src = os.path.join(out, "zkouska.png")
    make_page(src)
    t = time.perf_counter()
    try:
        r = cli.convert(src, out, {"docx", "xlsx", "txt", "json"})
        res["jadro_s"] = round(time.perf_counter() - t, 1)
        text = open(r["vystupy"]["txt"], encoding="utf-8").read()
        words = [w for s in TEXT for w in s.split()] + [c for row in ROWS for c in row]
        hit = sum(1 for w in words if w in text)
        res["slova_nalezena"] = f"{hit}/{len(words)}"
        need(hit >= 0.9 * len(words), f"jádro přečetlo {hit} z {len(words)} slov")
        need(all(os.path.exists(p) for p in r["vystupy"].values()), "DOCX, XLSX, TXT, JSON uloženy")
        need("\t" in text, "tabulka rozpoznána (tabulátory v textu)")
        res["strana"] = r["strany"][0]
    except Exception as e:                                 # zkouška má hlásit, ne spadnout
        need(False, f"jádro: {e!r}")
    try:
        from PySide6.QtCore import QEventLoop, QTimer

        from .ui import style
        from .ui.mainwin import MainWindow
        style.apply(app)
        w = MainWindow()
        w.resize(1600, 950)
        w.show()
        loop = QEventLoop()
        w.runner.finished.connect(lambda *a: QTimer.singleShot(300, loop.quit))
        w.runner.failed.connect(lambda m: (res.__setitem__("okno_chyba", m), loop.quit()))
        QTimer.singleShot(240000, loop.quit)
        t = time.perf_counter()
        w.open(src)
        loop.exec()
        res["okno_s"] = round(time.perf_counter() - t, 1)
        need(w.doc is not None, "okno: rozpoznání přes proces OCRboy-cli")
        if w.doc is not None:
            w.step(1)
            app.processEvents()
        w.grab().save(os.path.join(out, "okno.png"))
        w.close()
    except Exception as e:
        need(False, f"okno: {e!r}")
    with open(os.path.join(out, "selftest.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    return 1 if res["chyby"] else 0
