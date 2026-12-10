"""Hlavní okno: nahoře záložky s jednou řadou tlačítek, vlevo úzký pruh ikon s panely, uprostřed zdroj | výstup.

Jádro (numpy, OpenCV, motory) se do okna nenačítá; rozpoznávání běží jako proces (ui/runner.py)."""
from __future__ import annotations

import os

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence, QPixmap
from PySide6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QInputDialog, QLabel, QMainWindow, QMessageBox,
                               QProgressBar, QSplitter, QStackedWidget, QTabBar, QToolBar, QToolButton, QVBoxLayout, QWidget)

from .. import APP, __version__, config
from ..core import model as M
from . import glyphs
from .panels import LIGHT, Panels
from .live import Live
from .pageview import PageView, page_words
from .runner import Runner

OPEN_FILTER = "Skeny a obrázky (*.pdf *.jpg *.jpeg *.png *.tif *.tiff *.bmp *.webp);;Všechny soubory (*)"
ask_hook = None            # testy: náhrada dialogu pro opravu slova (lambda titulek, text → nový text nebo None)
file_hook = None           # testy: náhrada dialogu pro uložení (lambda návrh → cesta nebo None)


def _family() -> str:
    from PySide6.QtGui import QFontDatabase
    fams = set(QFontDatabase.families())
    return next((f for f in ("Arial", "Liberation Sans", "Segoe UI", "DejaVu Sans") if f in fams), "Sans Serif")  # písmo
    # dokumentů (Arial / jeho metrický dvojník), ne písmo rozhraní: výstup má vypadat jako tištěný zdroj


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP)
        self.resize(1500, 920)
        self.setAcceptDrops(True)
        self.doc: M.Document | None = None
        self.images: list[str] = []
        self.pixmaps: list[QPixmap | None] = []
        self.path = ""
        self.page = 0
        self.sel = -1                         # vybrané slovo (ověřování)
        self.family = _family()
        self.runner = Runner(self)
        self.runner.progress.connect(self._progress)
        self.runner.finished.connect(self._loaded)
        self.runner.failed.connect(self._failed)
        self.actions: dict[str, QAction] = {}
        self._build()
        self.live = Live(self)
        self._overlays()
        self._update_enabled()

    # --- stavba okna -------------------------------------------------------------------------------------------
    def _act(self, key: str, text: str, icon: str | None, slot, shortcut: str | None = None, tip: str = "",
             checkable: bool = False) -> QAction:
        a = QAction(glyphs.icon(icon) if icon else glyphs.icon("more"), text, self)
        if shortcut:
            a.setShortcut(QKeySequence(shortcut))
            a.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
        a.setToolTip(f"{text} ({shortcut})" if shortcut else text if not tip else tip)
        a.setCheckable(checkable)
        a.triggered.connect(slot)
        self.addAction(a)
        self.actions[key] = a
        return a

    def _build(self) -> None:
        A = self._act
        A("open", "Otevřít", "open", self.open_dialog, "Ctrl+O")
        A("run", "Rozpoznat", "scan", self.run, "F5")
        A("next", "Další ke kontrole", "next", lambda: self.step(1), None, "Další místo ke kontrole (Tab)")
        A("prev", "Předchozí", "prev", lambda: self.step(-1), None, "Předchozí místo ke kontrole (Shift+Tab)")
        A("ok", "Potvrdit", "verify", self.confirm, "Return")
        A("fix", "Opravit", "text", self.fix, "F2")
        A("docx", "Word", "word", lambda: self.export("docx"), "Ctrl+W")
        A("xlsx", "Excel", "excel", lambda: self.export("xlsx"), "Ctrl+E")
        A("txt", "Text", "text", lambda: self.export("txt"))
        A("md", "Markdown", "export", lambda: self.export("md"))
        A("json", "JSON", "export", lambda: self.export("json"))
        A("copy", "Kopírovat text", "copy", self.copy_text, "Ctrl+Shift+C")
        A("fitw", "Na šířku", "fit_width", self.fit_width, "Ctrl+2")
        A("fitp", "Celá strana", "fit_page", self.fit_page, "Ctrl+0")
        A("zin", "Zvětšit", "plus", lambda: self.zoom(1.2), "Ctrl++")
        A("zout", "Zmenšit", "minus", lambda: self.zoom(1 / 1.2), "Ctrl+-")
        A("counts", "Počty znaků", "structure", self.toggle_counts, None, "Počty znaků na řádku (výstup / obraz)", True)
        A("voted", "Rozhodnuté", "verify", self.toggle_voted, None, "Zeleně znaky rozhodnuté hlasováním", True)
        A("sync", "Propojit posun", "split", self.toggle_sync, None, "Zdroj a výstup se posouvají spolu", True)
        A("pgprev", "Předchozí strana", "up", lambda: self.goto_page(self.page - 1), "PgUp")
        A("pgnext", "Další strana", "down", lambda: self.goto_page(self.page + 1), "PgDown")
        A("about", "O aplikaci", "info", self.about, "F1")
        A("replay", "Přehrát průchod", "play", self.replay, "F6", "Přehrát, jak motory stránku četly (F6)", True)
        A("replay_slow", "Zpomaleně", "play", self.replay_slow, "Shift+F6", "Přehrát průchod zpomaleně (Shift+F6)", True)
        A("loupe", "Lupa", "loupe", self._overlays, "Ctrl+L", "Lupa na stejném místě vlevo i vpravo (Shift+kolečko = zvětšení)", True)
        A("rulers", "Pravítka", "ruler", self._overlays, None, "Pravítka v milimetrech na obou plochách", True)
        A("grid", "Mřížka", "grid", self._overlays, None, "Mřížka po 10 mm na obou plochách", True)
        A("guides", "Vodítka", "guides", self._overlays, None, "Zarovnání, účaří, bloky a nitkový kříž pod myší", True)
        A("clean", "Čisté", "clean", self.clean_view, None, "Vypnout lupu, pravítka, mřížku i vodítka")
        for k, key in (("loupe", "ui.loupe"), ("rulers", "ui.rulers"), ("grid", "ui.grid"), ("guides", "ui.guides")):
            self.actions[k].setChecked(config.get(key))
        self.actions["counts"].setChecked(config.get("ui.counts"))
        self.actions["voted"].setChecked(config.get("ui.show_voted"))
        self.actions["sync"].setChecked(config.get("ui.sync"))

        tabs = {"Domů": ["open", "run", "replay", None, "next", "ok", "fix", None, "docx", "xlsx", "copy"],
                "Ověřit": ["prev", "next", "ok", "fix", None, "voted", "counts", None, "loupe", "guides"],
                "Export": ["docx", "xlsx", "txt", "md", "json", "copy"],
                "Zobrazení": ["fitw", "fitp", "zin", "zout", None, "loupe", "rulers", "grid", "guides", "clean", None,
                              "sync", "counts", "voted", None, "replay", "replay_slow", None, "pgprev", "pgnext"],
                "Nápověda": ["about"]}
        self.tabbar = QTabBar()
        self.tabbar.setObjectName("rezimy")
        self.tabbar.setDrawBase(False)
        self.tabbar.setExpanding(False)
        self.stack = QStackedWidget()
        for name, keys in tabs.items():
            self.tabbar.addTab(name)
            bar = QToolBar(name)
            bar.setObjectName("lista_bar")
            bar.setIconSize(QSize(18, 18))
            bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            for k in keys:
                if k is None:
                    bar.addSeparator()
                else:
                    bar.addAction(self.actions[k])
            box = QWidget()
            box.setObjectName("lista")
            lay = QHBoxLayout(box)
            lay.setContentsMargins(6, 0, 6, 0)
            lay.addWidget(bar)
            lay.addStretch(1)
            self.stack.addWidget(box)
        self.tabbar.currentChanged.connect(self.stack.setCurrentIndex)
        self.stack.setFixedHeight(self.stack.sizeHint().height())

        # levý úzký pruh s ikonami panelů
        self.strip = QToolBar("Panely")
        self.strip.setObjectName("pruh_nastroju")
        self.strip.setOrientation(Qt.Orientation.Vertical)
        self.strip.setIconSize(QSize(20, 20))
        self.strip.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.panel_btn: dict[str, QAction] = {}
        for key, icon, tip in (("kontrola", "verify", "Ke kontrole"), ("stranky", "pages", "Stránky"),
                               ("struktura", "structure", "Struktura dokumentu"), ("info", "info", "Informace")):
            a = QAction(glyphs.icon(icon), tip, self)
            a.setCheckable(True)
            a.setToolTip(tip)
            a.triggered.connect(lambda on, k=key: self.toggle_panel(k, on))
            self.strip.addAction(a)
            self.panel_btn[key] = a
        self.panels = Panels()
        self.panels.go_word.connect(self.goto_word)
        self.panels.go_page.connect(self.goto_page)

        self.src = PageView("zdroj")
        self.out = PageView("vystup")
        for v, other in ((self.src, self.out), (self.out, self.src)):
            v.hovered.connect(other.set_hot)
            v.activated.connect(self._activate)
            v.zoomed.connect(lambda k, o=other: o.set_scale(k) if self.actions["sync"].isChecked() else None)
            v.horizontalScrollBar().valueChanged.connect(lambda val, o=other: self._sync(o, val, True))
            v.verticalScrollBar().valueChanged.connect(lambda val, o=other: self._sync(o, val, False))
            v.pointer.connect(other.set_pointer)
            v.magnified.connect(lambda m, o=other: (o.set_overlays({}, m), config.set("ui.loupe_mag", m)))
        self.split = QSplitter(Qt.Orientation.Horizontal)
        self.split.addWidget(self._titled(self.src, "Zdroj – upravený obraz (narovnaný, vyrovnané světlo)", None))
        self.split.addWidget(self._titled(self.out, "Výstup – pracovní kopie", "redukcionistický obraz: text, odstavce, tabulky"))
        self.split.setChildrenCollapsible(False)

        center = QWidget()
        h = QHBoxLayout(center)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        h.addWidget(self.strip)
        h.addWidget(self.panels)
        h.addWidget(self.split, 1)
        tabrow = QWidget()
        tabrow.setObjectName("rezimy_rada")
        tl = QHBoxLayout(tabrow)
        tl.setContentsMargins(8, 0, 0, 0)
        tl.addWidget(self.tabbar)
        tl.addStretch(1)
        self.file_lab = QLabel("")                 # otevřený soubor: hned vidět, s čím se pracuje
        self.file_lab.setObjectName("soubor")
        tl.addWidget(self.file_lab)
        tl.addSpacing(14)
        root = QWidget()
        v = QVBoxLayout(root)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(tabrow)
        v.addWidget(self.stack)
        v.addWidget(center, 1)
        self.setCentralWidget(root)

        sb = self.statusBar()
        self.msg = QLabel("Otevři sken, fotku nebo PDF (Ctrl+O) nebo ho sem přetáhni.")
        self.busy = QProgressBar()
        self.busy.setRange(0, 0)
        self.busy.setFixedWidth(120)
        self.busy.hide()
        self.lab_page, self.lab_words, self.lab_check, self.lab_light = QLabel(), QLabel(), QLabel(), QLabel()
        sb.addWidget(self.msg, 1)
        sb.addWidget(self.busy)
        for lab in (self.lab_page, self.lab_words, self.lab_check, self.lab_light):
            sb.addPermanentWidget(lab)
        panel = config.get("ui.panel")
        if panel in self.panel_btn:
            self.panel_btn[panel].setChecked(True)
            self.panels.show_panel(panel)
        else:
            self.panels.hide()

    def _titled(self, w: QWidget, title: str, note: str | None) -> QWidget:
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        head = QWidget()
        head.setObjectName("plocha_hlava")
        hl = QHBoxLayout(head)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.addWidget(QLabel(title))
        if note:
            n = QLabel(note)
            n.setObjectName("vystup_stitek")
            hl.addWidget(n)
        hl.addStretch(1)
        lay.addWidget(head)
        lay.addWidget(w, 1)
        return box

    # --- soubory a běh -----------------------------------------------------------------------------------------
    def open_dialog(self) -> None:
        start = os.path.dirname(self.path) if self.path else ""
        path, _f = QFileDialog.getOpenFileName(self, "Otevřít sken, fotku nebo PDF", start, OPEN_FILTER)
        if path:
            self.open(path)

    def set_file_label(self, name: str, pages: int = 0, size: int = 0) -> None:
        parts = [f"<b>{name}</b>"] + ([f"{pages} str."] if pages else []) + ([f"{size // 1024} kB"] if size else [])
        self.file_lab.setText(" · ".join(parts))

    def open(self, path: str, run: bool = True) -> None:
        self.live.stop_replay()
        self.path = path
        self.doc = None
        self.images, self.pixmaps = [], []
        self.panels.reset(os.path.basename(path))
        self.setWindowTitle(f"{os.path.basename(path)} – {APP}")
        self.set_file_label(os.path.basename(path), 0, os.path.getsize(path) if os.path.exists(path) else 0)
        config.add_recent(path)
        self.src.clear()
        self.out.clear()
        pm = QPixmap(path) if not path.lower().endswith(".pdf") else QPixmap()
        if not pm.isNull():
            self.src.scene().addPixmap(pm)
            self.src.scene().setSceneRect(0, 0, pm.width(), pm.height())
            self.src.fit_page(pm.width(), pm.height())
        self.msg.setText(f"Otevřeno: {os.path.basename(path)}")
        self._update_enabled()
        if run:
            self.run()

    def run(self) -> None:
        if not self.path:
            self.open_dialog()
            return
        self.busy.show()
        self.msg.setText("Spouštím oba motory… (asi 5–10 s na stranu)")
        self.live.start(self.path)
        self.runner.start(self.path)
        self._update_enabled()

    def _progress(self, text: str) -> None:
        self.msg.setText(text)

    def _failed(self, text: str) -> None:
        self.busy.hide()
        self.live.finish()
        self.msg.setText("Chyba: " + text)
        self._update_enabled()

    def _loaded(self, doc: M.Document, images: list[str]) -> None:
        self.busy.hide()
        self.live.finish()
        self.doc = doc
        self.images = images
        self.pixmaps = [QPixmap(p) if os.path.exists(p) else None for p in images]
        self.panels.fill(doc, self.pixmaps)
        self.page = 0
        self.show_page(0, fit=True)
        n = sum(p.stats.get("slov_ke_kontrole", 0) for p in doc.pages)
        self.msg.setText(f"Hotovo: {len(doc.pages)} str., ke kontrole {n} slov. Tab = další místo ke kontrole.")
        self._update_enabled()

    def show_page(self, i: int, fit: bool = False) -> None:
        if not self.doc or not (0 <= i < len(self.doc.pages)):
            return
        self.page = i
        page = self.doc.pages[i]
        pm = self.pixmaps[i] if i < len(self.pixmaps) else None
        keep = self.src.scale_k
        self.src.show_source(page, pm)
        self.out.show_output(page, pm, self.actions["counts"].isChecked(), self.actions["voted"].isChecked(), self.family)
        if fit:
            QTimer.singleShot(0, self.fit_width)
        else:
            self.src.set_scale(keep)
            self.out.set_scale(keep)
        st = page.stats
        sym, col, tip = LIGHT.get(st.get("semafor", ""), ("●", "#888", ""))
        self.lab_page.setText(f"strana {i + 1}/{len(self.doc.pages)}")
        self.lab_words.setText(f"{st.get('slov', 0)} slov · shoda motorů {100 * st.get('shoda', 0):.1f} %")
        self.lab_check.setText(f"ke kontrole {st.get('slov_ke_kontrole', 0)}")
        self.lab_light.setText(f"<span style='color:{col}'>{sym}</span> {tip.split(' – ')[0]}")
        self.lab_light.setToolTip(tip)
        self.sel = -1

    def goto_page(self, i: int) -> None:
        if self.doc and 0 <= i < len(self.doc.pages) and i != self.page:
            self.show_page(i)

    # --- ověřování ---------------------------------------------------------------------------------------------
    def _targets(self) -> list[int]:
        if not self.doc:
            return []
        page = self.doc.pages[self.page]
        return [k for k, (li, w) in enumerate(page_words(page))
                if w.unsure or (page.lines[li].flags and k == _first_word(page, li))]

    def step(self, d: int) -> None:
        t = self._targets()
        if not t:
            self.msg.setText("Na této straně není nic ke kontrole.")
            return
        later = [k for k in t if (k > self.sel if d > 0 else k < self.sel)]
        k = (later[0] if d > 0 else later[-1]) if later else (t[0] if d > 0 else t[-1])
        self.select(k)

    def select(self, k: int) -> None:
        self.sel = k
        for v in (self.src, self.out):
            v.set_hot(k)
            v.center_on_word(k)
        w = self.src.words[k][1] if 0 <= k < len(self.src.words) else None
        if w is not None:
            alts = sorted({a for ch in w.chars for a, _p in ch.alts if a})
            self.msg.setText(f"„{w.text}“" + (f" – druhé čtení: {', '.join(alts[:5])}" if alts else "") +
                             "   Enter = potvrdit, F2 = opravit, Tab = další")

    def goto_word(self, page: int, k: int) -> None:
        if page != self.page:
            self.show_page(page)
        self.select(k)

    def _activate(self, k: int) -> None:
        self.select(k)
        self.fix()

    def _word(self):
        if not self.doc or self.sel < 0:
            return None
        words = page_words(self.doc.pages[self.page])
        return words[self.sel][1] if self.sel < len(words) else None

    def confirm(self) -> None:
        w = self._word()
        if w is None:
            return
        for ch in w.chars:
            if ch.state in (M.UNSURE, M.ONE):
                ch.state = M.FIXED
        self._refresh_after_edit()
        self.step(1)

    def fix(self) -> None:
        w = self._word()
        if w is None:
            return
        if ask_hook is not None:
            new = ask_hook("Opravit slovo", w.text)
        else:
            new, ok = QInputDialog.getText(self, "Opravit slovo", "Správné znění:", text=w.text)
            new = new if ok else None
        if new is None or new == w.text:
            return
        box = w.box
        w.text = new
        w.chars = [M.Char(c, box, M.FIXED) for c in new]
        self._refresh_after_edit()

    def _refresh_after_edit(self) -> None:
        sel = self.sel
        page = self.doc.pages[self.page]
        page.stats = M.page_stats(page)
        self.panels.fill(self.doc, self.pixmaps)
        self.show_page(self.page)
        self.sel = sel
        for v in (self.src, self.out):
            v.set_hot(sel)

    def focusNextPrevChild(self, nxt: bool) -> bool:          # Tab / Shift+Tab = další / předchozí místo ke kontrole
        if self.doc is not None:
            self.step(1 if nxt else -1)
            return True
        return super().focusNextPrevChild(nxt)

    # --- výstupy ------------------------------------------------------------------------------------------------
    def export(self, kind: str) -> None:
        if not self.doc:
            return
        base = os.path.splitext(self.path)[0] + " (ocr)." + kind
        from ..cli import free_path
        suggestion = free_path(base)
        if file_hook is not None:
            path = file_hook(suggestion)
        else:
            path, _f = QFileDialog.getSaveFileName(self, "Uložit jako", suggestion, f"*.{kind}")
        if not path:
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            from ..export.files import write
            write(self.doc, kind, path, self.images, config.get("export.mark"))
            self.msg.setText(f"Uloženo: {path}")
        except OSError as e:
            QMessageBox.warning(self, APP, f"Soubor se nepodařilo uložit:\n{e}")
        finally:
            QApplication.restoreOverrideCursor()

    def copy_text(self) -> None:
        if self.doc:
            from ..export import text_out
            QApplication.clipboard().setText(text_out.plain(self.doc))
            self.msg.setText("Text zkopírován (odstavce bez zalomení řádků, tabulky s tabulátory).")

    # --- zobrazení -----------------------------------------------------------------------------------------------
    def _sync(self, other: PageView, val: int, horizontal: bool) -> None:
        if not self.actions["sync"].isChecked():
            return
        bar = other.horizontalScrollBar() if horizontal else other.verticalScrollBar()
        if bar.value() != val:
            bar.setValue(val)

    def fit_width(self) -> None:
        if self.doc:
            p = self.doc.pages[self.page]
            self.src.fit_width(p.width)
            self.out.set_scale(self.src.scale_k)

    def fit_page(self) -> None:
        if self.doc:
            p = self.doc.pages[self.page]
            self.src.fit_page(p.width, p.height)
            self.out.set_scale(self.src.scale_k)

    def zoom(self, f: float) -> None:
        self.src.zoom(f)
        self.out.set_scale(self.src.scale_k)

    def _overlays(self) -> None:
        opts = {k: self.actions[k].isChecked() for k in ("loupe", "rulers", "grid", "guides")}
        for k, v in opts.items():
            config.set("ui." + k, v)
        for v in (self.src, self.out):
            v.set_overlays(opts, config.get("ui.loupe_mag"))

    def clean_view(self) -> None:
        for k in ("loupe", "rulers", "grid", "guides"):
            self.actions[k].setChecked(False)
        self._overlays()

    def replay(self) -> None:                     # sloty bez parametrů: triggered posílá stav zaškrtnutí
        self._replay(False)

    def replay_slow(self) -> None:
        self._replay(True)

    def _replay(self, slow: bool) -> None:
        if self.live.viz.replaying:
            self.live.stop_replay()
            self._replay_done()
            return
        if not self.live.can_replay():
            self._replay_done()
            self.msg.setText("Průchod jde přehrát po rozpoznání souboru (záznam z posledního běhu).")
            return
        self.actions["replay_slow" if slow else "replay"].setChecked(True)
        self.live.replay(self.page, self._replay_done, slow)

    def _replay_done(self) -> None:
        for k in ("replay", "replay_slow"):
            self.actions[k].setChecked(False)
        self.show_page(self.page)

    def toggle_counts(self) -> None:
        config.set("ui.counts", self.actions["counts"].isChecked())
        self.show_page(self.page)

    def toggle_voted(self) -> None:
        config.set("ui.show_voted", self.actions["voted"].isChecked())
        self.show_page(self.page)

    def toggle_sync(self) -> None:
        config.set("ui.sync", self.actions["sync"].isChecked())

    def toggle_panel(self, key: str, on: bool) -> None:
        for k, a in self.panel_btn.items():
            if k != key:
                a.setChecked(False)
        if on:
            self.panels.show_panel(key)
            self.panels.show()
        else:
            self.panels.hide()
        config.set("ui.panel", key if on else "")

    def about(self) -> None:
        QMessageBox.about(self, APP, f"<b>{APP} {__version__}</b><br>OCR se dvěma nezávislými motory (Tesseract 5.5 a PP-OCRv5),"
                          " hlasováním po znacích a kontrolou počtu znaků z obrazu.<br>Vše běží v počítači, nic se neodesílá."
                          "<br><br>Licence AGPL-3.0; modely Apache-2.0. Kód: Kristína (Claude) pro Ondřeje Kaplana.")

    def _update_enabled(self) -> None:
        has = self.doc is not None
        for k in ("next", "prev", "ok", "fix", "docx", "xlsx", "txt", "md", "json", "copy", "pgprev", "pgnext"):
            self.actions[k].setEnabled(has)
        self.actions["run"].setEnabled(bool(self.path) and not self.runner.running())
        self.actions["replay"].setEnabled(has and not self.runner.running())
        self.actions["replay_slow"].setEnabled(has and not self.runner.running())

    # --- přetažení souboru ---------------------------------------------------------------------------------------
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        urls = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if urls:
            self.open(urls[0])

    def closeEvent(self, e):
        self.runner.cancel()
        self.runner.cleanup()
        super().closeEvent(e)


def _first_word(page: M.Page, li: int) -> int:
    k = 0
    for i, ln in enumerate(page.lines):
        if i == li:
            return k
        k += len(ln.words)
    return -1
