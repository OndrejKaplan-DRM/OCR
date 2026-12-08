"""Spuštění okna: `python -m ocrboy [soubor]` nebo OCRboy.exe [soubor]."""
from __future__ import annotations

import os
import sys
import time

T0 = time.perf_counter()


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    from PySide6.QtGui import QImageReader
    from PySide6.QtWidgets import QApplication

    from . import APP, config
    from .ui import style
    from .ui.mainwin import MainWindow
    app = QApplication.instance() or QApplication([sys.argv[0]])
    app.setApplicationName(APP)
    QImageReader.setAllocationLimit(1024)          # MB; upravená stránka velkého skenu má i 120 Mpx (výchozí 256 MB nestačí)
    style.apply(app, config.get("ui.font_pt"))
    win = MainWindow()
    win.show()
    files = [a for a in argv if not a.startswith("--") and os.path.exists(a)]
    if files:
        win.open(files[0])
    win.statusBar().showMessage(f"Start {time.perf_counter() - T0:.2f} s", 4000)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
