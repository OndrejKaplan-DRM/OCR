"""Karta „pracuji“ přes výstup: točící se kolečko, jméno souboru, co se právě děje, čas a postup.

Ondřej 2026-12-08: „Musíš tu práci uživateli prodat: teď se maká, teď to luštím, makají na tom dva motory naráz,
kroužítko krouží.“ Karta se ukáže hned po otevření souboru (ještě než proces ohlásí první krok) a kolečko se točí
i během dlouhých kroků bez zpráv (start motorů, předúprava velké fotky)."""
from __future__ import annotations

import time

from PySide6.QtCore import QEvent, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from . import theme

W, H = 380, 132


class BusyCard(QWidget):
    def __init__(self, host: QWidget):
        super().__init__(host)
        self.host = host
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFixedSize(W, H)
        self.angle = 0
        self.title, self.phase, self.detail = "", "", ""
        self.frac: float | None = None
        self.t0 = 0.0
        self.timer = QTimer(self)
        self.timer.setInterval(33)
        self.timer.timeout.connect(self._tick)
        host.installEventFilter(self)
        self.hide()

    def eventFilter(self, obj, ev):
        if obj is self.host and ev.type() == QEvent.Type.Resize:
            self._place()
        return False

    def _place(self) -> None:
        self.move(max(8, self.host.width() - W - 18), 16)

    def start(self, title: str) -> None:
        self.title, self.phase, self.detail, self.frac = title, "Spouštím oba motory…", "Tesseract 5 a PP-OCRv5", None
        self.t0 = time.perf_counter()
        self._place()
        self.show()
        self.raise_()
        self.timer.start()

    def set(self, phase: str | None = None, detail: str | None = None, frac: float | None = None) -> None:
        if phase is not None:
            self.phase = phase
        if detail is not None:
            self.detail = detail
        if frac is not None:
            self.frac = max(0.0, min(1.0, frac))
        self.update()

    def stop(self) -> None:
        self.timer.stop()
        self.hide()

    def running(self) -> bool:
        return self.isVisible()

    def _tick(self) -> None:
        self.angle = (self.angle + 9) % 360
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(0.5, 0.5, W - 1, H - 1)
        p.setPen(QPen(QColor(theme.c["line"]), 1))
        p.setBrush(QColor(255, 255, 255, 246))
        p.drawRoundedRect(r, 10, 10)
        cx, cy, rad = 36.0, 42.0, 16.0                      # kolečko: světlý kruh a modrý oblouk, který obíhá
        p.setPen(QPen(QColor(theme.c["accent_soft"]), 4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QRectF(cx - rad, cy - rad, 2 * rad, 2 * rad))
        p.setPen(QPen(QColor(theme.c["accent"]), 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(cx - rad, cy - rad, 2 * rad, 2 * rad), -self.angle * 16, 100 * 16)
        p.setPen(QColor(theme.c["ink"]))
        f = QFont(self.font())
        f.setBold(True)
        f.setPointSizeF(f.pointSizeF() + 1)
        p.setFont(f)
        p.drawText(QRectF(66, 14, W - 80, 22), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(self.title, Qt.TextElideMode.ElideMiddle, W - 80))
        f.setBold(False)
        f.setPointSizeF(f.pointSizeF() - 1)
        p.setFont(f)
        p.drawText(QRectF(66, 38, W - 80, 20), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(self.phase, Qt.TextElideMode.ElideRight, W - 80))
        p.setPen(QColor(theme.c["ink2"]))
        p.drawText(QRectF(66, 58, W - 80, 36), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
                   | Qt.TextFlag.TextWordWrap, self.detail)
        el = int(time.perf_counter() - self.t0)
        p.drawText(QRectF(14, 70, 46, 18), Qt.AlignmentFlag.AlignHCenter, f"{el // 60}:{el % 60:02d}")
        bar = QRectF(16, H - 18, W - 32, 5)                  # postup: stránky a řádky; bez údaje běžící pruh
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(theme.c["accent_soft"]))
        p.drawRoundedRect(bar, 2.5, 2.5)
        p.setBrush(QColor(theme.c["accent"]))
        if self.frac is None:
            x = bar.left() + (bar.width() - 60) * ((self.angle % 180) / 180.0)
            p.drawRoundedRect(QRectF(x, bar.top(), 60, bar.height()), 2.5, 2.5)
        else:
            p.drawRoundedRect(QRectF(bar.left(), bar.top(), max(5.0, bar.width() * self.frac), bar.height()), 2.5, 2.5)
        p.end()
