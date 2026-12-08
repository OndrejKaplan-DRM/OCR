"""Průchod OCR naživo a ze záznamu: co jádro dělá, kreslené do obou ploch.

Události posílá proces rozpoznávání (cli `--proces`, řádky JSON; uloží je i do prubeh.jsonl):
  puvodni   původní stránka a nalezený list (rohy)      → zdroj: fotka s červeným čtyřúhelníkem
  upraveno  narovnaná stránka, kroky, sklon             → zdroj: upravený obraz, výstup: prázdný list
  znacky    linky, razítka, políčka                     → zelenošedé linky, fialové rámečky
  mapa      mapa detektoru „kam padne zrak“             → teplá průsvitná mapa
  radky     rámečky řádků                               → šedé rámečky
  cte_a     Tesseract přečetl řádek i                   → červený čtecí rámeček jde dál, vpravo červený text
  cte_b     PP-OCR přečetl dávku řádků                  → modré rámečky dávky, vpravo modrý text
  hlas      hlasování řádku                             → vpravo černý výsledek, sporná slova žlutě
  rozvrzeni vodítka, bloky, buňky                       → čárkovaná vodítka a mřížka
Ondřej 2026-12-08: „kde bys zrovna stála, tam by byl ten čtecí rámeček a na zrcadlové stránce by zrovna takový rámeček
text vyplivnul“. Přehrání ze záznamu (`replay`) jde zpomalit."""
from __future__ import annotations

from PySide6.QtCore import QObject, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QImage, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QGraphicsPixmapItem, QGraphicsRectItem, QGraphicsSimpleTextItem

from . import theme

RED, BLUE, OK = QColor("#E5484D"), QColor("#2F6FDB"), QColor("#2E9E5B")


def heat(path: str, w: int, h: int) -> QPixmap | None:
    """Šedá mapa detektoru (0–255) → průsvitná oranžovo-červená vrstva velikosti stránky."""
    img = QImage(path)
    if img.isNull():
        return None
    g = img.convertToFormat(QImage.Format.Format_Grayscale8)
    out = QImage(g.width(), g.height(), QImage.Format.Format_ARGB32)
    out.fill(Qt.GlobalColor.transparent)
    alpha = QImage(g)                                   # alfa = pravděpodobnost textu
    out.fill(QColor(255, 120, 40))
    out.setAlphaChannel(alpha)
    return QPixmap.fromImage(out).scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio,
                                         Qt.TransformationMode.SmoothTransformation)


class Viz(QObject):
    phase = Signal(str, str, object)      # (co se děje, podrobnosti, podíl hotového nebo None)
    page_done = Signal(str, str)          # (model strany JSON, obraz strany) – okno ukáže hotovou sazbu

    def __init__(self, src, out):
        super().__init__()
        self.src, self.out = src, out
        self.boxes: list[list[int]] = []
        self.a_items: dict[int, object] = {}
        self.b_items: dict[int, object] = {}
        self.line_items: list[QGraphicsRectItem] = []
        self.red: QGraphicsRectItem | None = None
        self.blue: list[QGraphicsRectItem] = []
        self.heat_item: QGraphicsPixmapItem | None = None
        self.w = self.h = 0
        self.n_a = self.n_b = 0
        self.pages = 1
        self.timers: list[QTimer] = []
        self.replaying = False

    # --- živě ------------------------------------------------------------------------------------------------------
    def handle(self, ev: dict) -> None:
        f = getattr(self, "_" + str(ev.get("krok", "")), None)
        if f is not None:
            try:
                f(ev)
            except (KeyError, IndexError, TypeError, ValueError):
                pass                                     # průběh je jen ukázka; vadná událost nesmí shodit okno

    def _nacteno(self, ev):
        self.pages = ev.get("stran", 1)
        self.phase.emit("Soubor načten", f"{self.pages} str. · {ev.get('velikost', 0) // 1024} kB", None)

    def _strana(self, ev):
        self.pages = ev.get("stran", self.pages)
        self.phase.emit(f"Strana {ev['strana']} z {self.pages}: čtu obraz…", "vyrovnám světlo, hledám list a natočení",
                        (ev["strana"] - 1) / max(1, self.pages))

    def _puvodni(self, ev):
        pm = QPixmap(ev["obraz"])
        w, h, k = ev["w"], ev["h"], ev.get("meritko", 1.0) or 1.0
        self.src.begin_live(w, h, None)
        self.out.begin_live(w, h, None)
        it = self.src.scene().addPixmap(pm)
        it.setScale(1 / k)
        if ev.get("rohy"):
            poly = QPolygonF([QPointF(x, y) for x, y in ev["rohy"]])
            pen = QPen(RED, max(3.0, w / 300))
            self.src.scene().addPolygon(poly, pen, QBrush(QColor(229, 72, 77, 30)))
            for x, y in ev["rohy"]:
                r = max(8.0, w / 120)
                self.src.scene().addEllipse(QRectF(x - r, y - r, 2 * r, 2 * r), pen, QBrush(RED))
            self.phase.emit("Fotka: našla jsem list", "rohy listu → narovnám perspektivu", None)
        self.src.fit_page(w, h)

    def _upraveno(self, ev):
        self.w, self.h = ev["w"], ev["h"]
        self.src.begin_live(self.w, self.h, QPixmap(ev["obraz"]))
        self.out.begin_live(self.w, self.h, None)
        self.src.fit_page(self.w, self.h)
        self.out.set_scale(self.src.scale_k)               # obě plochy ve stejném měřítku (zrcadlo)
        y = self.h / 2                                      # vodováha: čára pootočená o změřený sklon
        s = float(ev.get("sklon", 0.0) or 0.0)
        line = self.src.scene().addLine(0, y, self.w, y, QPen(RED, max(2.0, self.w / 500), Qt.PenStyle.DashLine))
        line.setTransformOriginPoint(self.w / 2, y)
        line.setRotation(s)
        kroky = ", ".join(ev.get("kroky") or []) or "obraz byl rovný"
        self.phase.emit("Obraz upraven", f"{kroky}; sklon {s:+.2f}°", None)

    def _znacky(self, ev):
        sc = self.src.scene()
        pen = QPen(QColor(70, 150, 130, 200), max(2.0, self.w / 700))    # linky zelenošedě (modrá patří PP-OCR)
        for x0, y0, x1, y1 in ev.get("linky", []):
            sc.addRect(QRectF(x0, y0, max(1, x1 - x0), max(1, y1 - y0)), pen)
        for x0, y0, x1, y1, role in ev.get("znacky", []):
            sc.addRect(QRectF(x0, y0, x1 - x0, y1 - y0), QPen(QColor("#9B51E0"), max(3.0, self.w / 400), Qt.PenStyle.DashLine))
            self._label(sc, x0, y0, {"stamp": "razítko", "signature": "podpis"}.get(role, role), QColor("#9B51E0"))
        n = len(ev.get("linky", []))
        self.phase.emit("Hledám linky, razítka a políčka", f"linek {n}, barevných značek {len(ev.get('znacky', []))}", None)

    def _mapa(self, ev):
        pm = heat(ev["obraz"], self.w, self.h)
        if pm is not None:
            self.heat_item = self.src.scene().addPixmap(pm)
            self.heat_item.setOpacity(0.55)
        self.phase.emit("Kam padne zrak", "detektor PP-OCRv5 hledá, kde je text (teplá místa)", None)

    def _radky(self, ev):
        self.boxes = ev["boxy"]
        sc = self.src.scene()
        pen = QPen(QColor(90, 98, 110, 160), max(1.5, self.w / 1200))
        self.line_items = [sc.addRect(QRectF(x0, y0, x1 - x0, y1 - y0), pen) for x0, y0, x1, y1 in self.boxes]
        if self.heat_item is not None:
            self.heat_item.setOpacity(0.25)
        self.red = sc.addRect(QRectF(), QPen(RED, max(3.0, self.w / 450)))
        self.red.setZValue(10)
        self._move_red(0)
        self.n_a = self.n_b = 0
        self.phase.emit(f"Nalezeno {len(self.boxes)} řádků", "čtou dva motory naráz: Tesseract (červeně) a PP-OCR (modře)", 0.0)

    def _move_red(self, i: int) -> None:
        if self.red is None:
            return
        if 0 <= i < len(self.boxes):
            x0, y0, x1, y1 = self.boxes[i]
            self.red.setRect(QRectF(x0 - 6, y0 - 4, x1 - x0 + 12, y1 - y0 + 8))
            self.red.show()
            self.src.ensure_visible_live(self.red.rect())
        else:
            self.red.hide()

    def _cte_a(self, ev):
        i = ev["i"]
        self.n_a = i + 1
        self._move_red(i + 1)
        self._text(self.a_items, i, ev.get("text", ""), RED, upper=True)
        self._reading()

    def _cte_b(self, ev):
        sc = self.src.scene()
        for it in self.blue:
            it.setPen(QPen(QColor(47, 111, 219, 70), max(1.5, self.w / 900)))
        self.blue = []
        for i, t in zip(ev["radky"], ev["texty"]):
            x0, y0, x1, y1 = self.boxes[i]
            r = sc.addRect(QRectF(x0 - 3, y0 - 2, x1 - x0 + 6, y1 - y0 + 4), QPen(BLUE, max(3.0, self.w / 450), Qt.PenStyle.DashLine))
            r.setZValue(9)
            self.blue.append(r)
            self._text(self.b_items, i, t, BLUE, upper=False)
        self.n_b += len(ev["radky"])
        self._reading()

    def _reading(self) -> None:
        n = max(1, len(self.boxes))
        self.phase.emit("Čtou dva motory naráz", f"Tesseract řádek {self.n_a}/{n} · PP-OCR {self.n_b}/{n} (po dávkách podle šířky)",
                        (self.n_a + self.n_b) / (2 * n))

    def _text(self, store: dict, i: int, text: str, col: QColor, upper: bool) -> None:
        if not (0 <= i < len(self.boxes)) or not text:
            return
        x0, y0, x1, y1 = self.boxes[i]
        h = (y1 - y0) / 2
        it = QGraphicsSimpleTextItem(text)
        f = QFont(self.out.fonts.family if self.out.fonts else "Sans Serif")
        f.setPixelSize(max(6, int(h * 0.8)))
        it.setFont(f)
        it.setBrush(col)
        k = (x1 - x0) / max(1.0, it.boundingRect().width())
        it.setScale(1.0)
        it.setTransform(it.transform().scale(min(1.5, max(0.4, k)), 1.0))
        it.setPos(x0, y0 if upper else y0 + h)
        self.out.scene().addItem(it)
        if i in store:
            self.out.scene().removeItem(store[i])
        store[i] = it

    def _hlas(self, ev):
        i = ev["i"]
        for store in (self.a_items, self.b_items):
            if i in store:
                self.out.scene().removeItem(store.pop(i))
        sc = self.out.scene()
        for text, (x0, y0, x1, y1), unsure in ev.get("slova", []):
            it = QGraphicsSimpleTextItem(text)
            f = QFont(self.out.fonts.family if self.out.fonts else "Sans Serif")
            f.setPixelSize(max(6, int((y1 - y0) * 0.8)))
            it.setFont(f)
            it.setBrush(QColor(theme.c["ink"]))
            k = (x1 - x0) / max(1.0, it.boundingRect().width())
            it.setTransform(it.transform().scale(min(1.4, max(0.5, k)), 1.0))
            it.setPos(x0, y0)
            if unsure:
                bg = sc.addRect(QRectF(x0, y0, x1 - x0, y1 - y0), QPen(Qt.PenStyle.NoPen), QBrush(QColor(theme.c["unsure"])))
                bg.setZValue(-1)
            sc.addItem(it)
        if 0 <= i < len(self.line_items):
            ok = not ev.get("flag")
            self.line_items[i].setPen(QPen(OK if ok else QColor(theme.c["flag"]), max(2.0, self.w / 800)))
        self.phase.emit("Hlasování po znacích a kontroly", "shoda motorů, slovník, číslice nikdy potichu, počet znaků z obrazu", None)

    def _kontroly(self, ev):
        ks = ev.get("kontroly", [])
        for c in ks:
            col = OK if c.get("ok") else RED
            for sc in (self.src.scene(), self.out.scene()):
                for x0, y0, x1, y1 in c.get("boxy", []):
                    r = sc.addRect(QRectF(x0 - 5, y0 - 5, x1 - x0 + 10, y1 - y0 + 10), QPen(col, max(3.0, self.w / 500)))
                    r.setZValue(12)
        ok = sum(1 for c in ks if c.get("ok"))
        first = next((c["text"] for c in ks if c.get("druh") == "součet"), "")
        self.phase.emit(f"Kontrolní součty a číslice: sedí {ok}, nesedí {len(ks) - ok}", first, None)

    def _rozvrzeni(self, ev):
        sc = self.out.scene()
        for g in ev.get("voditka", []):
            col = {"l": QColor(36, 89, 192, 150), "r": QColor(229, 120, 30, 160), "c": QColor(46, 158, 91, 150)}[g["k"]]
            sc.addLine(g["x"], g["y0"], g["x"], g["y1"], QPen(col, max(1.5, self.w / 1000), Qt.PenStyle.DashLine))
        for x0, y0, x1, y1 in ev.get("bunky", []):
            sc.addRect(QRectF(x0, y0, x1 - x0, y1 - y0), QPen(QColor(120, 128, 140, 120), 1))
        if self.red is not None:
            self.red.hide()
        self.phase.emit("Skládám tabulky, odstavce a vodítka zarovnání", f"vodítek {len(ev.get('voditka', []))}", None)

    def _strana_hotova(self, ev):
        self.phase.emit(f"Strana {ev['strana']} hotová za {ev.get('cas', 0):.1f} s",
                        f"ke kontrole {ev.get('ke_kontrole', 0)} slov", ev["strana"] / max(1, self.pages))
        self.page_done.emit(ev.get("model", ""), ev.get("obraz", ""))

    @staticmethod
    def _label(sc, x, y, text, col):
        t = sc.addSimpleText(text)
        f = QFont()
        f.setPixelSize(28)
        t.setFont(f)
        t.setBrush(col)
        t.setPos(x, y - 34)

    # --- přehrání ze záznamu ------------------------------------------------------------------------------------------
    def replay(self, events: list[dict], speed: float, done) -> None:
        """Události jedné strany znovu v původním rytmu × 1/speed (speed 0,25 = čtyřikrát pomaleji)."""
        self.stop()
        if not events:
            return
        self.replaying = True
        prev, ms = events[0].get("t", 0.0), 0
        for ev in events:                                # pauzy nejvýš 2 s (dlouhá předúprava nemá nudit)
            t = ev.get("t", prev)
            ms += min(2000, int((t - prev) * 1000 / max(0.05, speed)))
            prev = t
            self._at(ms, lambda e=ev: self.handle(e))
        self._at(ms + 1200, lambda: (self.stop(), done()))

    def _at(self, ms: int, fn) -> None:
        t = QTimer(self)
        t.setSingleShot(True)
        t.timeout.connect(fn)
        t.start(ms)
        self.timers.append(t)

    def stop(self) -> None:
        for t in self.timers:
            t.stop()
            t.deleteLater()
        self.timers = []
        self.replaying = False
        self.a_items, self.b_items, self.blue, self.line_items = {}, {}, [], []
        self.red = self.heat_item = None
