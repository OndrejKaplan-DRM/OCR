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
