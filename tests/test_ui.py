"""Okno bez obrazovky: start bez jádra, celý běh přes proces, ověřování klávesou, oprava, export."""
from __future__ import annotations

import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "src")
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from ocrboy import paths  # noqa: E402

HAVE_MODELS = os.path.exists(os.path.join(paths.models_dir(), "paddle", "latin_rec.onnx"))


def test_window_start_does_not_load_core():
    code = ("import sys; sys.path.insert(0, r'%s');"
            "from PySide6.QtWidgets import QApplication; from ocrboy.ui.mainwin import MainWindow;"
            "a=QApplication([]); w=MainWindow(); w.show(); a.processEvents();"
            "bad=[m for m in sys.modules if m.split('.')[0] in ('numpy','cv2','onnxruntime','tesserocr','docx','openpyxl','PIL')];"
            "print('BAD', bad)") % SRC
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60,
                         env=dict(os.environ, QT_QPA_PLATFORM="offscreen", OCRBOY_HOME=os.path.join(HERE, "..", "out", "cfg")))
    assert "BAD []" in out.stdout, out.stdout + out.stderr


@pytest.mark.skipif(not HAVE_MODELS, reason="chybí modely")
def test_full_flow_open_recognize_verify_fix_export(tmp_path, monkeypatch):
    monkeypatch.setenv("OCRBOY_HOME", str(tmp_path / "cfg"))
    import gen_cases as G
    from PySide6.QtCore import QEventLoop, QTimer
    from PySide6.QtWidgets import QApplication

    from ocrboy.ui import mainwin
    img, _t, _e = G.make("tabulka", "sans", "cisty")
    src = str(tmp_path / "faktura.png")
    img.save(src)
    app = QApplication.instance() or QApplication([])
    w = mainwin.MainWindow()
    w.show()
    loop = QEventLoop()
    w.runner.finished.connect(lambda *a: QTimer.singleShot(50, loop.quit))
    w.runner.failed.connect(lambda m: loop.quit())
    QTimer.singleShot(180000, loop.quit)
    w.open(src)
    loop.exec()
    assert w.doc is not None, w.msg.text()
    assert any(b.kind == "table" for b in w.doc.pages[0].blocks)
    assert w.src.words and len(w.src.words) == len(w.out.words)
    kinds = {e.get("krok") for e in w.runner.events}                 # průchod hlášený oknu (čtecí rámečky)
    assert {"upraveno", "radky", "cte_a", "cte_b", "hlas", "kontroly", "rozvrzeni", "strana_hotova"} <= kinds
    assert not w.live.card.isVisible() and "faktura.png" in w.file_lab.text()
    st = w.out.typeset_stats()                                       # sazba: klidný výstup
    assert st["pocet_velikosti"] <= 3 and st["prekryvy"] <= 1, st
    page = w.doc.pages[0]
    assert all(ln.base and ln.xh for ln in page.lines if ln.words)
    assert all(ln.ink != 0 for ln in page.lines if ln.n_chars >= 3)    # i řádky v buňkách tabulky (chyba 2026-12-08)
    w.actions["loupe"].setChecked(True)
    w._overlays()
    x0, y0, x1, y1 = w.src.words[0][1].box
    from PySide6.QtCore import QPointF
    w.out.set_pointer(QPointF((x0 + x1) / 2, (y0 + y1) / 2))
    img = w.out._loupe
    assert img is not None and any(img.pixelColor(x, y).lightness() < 128 for x in range(0, 240, 3) for y in range(0, 240, 3))
    w.clean_view()
    done = QEventLoop()
    from ocrboy import config
    config.set("ui.replay_slow", 1.0)            # Shift+F6 = zpomaleně (v testu rychle)
    w.actions["replay_slow"].trigger()
    assert w.actions["replay_slow"].isChecked() and not w.actions["replay"].isChecked()
    assert w.live.viz.replaying
    w.live.viz.timers[-1].timeout.connect(lambda: QTimer.singleShot(50, done.quit))
    QTimer.singleShot(60000, done.quit)
    done.exec()
    assert not w.live.viz.replaying and not w.actions["replay"].isChecked() and not w.actions["replay_slow"].isChecked()
    assert config.get("ui.replay_speed") == 1.0                      # F6 skutečnou rychlostí (Ondřej 2026-12-09)
    assert w.out.words                                               # po přehrání zase hotová sazba
    if w._targets():
        w.focusNextPrevChild(True)                       # Tab
        assert w.sel >= 0
        mainwin.ask_hook = lambda title, text: "OPRAVENO"
        try:
            w.fix()
        finally:
            mainwin.ask_hook = None
        assert any(x.text == "OPRAVENO" for _li, x in w.src.words)
    out = str(tmp_path / "vystup.docx")
    mainwin.file_hook = lambda s: str(tmp_path / ("vystup" + os.path.splitext(s)[1]))
    try:
        w.export("docx")
        w.export("xlsx")
    finally:
        mainwin.file_hook = None
    assert os.path.exists(out)
    w.close()
    app.processEvents()
