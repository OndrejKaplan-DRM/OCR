"""Snímky okna během živého průchodu bez obrazovky (vývojový nástroj): start, původní stránka, mapa detektoru, čtení,
hlasování, hotovo, lupa s vodítky, přehrání.  python tests/live_shots.py SOUBOR SLOŽKA_SNÍMKŮ
Skutečné dokumenty jen do soukromé složky mimo repa (snímky obsahují jejich obsah)."""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from PySide6.QtCore import QTimer, QPointF
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImageReader
from ocrboy.ui import style
from ocrboy.ui.mainwin import MainWindow
from ocrboy import config  # noqa: E402
os.environ.setdefault("OCRBOY_HOME", os.path.join(sys.argv[2], "cfg"))
app = QApplication([])
QImageReader.setAllocationLimit(1024)
style.apply(app, 9)
w = MainWindow(); w.resize(1600, 900); w.show()
out = sys.argv[2]; path = sys.argv[1]
shots = []
events_seen = []
w.runner.event.connect(lambda e: events_seen.append(e.get("krok")))
def snap(name):
    w.grab().save(os.path.join(out, name)); shots.append(name)
want = {"puvodni": "a_puvodni.png", "mapa": "b_mapa.png", "hlas": "d_hlas.png"}
taken = set()
def on_ev(e):
    k = e.get("krok")
    if k in want and k not in taken:
        taken.add(k); QTimer.singleShot(60, lambda n=want[k]: snap(n))
    if k == "cte_a" and e.get("i") == 25 and "c" not in taken:
        taken.add("c"); QTimer.singleShot(10, lambda: snap("c_cteni.png"))
w.runner.event.connect(on_ev)
w.open(path)
QTimer.singleShot(400, lambda: snap("0_start.png"))
def done_check():
    if w.doc is not None and not w.runner.running():
        snap("e_hotovo.png")
        w.actions["loupe"].setChecked(True); w.actions["guides"].setChecked(True); w.actions["rulers"].setChecked(True); w._overlays()
        w.out.set_pointer(QPointF(1500, 720)); w.src.set_pointer(QPointF(1500, 720))
        w.zoom(2.0)
        QTimer.singleShot(300, lambda: (snap("f_lupa.png"), start_replay()))
        return
    QTimer.singleShot(300, done_check)
def start_replay():
    w.clean_view(); w.fit_page()
    config.set("ui.replay_speed", 0.5)
    w.actions["replay"].setChecked(True); w.replay()
    QTimer.singleShot(5500, lambda: (snap("g_prehrani.png"), app.quit()))
QTimer.singleShot(1000, done_check)
app.exec()
print(shots, len(events_seen))
