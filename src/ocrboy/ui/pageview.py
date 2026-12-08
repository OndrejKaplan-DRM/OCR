"""Dvě plochy se stejnými souřadnicemi: vlevo zdroj (upravený obraz stránky), vpravo výstup (redukcionistický obraz).

Obě scény mají rozměr upravené stránky, takže stejný posun a zoom ukáže na obou stranách totéž místo; slovo pod myší
se zvýrazní na obou stranách (signál `hovered`). Výstup kreslí slova na jejich místa písmem zúženým nebo rozšířeným
na šířku slova – zarovnání, odsazení a tabulky jdou tak porovnat okem."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetricsF, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QGraphicsItem, QGraphicsRectItem, QGraphicsScene, QGraphicsView

from ..core import model as M
from . import theme

UNSURE = (M.UNSURE, M.ONE)


def page_words(page: M.Page) -> list[tuple[int, M.Word]]:
    """Slova stránky v pořadí čtení s indexem řádku (index v seznamu = číslo slova pro propojení obou ploch)."""
    out = []
    for li, ln in enumerate(page.lines):
        for w in ln.words:
            out.append((li, w))
    return out


class WordItem(QGraphicsItem):
    """Slovo ve výstupu: text vepsaný do obdélníku slova; nejisté znaky podbarvené."""

    def __init__(self, word: M.Word, size_px: float, family: str, show_voted: bool):
        super().__init__()
        self.w, self.size_px, self.family, self.show_voted = word, size_px, family, show_voted
        x0, y0, x1, y1 = word.box
        self.rect = QRectF(x0, y0, max(1, x1 - x0), max(1, y1 - y0))
        self.hot = False

    def boundingRect(self) -> QRectF:
        return self.rect.adjusted(-3, -3, 3, 3)

    def paint(self, p: QPainter, _opt, _w=None):
        w = self.w
        font = QFont(self.family)
        font.setPixelSize(max(6, int(self.size_px)))
        font.setBold(w.bold)
        font.setItalic(w.italic)
        fm = QFontMetricsF(font)
        tw = max(1.0, fm.horizontalAdvance(w.text))
        k = self.rect.width() / tw
        k = min(1.35, max(0.65, k))
        if self.hot:
            p.fillRect(self.rect.adjusted(-3, -3, 3, 3), QColor(theme.c["accent_soft"]))
        p.save()
        p.translate(self.rect.left(), self.rect.bottom() - fm.descent() * 0.6)
        p.scale(k, 1.0)
        x = 0.0
        for ch in w.chars:
            adv = fm.horizontalAdvance(ch.c)
            col = None
            if ch.state == M.UNSURE:
                col = theme.c["unsure"]
            elif ch.state == M.ONE:
                col = theme.c["one"]
            elif ch.state == M.FIXED:
                col = theme.c["fixed"]
            elif ch.state == M.VOTED and self.show_voted:
                col = theme.c["voted"]
            if col:
                p.fillRect(QRectF(x, -fm.ascent(), adv, fm.ascent() + fm.descent()), QColor(col))
            x += adv
        p.setFont(font)
        p.setPen(QColor(theme.c["ink"]))
        p.drawText(QPointF(0, 0), w.text)
        p.restore()
        if w.unsure:
            pen = QPen(QColor("#C99A00"), 2)
            p.setPen(pen)
            p.drawLine(self.rect.bottomLeft() + QPointF(0, 3), self.rect.bottomRight() + QPointF(0, 3))


class PageView(QGraphicsView):
    hovered = Signal(int)          # číslo slova pod myší (−1 = žádné)
    activated = Signal(int)        # dvojklik na slovo
    zoomed = Signal(float)

    def __init__(self, role: str, parent=None):
        super().__init__(parent)
        self.role = role                                  # "zdroj" nebo "vystup"
        self.setScene(QGraphicsScene(self))
        self.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
                            | QPainter.RenderHint.TextAntialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setBackgroundBrush(QColor(theme.c["desk"] if role == "zdroj" else theme.c["work"]))
        self.setMouseTracking(True)
        self.words: list[tuple[int, M.Word]] = []
        self.marks: list[QGraphicsRectItem] = []
        self.items_by_word: list = []
        self.hot = -1
        self.scale_k = 1.0

    # --- obsah ----------------------------------------------------------------------------------------------------
    def clear(self) -> None:
        self.scene().clear()
        self.words, self.marks, self.items_by_word, self.hot = [], [], [], -1

    def show_source(self, page: M.Page, pixmap: QPixmap | None) -> None:
        self.clear()
        sc = self.scene()
        sc.setSceneRect(QRectF(-40, -40, page.width + 80, page.height + 80))
        if pixmap is not None and not pixmap.isNull():
            sc.addPixmap(pixmap)
        else:
            sc.addRect(QRectF(0, 0, page.width, page.height), QPen(QColor(theme.c["page_edge"])), QBrush(QColor("#FFFFFF")))
        self.words = page_words(page)
        for _li, w in self.words:
            x0, y0, x1, y1 = w.box
            r = sc.addRect(QRectF(x0 - 2, y0 - 2, x1 - x0 + 4, y1 - y0 + 4), QPen(Qt.PenStyle.NoPen),
                           QBrush(QColor(255, 210, 0, 90) if w.unsure else Qt.BrushStyle.NoBrush))
            self.items_by_word.append(r)
        for ln in page.lines:
            if ln.flags:
                x0, y0, x1, y1 = ln.box
                sc.addRect(QRectF(x0 - 6, y0 - 4, x1 - x0 + 12, y1 - y0 + 8), QPen(QColor(theme.c["flag"]), 3, Qt.PenStyle.DashLine))

    def show_output(self, page: M.Page, source: QPixmap | None, counts: bool, show_voted: bool, family: str) -> None:
        self.clear()
        sc = self.scene()
        sc.setSceneRect(QRectF(-40, -40, page.width + 260, page.height + 80))
        sc.addRect(QRectF(0, 0, page.width, page.height), QPen(QColor(theme.c["page_edge"])), QBrush(QColor("#FFFFFF")))
        px_per_pt = page.dpi / 72.0
        for b in page.blocks:
            x0, y0, x1, y1 = b.box
            if b.kind == "table":
                pen = QPen(QColor("#5B6472"), 2) if b.ruled else QPen(QColor("#AEB5BF"), 1, Qt.PenStyle.DotLine)
                for c in b.cells:
                    cx0, cy0, cx1, cy1 = c.box
                    sc.addRect(QRectF(cx0, cy0, cx1 - cx0, cy1 - cy0), pen)
            elif b.kind == "image" and source is not None and not source.isNull():
                it = sc.addPixmap(source.copy(int(x0), int(y0), int(x1 - x0), int(y1 - y0)))
                it.setPos(x0, y0)
                it.setOpacity(0.9)
            elif b.kind == "rule":
                sc.addLine(x0, (y0 + y1) / 2, x1, (y0 + y1) / 2, QPen(QColor("#5B6472"), 2))
        self.words = page_words(page)
        for li, w in self.words:
            ln = page.lines[li]
            size = min((ln.size or 10) * px_per_pt, (ln.box[3] - ln.box[1]) * 0.85)   # odhad z písmen nesmí přerůst řádek
            it = WordItem(w, size, family, show_voted)
            sc.addItem(it)
            self.items_by_word.append(it)
        if counts:
            f = QFont(family)
            for ln in page.lines:
                f.setPixelSize(max(10, int((ln.box[3] - ln.box[1]) * 0.55)))
                n = ln.n_chars
                ink = "–" if ln.ink < 0 else str(ln.ink)
                t = sc.addSimpleText(f"{n}/{ink}", f)
                t.setBrush(QColor(theme.c["flag"] if ln.flags else theme.c["ink3"]))
                t.setPos(page.width + 20, ln.box[1])
                t.setToolTip("znaků ve výstupu / odhad znaků v obraze" + (" – nesouhlasí" if ln.flags else ""))

    # --- propojení ------------------------------------------------------------------------------------------------
    def word_at(self, pos) -> int:
        p = self.mapToScene(pos)
        for i, (_li, w) in enumerate(self.words):
            x0, y0, x1, y1 = w.box
            if x0 - 3 <= p.x() <= x1 + 3 and y0 - 3 <= p.y() <= y1 + 3:
                return i
        return -1

    def set_hot(self, i: int) -> None:
        if i == self.hot:
            return
        for k in (self.hot, i):
            if 0 <= k < len(self.items_by_word):
                it = self.items_by_word[k]
                if isinstance(it, WordItem):
                    it.hot = k == i
                    it.update()
                else:
                    w = self.words[k][1]
                    it.setPen(QPen(QColor(theme.c["link"]), 3) if k == i else QPen(Qt.PenStyle.NoPen))
        self.hot = i

    def center_on_word(self, i: int) -> None:
        if 0 <= i < len(self.words):
            x0, y0, x1, y1 = self.words[i][1].box
            self.centerOn(QPointF((x0 + x1) / 2, (y0 + y1) / 2))

    def mouseMoveEvent(self, e):
        super().mouseMoveEvent(e)
        i = self.word_at(e.position().toPoint())
        if i != self.hot:
            self.set_hot(i)
            self.hovered.emit(i)

    def mouseDoubleClickEvent(self, e):
        i = self.word_at(e.position().toPoint())
        if i >= 0:
            self.activated.emit(i)
        else:
            super().mouseDoubleClickEvent(e)

    def wheelEvent(self, e):
        if e.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.zoom(1.15 if e.angleDelta().y() > 0 else 1 / 1.15)
            return
        super().wheelEvent(e)

    def zoom(self, f: float) -> None:
        k = max(0.03, min(4.0, self.scale_k * f))
        self.set_scale(k)
        self.zoomed.emit(k)

    def set_scale(self, k: float) -> None:
        self.scale_k = k
        self.resetTransform()
        self.scale(k, k)

    def fit_width(self, page_w: float) -> None:
        if page_w > 0:
            self.set_scale(max(0.03, (self.viewport().width() - 20) / (page_w + 80)))

    def fit_page(self, page_w: float, page_h: float) -> None:
        if page_w > 0 and page_h > 0:
            self.set_scale(max(0.03, min((self.viewport().width() - 20) / (page_w + 80),
                                         (self.viewport().height() - 20) / (page_h + 80))))
