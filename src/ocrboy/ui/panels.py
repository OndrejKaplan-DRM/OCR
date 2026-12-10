"""Boční panely (otvírají se ikonami v úzkém levém pruhu): Ke kontrole, Stránky, Struktura, Informace."""
from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (QLabel, QListWidget, QListWidgetItem, QPlainTextEdit, QStackedWidget, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QWidget)

from ..core import model as M
from . import theme
from .pageview import page_words

KIND = {"para": "Odstavec", "heading": "Nadpis", "table": "Tabulka", "image": "Obrázek", "rule": "Linka"}
ROLE = {"stamp": "Razítko", "signature": "Podpis"}
LIGHT = {"zelena": ("●", "#2E9E5B", "zelená – číst, čísla ověřit namátkou"),
         "zluta": ("●", "#D4A017", "žlutá – projít označená místa"),
         "cervena": ("●", "#E5484D", "červená – nespoléhat, opsat z obrazu")}


class Panel(QWidget):
    def __init__(self, title: str, body: QWidget):
        super().__init__()
        self.setObjectName("panel_bok")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        head = QWidget()
        head.setObjectName("panel_hlava")
        hl = QVBoxLayout(head)
        hl.setContentsMargins(10, 6, 10, 6)
        lab = QLabel(title)
        hl.addWidget(lab)
        lay.addWidget(head)
        lay.addWidget(body, 1)


class Panels(QStackedWidget):
    go_word = Signal(int, int)          # strana, číslo slova
    go_page = Signal(int)

    def __init__(self):
        super().__init__()
        self.setMinimumWidth(230)
        self.setMaximumWidth(420)
        self.unsure = QListWidget()
        self.unsure.setIconSize(QSize(160, 26))
        self.unsure.itemActivated.connect(self._word)
        self.unsure.itemClicked.connect(self._word)
        self.pages = QListWidget()
        self.pages.itemClicked.connect(lambda it: self.go_page.emit(it.data(Qt.ItemDataRole.UserRole)))
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.info = QPlainTextEdit()
        self.info.setReadOnly(True)
        self.names = ["kontrola", "stranky", "struktura", "info"]
        for title, w in (("Ke kontrole", self.unsure), ("Stránky", self.pages), ("Struktura", self.tree), ("Informace", self.info)):
            self.addWidget(Panel(title, w))

    def show_panel(self, name: str) -> None:
        if name in self.names:
            self.setCurrentIndex(self.names.index(name))

    def _word(self, it: QListWidgetItem) -> None:
        d = it.data(Qt.ItemDataRole.UserRole)
        if d:
            self.go_word.emit(*d)

    def reset(self, name: str) -> None:
        """Nový soubor: pryč se stránkami a místy ke kontrole předchozího (Ondřej 2026-12-10: po otevření zůstaly
        stránky 1–5 starého souboru a nebylo poznat, že se načítá)."""
        self.unsure.clear()
        self.pages.clear()
        self.tree.clear()
        for w in (self.unsure, self.pages):
            it = QListWidgetItem(f"Načítám {name}…")
            it.setForeground(QColor(theme.c["ink3"]))
            it.setFlags(Qt.ItemFlag.NoItemFlags)
            w.addItem(it)

    def fill(self, doc: M.Document, pixmaps: list[QPixmap | None]) -> None:
        self.unsure.clear()
        self.pages.clear()
        self.tree.clear()
        for pi, page in enumerate(doc.pages):
            st = page.stats
            sym, col, _t = LIGHT.get(st.get("semafor", ""), ("●", "#888888", ""))
            how = ("text z PDF" if page.prep.get("zdroj") == "vrstva"      # digitální strana: bez OCR, přesně
                   else f"shoda {100 * st.get('shoda', 0):.1f} %")
            it = QListWidgetItem(f"{sym}  Strana {pi + 1}   ·   {st.get('slov_ke_kontrole', 0)} ke kontrole   ·   {how}")
            it.setForeground(QColor(theme.c["ink"]))
            it.setData(Qt.ItemDataRole.UserRole, pi)
            it.setToolTip(LIGHT.get(st.get("semafor", ""), ("", "", ""))[2])
            self.pages.addItem(it)
            pm = pixmaps[pi] if pi < len(pixmaps) else None
            seen_lines: set[int] = set()
            for wi, (li, w) in enumerate(page_words(page)):
                flagged = page.lines[li].flags and li not in seen_lines
                if not w.unsure and not flagged:
                    continue
                if flagged:
                    seen_lines.add(li)
                alts = sorted({a for ch in w.chars if ch.state in (M.UNSURE, M.ONE) for a, _p in ch.alts if a})
                label = w.text + (f"   ← {', '.join(alts[:4])}" if alts else "") + (f"   [{w.note}]" if w.note else "")
                if not w.unsure:
                    ln = page.lines[li]
                    label = f"řádek „{ln.text[:40]}…“: znaků {ln.n_chars}, v obraze {ln.ink}"
                item = QListWidgetItem(label)
                item.setData(Qt.ItemDataRole.UserRole, (pi, wi))
                if pm is not None and not pm.isNull():
                    x0, y0, x1, y1 = w.box
                    crop = pm.copy(max(0, x0 - 6), max(0, y0 - 6), x1 - x0 + 12, y1 - y0 + 12)
                    item.setIcon(QIcon(crop.scaled(160, 26, Qt.AspectRatioMode.KeepAspectRatio,
                                                   Qt.TransformationMode.SmoothTransformation)))
                self.unsure.addItem(item)
            root = QTreeWidgetItem([f"Strana {pi + 1}"])
            self.tree.addTopLevelItem(root)
            for b in page.blocks:
                name = ROLE.get(b.role, KIND.get(b.kind, b.kind))
                if b.kind == "table":
                    name += f" {b.rows} × {b.cols}" + (" (s linkami)" if b.ruled else " (bez linek)")
                text = b.text.replace("\n", " / ")[:70] if b.kind not in ("image", "rule") else ""
                QTreeWidgetItem(root, [f"{name}  {text}"])
            root.setExpanded(True)
        if self.unsure.count() == 0:
            self.unsure.addItem(QListWidgetItem("Nic ke kontrole – motory se shodly všude."))
        self.info.setPlainText(info_text(doc))


def info_text(doc: M.Document) -> str:
    lines = [f"Soubor: {doc.source}", "Motory:"] + [f"  {k}: {v}" for k, v in doc.engines.items()] + [""]
    for pi, p in enumerate(doc.pages):
        st = p.stats
        lines += [f"Strana {pi + 1}: {p.width} × {p.height} bodů, {p.dpi:.0f} DPI",
                  f"  předúprava: {', '.join(p.prep.get('kroky', [])) or 'beze změny'}",
                  f"  slov {st.get('slov')}, znaků {st.get('znaku')}, shoda motorů {100 * st.get('shoda', 0):.1f} %",
                  f"  ke kontrole: slov {st.get('slov_ke_kontrole')}, řádků {st.get('radku_ke_kontrole')}",
                  f"  stavy znaků: {st.get('stavy')}",
                  f"  časy (s): {p.times}"] + [f"  ! {f}" for f in p.flags]
        if p.checks:
            ok = sum(1 for c in p.checks if c["ok"])
            lines.append(f"  kontrolní součty a číslice: sedí {ok}, nesedí {len(p.checks) - ok}")
            lines += [f"    {'✓' if c['ok'] else '✗'} {c['druh']}: {c['text']}" for c in p.checks[:30]]
        typo = p.typo or {}
        if typo:
            lines.append(f"  písmo: velikosti {typo.get('velikosti_b')} b., vodítek zarovnání {len(p.guides)}")
        lines.append("")
    lines.append("Žlutě = motory se neshodly; oranžově = znak viděl jen jeden motor; červeně čárkovaně = počet znaků na řádku "
                 "nesouhlasí s obrazem; zeleně = kontrolní součet nebo číslice sedí. Tab = další místo ke kontrole, Enter = potvrdit,"
                 " F2 = opravit.")
    return "\n".join(lines)
