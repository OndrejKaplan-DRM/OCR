"""Vrstvy nad plochou, zrcadlově na zdroji i výstupu (obě plochy mají stejné souřadnice stránky):
pravítka v milimetrech, mřížka po 10 mm, vodítka (zarovnání, účaří, bloky, nitkový kříž pod myší) a lupa.

Ondřej 2026-12-08: „Dej takovou možnost zrcadlově na oba panely – pravítka, mřížku, vodítka, lupu – případně
nezaškrtnout ani jedno z toho a mít to čisté.“ Kreslí se v PageView.drawForeground; nic z toho není v exportu."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen

from ..core import model as M
from . import theme

RULER = 18          # šířka pravítka v bodech obrazovky
LOUPE_R = 120       # poloměr lupy v bodech obrazovky


def grid(p: QPainter, page: M.Page, rect: QRectF, view_scale: float) -> None:
    mm = page.dpi / 25.4
    if mm <= 0:
        return
    step = 10 * mm
    thin = QPen(QColor(36, 89, 192, 38), 1 / max(1e-3, view_scale))
    bold = QPen(QColor(36, 89, 192, 80), 1 / max(1e-3, view_scale))
    x0, x1 = max(0.0, rect.left()), min(float(page.width), rect.right())
    y0, y1 = max(0.0, rect.top()), min(float(page.height), rect.bottom())
    k = int(x0 // step)
    while k * step <= x1:
        p.setPen(bold if k % 5 == 0 else thin)
        p.drawLine(QPointF(k * step, y0), QPointF(k * step, y1))
        k += 1
    k = int(y0 // step)
    while k * step <= y1:
        p.setPen(bold if k % 5 == 0 else thin)
        p.drawLine(QPointF(x0, k * step), QPointF(x1, k * step))
        k += 1


def guides(p: QPainter, page: M.Page, view_scale: float, cursor: QPointF | None) -> None:
    w = 1.5 / max(1e-3, view_scale)
    cols = {"l": QColor(36, 89, 192, 170), "r": QColor(229, 120, 30, 180), "c": QColor(46, 158, 91, 170)}
    for g in page.guides:                                       # svislá vodítka zarovnání (vlevo, vpravo, střed)
        p.setPen(QPen(cols.get(g.get("k"), cols["l"]), w, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(g["x"], g["y0"] - 10), QPointF(g["x"], g["y1"] + 10))
    p.setPen(QPen(QColor(229, 72, 77, 120), w))                 # účaří řádků
    for ln in page.lines:
        if ln.base:
            p.drawLine(QPointF(ln.box[0], ln.base), QPointF(ln.box[2], ln.base))
    p.setPen(QPen(QColor(90, 98, 110, 110), w, Qt.PenStyle.DotLine))   # bloky (odstavce, tabulky, obrázky)
    p.setBrush(Qt.BrushStyle.NoBrush)
    for b in page.blocks:
        x0, y0, x1, y1 = b.box
        p.drawRect(QRectF(x0, y0, x1 - x0, y1 - y0))
    for c in page.checks:                                       # kontrolní součty a číslice: zeleně sedí, červeně ne
        p.setPen(QPen(QColor(46, 158, 91, 200) if c.get("ok") else QColor(229, 72, 77, 220), 2.5 * w))
        for x0, y0, x1, y1 in c.get("boxy", []):
            p.drawRoundedRect(QRectF(x0 - 4, y0 - 4, x1 - x0 + 8, y1 - y0 + 8), 6 / max(1e-3, view_scale), 6 / max(1e-3, view_scale))
    if cursor is not None:                                      # nitkový kříž: stejné místo na obou plochách
        p.setPen(QPen(QColor(theme.c["accent"]), w))
        p.drawLine(QPointF(0, cursor.y()), QPointF(page.width, cursor.y()))
        p.drawLine(QPointF(cursor.x(), 0), QPointF(cursor.x(), page.height))


def rulers(p: QPainter, view, page: M.Page, cursor: QPointF | None) -> None:
    """Pravítka nahoře a vlevo ve viewportu; dílky po 1 mm, čísla po 1 cm (měřeno ve skutečné velikosti stránky)."""
    mm = page.dpi / 25.4
    if mm <= 0:
        return
    vw, vh = view.viewport().width(), view.viewport().height()
    p.save()
    p.resetTransform()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(theme.c["chrome"]))
    p.drawRect(QRectF(0, 0, vw, RULER))
    p.drawRect(QRectF(0, 0, RULER, vh))
    f = QFont()
    f.setPixelSize(10)
    p.setFont(f)
    tl, br = view.mapToScene(0, 0), view.mapToScene(vw, vh)
    px_mm = view.transform().m11() * mm
    every = 1 if px_mm >= 4 else 5 if px_mm >= 1 else 10
    for axis in (0, 1):
        lo, hi = (tl.x(), br.x()) if axis == 0 else (tl.y(), br.y())
        k = int(max(0.0, lo) // mm // every * every)
        while k * mm <= min(hi, page.width if axis == 0 else page.height):
            s = view.mapFromScene(QPointF(k * mm, 0) if axis == 0 else QPointF(0, k * mm))
            pos = s.x() if axis == 0 else s.y()
            ln = 9 if k % 10 == 0 else 5 if k % 5 == 0 else 3
            p.setPen(QPen(QColor(theme.c["ink2"]), 1))
            if axis == 0:
                p.drawLine(QPointF(pos, RULER), QPointF(pos, RULER - ln))
                if k % 10 == 0 and px_mm * 10 >= 22:
                    p.drawText(QPointF(pos + 2, 10), str(k // 10))
            else:
                p.drawLine(QPointF(RULER, pos), QPointF(RULER - ln, pos))
                if k % 10 == 0 and px_mm * 10 >= 22:
                    p.drawText(QPointF(2, pos - 2), str(k // 10))
            k += every
    if cursor is not None:
        c = view.mapFromScene(cursor)
        p.setPen(QPen(QColor(theme.c["accent"]), 2))
        p.drawLine(QPointF(c.x(), 0), QPointF(c.x(), RULER))
        p.drawLine(QPointF(0, c.y()), QPointF(RULER, c.y()))
    p.restore()


def loupe_image(view, cursor: QPointF, mag: float) -> QImage | None:
    """Zvětšený výřez scény kolem místa pod myší (`mag`krát proti aktuálnímu zobrazení). Počítá se mimo kreslení plochy:
    vykreslení scény uvnitř drawForeground nedalo nic (Qt brání vnořenému kreslení téže scény)."""
    k = view.transform().m11() * mag
    if k <= 0 or view.scene() is None:
        return None
    half = LOUPE_R / k
    source = QRectF(cursor.x() - half, cursor.y() - half, 2 * half, 2 * half)
    img = QImage(2 * LOUPE_R, 2 * LOUPE_R, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(QColor(view.backgroundBrush().color()))
    q = QPainter(img)
    q.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
                     | QPainter.RenderHint.TextAntialiasing)
    view.scene().render(q, QRectF(0, 0, 2 * LOUPE_R, 2 * LOUPE_R), source)
    q.end()
    return img


def loupe(p: QPainter, view, cursor: QPointF, img: QImage) -> None:
    """Kruhová lupa nad místem pod myší (obrázek z loupe_image)."""
    c = view.mapFromScene(cursor)
    target = QRectF(c.x() - LOUPE_R, c.y() - LOUPE_R, 2 * LOUPE_R, 2 * LOUPE_R)
    p.save()
    p.resetTransform()
    path = QPainterPath()
    path.addEllipse(target)
    p.setClipPath(path)
    p.drawImage(target.topLeft(), img)
    p.setClipping(False)
    p.setPen(QPen(QColor(theme.c["accent"]), 3))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(target)
    p.setPen(QPen(QColor(theme.c["accent"]), 1))
    p.drawLine(QPointF(c.x() - 8, c.y()), QPointF(c.x() + 8, c.y()))
    p.drawLine(QPointF(c.x(), c.y() - 8), QPointF(c.x(), c.y() + 8))
    p.restore()
