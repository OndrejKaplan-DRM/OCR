"""Dvě plochy se stejnými souřadnicemi: vlevo zdroj (upravený obraz stránky), vpravo výstup (redukcionistický obraz).

Obě scény mají rozměr upravené stránky, takže stejný posun a zoom ukáže na obou stranách totéž místo; slovo pod myší
se zvýrazní na obou stranách (signál `hovered`). Výstup kreslí slova na jejich místa písmem zúženým nebo rozšířeným
na šířku slova – zarovnání, odsazení a tabulky jdou tak porovnat okem."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetricsF, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QGraphicsItem, QGraphicsRectItem, QGraphicsScene, QGraphicsView

from ..core import model as M
from . import overlays, theme
from .typeset import Fonts, Placed, typeset
from . import typeset as T

UNSURE = (M.UNSURE, M.ONE)


def page_words(page: M.Page) -> list[tuple[int, M.Word]]:
    """Slova stránky v pořadí čtení s indexem řádku (index v seznamu = číslo slova pro propojení obou ploch)."""
    out = []
    for li, ln in enumerate(page.lines):
        for w in ln.words:
            out.append((li, w))
    return out


class WordItem(QGraphicsItem):
    """Slovo ve výstupu podle sazby (typeset.Placed): na účaří řádku, jednotné písmo, jemné vodorovné měřítko;
    nejisté znaky podbarvené."""

    def __init__(self, pl: Placed, fonts: Fonts, show_voted: bool):
        super().__init__()
        self.pl, self.fonts, self.show_voted = pl, fonts, show_voted
        x0, y0, x1, y1 = pl.rect
        self.rect = QRectF(x0, y0, max(1.0, x1 - x0), max(1.0, y1 - y0))
        self.hot = False

    def boundingRect(self) -> QRectF:
        return self.rect.adjusted(-3, -3, 3, 6)

    def paint(self, p: QPainter, _opt, _w=None):
        pl, w = self.pl, self.pl.word
        font = self.fonts.font(pl.px, w.bold, w.italic)
        fm = self.fonts.fm(pl.px, w.bold, w.italic)
        if self.hot:
            p.fillRect(self.rect.adjusted(-3, -2, 3, 2), QColor(theme.c["accent_soft"]))
        p.save()
        p.translate(pl.x, pl.base)
        p.scale(pl.k, 1.0)
        x = 0.0
        for ch in w.chars:
            adv = fm.horizontalAdvance(ch.c)
            col = STATE_COL.get(ch.state)
            if ch.state == M.VOTED and not self.show_voted:
                col = None
            if col:
                p.fillRect(QRectF(x, -fm.ascent() * 0.9, adv, fm.ascent() * 0.9 + fm.descent()), QColor(theme.c[col]))
            x += adv
        p.setFont(font)
        p.setPen(QColor(theme.c["ink"]))
        p.drawText(QPointF(0, 0), w.text)
        p.restore()
        if w.unsure:
            p.setPen(QPen(QColor("#C99A00"), max(1.5, pl.px / 14)))
            y = pl.base + fm.descent() * 0.8
            p.drawLine(QPointF(self.rect.left(), y), QPointF(self.rect.right(), y))


STATE_COL = {M.UNSURE: "unsure", M.ONE: "one", M.FIXED: "fixed", M.VOTED: "voted"}


def count_w(page: M.Page) -> int:
    """Šířka okraje pro počty znaků (písmo 1,5× výška malých písmen, „123 =“)."""
    xhs = sorted(ln.xh for ln in page.lines if ln.xh) or [12.0]
    return int(xhs[len(xhs) // 2] * 1.5 * 3.2) + 40


def count_rows(page: M.Page) -> list[dict]:
    """Řady řádků se společným účařím (buňky jedné řady tabulky dohromady): znaků ve výstupu, odhad znaků v obraze."""
    rows: list[dict] = []
    for ln in sorted(page.lines, key=lambda ln: ln.base or ln.box[3]):
        b = ln.base or ln.box[3]
        xh = ln.xh or 0.4 * (ln.box[3] - ln.box[1])
        if rows and b - rows[-1]["base"] <= 0.35 * xh:
            r = rows[-1]
        else:
            r = {"base": b, "xh": xh, "n": 0, "ink": 0, "unknown": False, "flag": False, "y0": ln.box[1]}
            rows.append(r)
        r["n"] += ln.n_chars
        if ln.ink < 0:
            r["unknown"] = True
        else:
            r["ink"] += ln.ink
        r["flag"] = r["flag"] or bool(ln.flags)
    return rows


class PageView(QGraphicsView):
    hovered = Signal(int)          # číslo slova pod myší (−1 = žádné)
    activated = Signal(int)        # dvojklik na slovo
    zoomed = Signal(float)
    pointer = Signal(object)       # místo pod myší ve stránce (QPointF) nebo None – zrcadlí se do druhé plochy
    magnified = Signal(float)      # Shift+kolečko při zapnuté lupě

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
        self.fonts: Fonts | None = None
        self.placed: list[Placed] = []
        self.page_ref: M.Page | None = None
        self.opts = {"rulers": False, "grid": False, "guides": False, "loupe": False}
        self.mag = 2.5
        self.cursor: QPointF | None = None
        self._loupe = None

    # --- obsah ----------------------------------------------------------------------------------------------------
    def clear(self) -> None:
        self.scene().clear()
        self.words, self.marks, self.items_by_word, self.hot, self.placed = [], [], [], -1, []
        self.page_ref = None

    def begin_live(self, w: int, h: int, pixmap: QPixmap | None) -> None:
        """Prázdná plocha pro průběh rozpoznávání (viz.py): obraz stránky, nebo bílý list."""
        self.clear()
        sc = self.scene()
        sc.setSceneRect(QRectF(-40, -40, w + 80, h + 80))
        if pixmap is not None and not pixmap.isNull():
            sc.addPixmap(pixmap)
        else:
            sc.addRect(QRectF(0, 0, w, h), QPen(QColor(theme.c["page_edge"])), QBrush(QColor("#FFFFFF")))

    def ensure_visible_live(self, r: QRectF) -> None:
        if not self.mapToScene(self.viewport().rect()).boundingRect().contains(r):
            self.ensureVisible(r, 40, 60)

    def show_source(self, page: M.Page, pixmap: QPixmap | None, counts: bool = False) -> None:
        self.clear()
        self.page_ref = page
        sc = self.scene()
        cw = count_w(page) if counts else 0
        sc.setSceneRect(QRectF(-40 - cw, -40, page.width + 80 + cw, page.height + 80))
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
        if counts:
            self._counts(page, right=False)

    def show_output(self, page: M.Page, source: QPixmap | None, counts: bool, show_voted: bool, family: str) -> None:
        self.clear()
        self.page_ref = page
        sc = self.scene()
        sc.setSceneRect(QRectF(-40, -40, page.width + 80 + (count_w(page) if counts else 0), page.height + 80))
        sc.addRect(QRectF(0, 0, page.width, page.height), QPen(QColor(theme.c["page_edge"])), QBrush(QColor("#FFFFFF")))
        xhs = sorted(ln.xh for ln in page.lines if ln.xh) or [12.0]
        rule_w = max(1.5, xhs[len(xhs) // 2] * 0.09)
        rule_pen = QPen(QColor("#3A424D"), rule_w)
        if page.rules:                                            # linky tak, jak jsou v obraze
            for x0, y0, x1, y1 in page.rules:
                if x1 - x0 >= y1 - y0:
                    sc.addLine(x0, (y0 + y1) / 2, x1, (y0 + y1) / 2, rule_pen)
                else:
                    sc.addLine((x0 + x1) / 2, y0, (x0 + x1) / 2, y1, rule_pen)
        for b in page.blocks:
            x0, y0, x1, y1 = b.box
            if b.kind == "table" and not page.rules:              # starý model bez linek: mřížka z buněk
                pen = QPen(QColor("#5B6472"), 2) if b.ruled else QPen(QColor("#C9CED6"), 1, Qt.PenStyle.DotLine)
                for c in b.cells:
                    cx0, cy0, cx1, cy1 = c.box
                    sc.addRect(QRectF(cx0, cy0, cx1 - cx0, cy1 - cy0), pen)
            elif b.kind == "image" and source is not None and not source.isNull():
                it = sc.addPixmap(source.copy(int(x0), int(y0), int(x1 - x0), int(y1 - y0)))
                it.setPos(x0, y0)
                it.setOpacity(0.9)
            elif b.kind == "rule" and not page.rules:
                sc.addLine(x0, (y0 + y1) / 2, x1, (y0 + y1) / 2, rule_pen)
        if self.fonts is None or self.fonts.family != family:
            self.fonts = Fonts(family)
        self.placed = typeset(page, self.fonts)
        order = {id(w): i for i, (_li, w) in enumerate(page_words(page))}
        self.words = page_words(page)
        self.items_by_word = [None] * len(self.words)
        for pl in self.placed:
            it = WordItem(pl, self.fonts, show_voted)
            sc.addItem(it)
            i = order.get(id(pl.word), -1)
            if i >= 0:
                self.items_by_word[i] = it
        if counts:
            self._counts(page, right=True)

    def _counts(self, page: M.Page, right: bool) -> None:
        """Počty znaků po řadách: vlevo (zdroj) odhad z obrazu, vpravo (výstup) znaky výstupu; barva = shoda."""
        sc = self.scene()
        xhs = sorted(ln.xh for ln in page.lines if ln.xh) or [12.0]
        f = QFont(self.fonts.family if self.fonts else "Sans Serif")
        f.setPixelSize(max(10, int(xhs[len(xhs) // 2] * 1.5)))
        for r in count_rows(page):
            if r["unknown"]:
                col, txt = theme.c["ink3"], (f"{r['n']}" if right else "?")
            else:
                same = r["n"] == r["ink"]
                col = theme.c["ok"] if same else theme.c["flag"] if r["flag"] else theme.c["ink3"]
                txt = (f"{r['n']} {'=' if same else '≠'}" if right else f"{r['ink']}")
            t = sc.addSimpleText(txt, f)
            t.setBrush(QColor(col))
            fm = QFontMetricsF(f)
            y = r["base"] - fm.ascent()
            t.setPos(page.width + 16 if right else -16 - fm.horizontalAdvance(txt), y)
            t.setToolTip("znaků ve výstupu = odhad znaků v obraze (zdroj vlevo)" if right
                         else "odhad počtu znaků v řadě z obrazu (bez čtení písmen)")

    def typeset_stats(self) -> dict:
        return T.stats(self.placed) if self.placed else {}

    # --- propojení ------------------------------------------------------------------------------------------------
    def word_at(self, pos) -> int:
        p = self.mapToScene(pos)
        if self.role == "vystup":
            for i, it in enumerate(self.items_by_word):
                if it is not None and it.rect.adjusted(-3, -3, 3, 3).contains(p):
                    return i
            return -1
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
                if it is None:
                    continue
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

    # --- vrstvy (pravítka, mřížka, vodítka, lupa) -------------------------------------------------------------------
    def set_overlays(self, opts: dict, mag: float) -> None:
        self.opts.update(opts)
        self.mag = mag
        self.set_pointer(self.cursor)
        live = self.opts["loupe"] or self.opts["guides"] or self.opts["rulers"]
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate if live
                                   else QGraphicsView.ViewportUpdateMode.MinimalViewportUpdate)
        self.viewport().update()

    def set_pointer(self, pos) -> None:
        self.cursor = pos
        self._loupe = overlays.loupe_image(self, pos, self.mag) if self.opts["loupe"] and pos is not None else None
        if self.opts["loupe"] or self.opts["guides"] or self.opts["rulers"]:
            self.viewport().update()

    def drawForeground(self, p: QPainter, rect: QRectF) -> None:
        page = self.page_ref
        if page is None:
            return
        k = self.transform().m11()
        if self.opts["grid"]:
            overlays.grid(p, page, rect, k)
        if self.opts["guides"]:
            overlays.guides(p, page, k, self.cursor)
        if self.opts["rulers"]:
            overlays.rulers(p, self, page, self.cursor)
        if self.opts["loupe"] and self.cursor is not None and self._loupe is not None:
            overlays.loupe(p, self, self.cursor, self._loupe)

    def leaveEvent(self, e):
        super().leaveEvent(e)
        self.set_pointer(None)
        self.pointer.emit(None)

    def mouseMoveEvent(self, e):
        super().mouseMoveEvent(e)
        pos = self.mapToScene(e.position().toPoint())
        self.set_pointer(pos)
        self.pointer.emit(pos)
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
        if self.opts["loupe"] and e.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.mag = max(1.5, min(6.0, self.mag * (1.15 if e.angleDelta().y() + e.angleDelta().x() > 0 else 1 / 1.15)))
            self.magnified.emit(self.mag)
            self.set_pointer(self.cursor)
            return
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
