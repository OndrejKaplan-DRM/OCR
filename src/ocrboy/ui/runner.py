"""Rozpoznávání v samostatném procesu (jádro se do okna nenačítá: start okna zůstane rychlý a okno nezamrzne).

Proces = `OCRboy-cli.exe` vedle `OCRboy.exe` v sestavené aplikaci, při vývoji `python -m ocrboy.cli`. Průběh čte
po řádcích JSON ze stdout, výsledek je model dokumentu v JSON a obrazy upravených stran (PNG) v dočasné složce."""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile

from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, Signal

from .. import paths
from ..core import model as M


def command() -> tuple[str, list[str]]:
    if getattr(sys, "frozen", False):
        exe = os.path.join(paths.app_dir(), "OCRboy-cli.exe" if os.name == "nt" else "OCRboy-cli")
        return exe, []
    return sys.executable, ["-m", "ocrboy.cli"]


class Runner(QObject):
    progress = Signal(str)
    event = Signal(dict)                  # každý řádek průběhu (viz.py ho kreslí; self.events = záznam pro přehrání)
    finished = Signal(object, list)       # (Document, [cesty k obrazům stran])
    failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.proc: QProcess | None = None
        self.tmp: str | None = None
        self._buf = b""
        self._err = ""
        self.events: list[dict] = []

    def running(self) -> bool:
        return self.proc is not None and self.proc.state() != QProcess.ProcessState.NotRunning

    def start(self, path: str, pages: str = "") -> None:
        self.cancel()
        self.cleanup()
        self.tmp = tempfile.mkdtemp(prefix="ocrboy_")
        exe, pre = command()
        args = pre + ["prevod", path, "--proces", os.path.join(self.tmp, "model.json")]
        if pages:
            args += ["--strany", pages]
        p = QProcess(self)
        env = QProcessEnvironment.systemEnvironment()
        env.insert("PYTHONIOENCODING", "utf-8")
        if not getattr(sys, "frozen", False):
            src = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            env.insert("PYTHONPATH", src + os.pathsep + env.value("PYTHONPATH", ""))
        p.setProcessEnvironment(env)
        p.readyReadStandardOutput.connect(self._read)
        p.readyReadStandardError.connect(lambda: self._stderr(p))
        p.finished.connect(self._done)
        self.proc, self._buf, self._err, self.events = p, b"", "", []
        p.start(exe, args)

    def _stderr(self, p: QProcess) -> None:
        self._err += bytes(p.readAllStandardError()).decode("utf-8", "replace")[-4000:]

    def _read(self) -> None:
        self._buf += bytes(self.proc.readAllStandardOutput())
        while b"\n" in self._buf:
            line, self._buf = self._buf.split(b"\n", 1)
            try:
                msg = json.loads(line.decode("utf-8", "replace"))
            except ValueError:
                continue
            k = msg.get("krok")
            self.events.append(msg)
            self.event.emit(msg)
            if k == "strana":
                self.progress.emit(f"Rozpoznávám stranu {msg['strana']} z {msg['stran']}…")
            elif k == "motory":
                self.progress.emit("Spouštím motory…")
            elif k == "chyba":
                self._err = msg.get("zprava", "")

    def _done(self, code, _status) -> None:
        if self.tmp is None:
            return
        path = os.path.join(self.tmp, "model.json")
        if code != 0 or not os.path.exists(path):
            self.failed.emit(self._err.strip().splitlines()[-1] if self._err.strip() else "Rozpoznávání skončilo chybou.")
            return
        with open(path, encoding="utf-8") as f:
            doc = M.from_dict(json.load(f))
        imgs = [os.path.join(self.tmp, f"strana_{k + 1}.png") for k in range(len(doc.pages))]
        self.finished.emit(doc, imgs)

    def cancel(self) -> None:
        if self.running():
            self.proc.kill()
            self.proc.waitForFinished(3000)
        self.proc = None

    def cleanup(self) -> None:
        if self.tmp and os.path.isdir(self.tmp):
            shutil.rmtree(self.tmp, ignore_errors=True)
        self.tmp = None
