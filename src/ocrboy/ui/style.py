"""Vzhled: Fusion, paleta a šablona stylů z barev v theme.py (moderní vzhled převzatý z PDF-boy, týž autor)."""
from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication, QStyleFactory

from . import theme

MODERN = """
QMainWindow, QDialog {{ background: {chrome}; }}
QMenuBar {{ background: {chrome}; border-bottom: 1px solid {line}; }}
QMenuBar::item {{ padding: 4px 9px; background: transparent; border-radius: 4px; }}
QMenuBar::item:selected {{ background: {hover}; }}
QMenu {{ background: {paper}; border: 1px solid {line}; padding: 4px; }}
QMenu::item {{ padding: 5px 28px 5px 12px; border-radius: 4px; }}
QMenu::item:selected {{ background: {accent_soft}; color: {ink}; }}
QMenu::item:disabled {{ color: {ink3}; }}
QMenu::separator {{ height: 1px; background: {line}; margin: 4px 8px; }}
QMenu::icon {{ padding-left: 8px; }}

QToolBar {{ background: {chrome}; border: 0; spacing: 2px; padding: 5px 8px; }}
QToolBar#nastroje {{ border-bottom: 1px solid {line}; }}
QToolBar#pruh_nastroju {{ border-right: 1px solid {line}; padding: 8px 5px; spacing: 4px; }}
QToolBar#pruh_panelu {{ border-left: 1px solid {line}; padding: 8px 5px; spacing: 4px; }}
QToolBar#fkeys {{ border-top: 1px solid {line}; padding: 3px 6px; }}
QToolBar::separator:horizontal {{ background: {line}; width: 1px; margin: 5px 7px; }}
QToolBar::separator:vertical {{ background: {line}; height: 1px; margin: 7px 5px; }}
QToolButton {{ border: 1px solid transparent; border-radius: 6px; padding: 4px; color: {ink}; background: transparent; }}
QToolButton:hover {{ background: {hover}; }}
QToolButton:pressed {{ background: {press}; }}
QToolButton:checked {{ background: {accent_soft}; border-color: {accent_soft}; }}
QToolButton:disabled {{ color: {ink3}; }}
QToolButton[popupMode="1"] {{ padding-right: 15px; }}
QToolButton::menu-button {{ border: 0; border-radius: 6px; width: 13px; }}
QToolButton::menu-button:hover {{ background: {press}; }}
QToolButton::menu-indicator {{ image: none; width: 0; }}
QPushButton#prikazy {{ background: {paper}; border: 1px solid {line}; border-radius: 6px; color: {ink2}; padding: 5px 11px; text-align: left; }}
QPushButton#prikazy:hover {{ border-color: {ink3}; color: {ink}; }}
QPushButton#prikazy QLabel {{ color: {ink3}; }}
QToolButton#zavrit_zalozku {{ padding: 2px; margin-left: 6px; border-radius: 4px; }}
QWidget#panel_hlava {{ background: {accent}; border: 0; }}
QWidget#panel_hlava QLabel {{ font-weight: bold; color: #FFFFFF; }}
QToolButton#panel_zavrit:hover {{ background: rgba(255, 255, 255, 46); }}
QToolButton#panel_zavrit:pressed {{ background: rgba(255, 255, 255, 80); }}
QPushButton#fkey {{ background: transparent; border: 1px solid transparent; border-radius: 5px; padding: 3px 8px;
    text-align: left; color: {ink}; }}
QPushButton#fkey:hover {{ background: {hover}; border-color: {line}; }}
QPushButton#fkey:pressed {{ background: {press}; }}

QToolBar QLineEdit, QToolBar QComboBox, QWidget#hledani QLineEdit {{ background: {paper}; border: 1px solid {line}; border-radius: 6px;
    padding: 3px 6px; selection-background-color: {accent}; selection-color: #FFFFFF; }}
QToolBar QLineEdit:focus, QToolBar QComboBox:focus, QWidget#hledani QLineEdit:focus {{ border-color: {accent}; }}
QToolBar QLabel {{ color: {ink2}; }}
QToolBar QComboBox::drop-down {{ border: 0; width: 0; }}

QTabWidget#dokumenty::pane {{ border: 0; border-top: 1px solid {line}; }}
QTabWidget#dokumenty::tab-bar {{ left: 8px; }}
QTabBar#docs {{ background: {chrome}; }}
QTabBar#docs::tab {{ background: transparent; color: {ink2}; padding: 7px 12px 6px 12px; margin: 4px 2px 0 0; border: 1px solid transparent;
    border-bottom: 0; border-top-left-radius: 7px; border-top-right-radius: 7px; min-width: 90px; }}
QTabBar#docs::tab:hover:!selected {{ background: {hover}; color: {ink}; }}
QTabBar#docs::tab:selected {{ background: {paper}; color: {ink}; border-color: {line}; border-top: 2px solid {accent}; }}

QStatusBar {{ background: {chrome}; border-top: 1px solid {line}; color: {ink2}; }}
QStatusBar::item {{ border: 0; }}
QStatusBar QLabel {{ padding: 1px 9px; color: {ink2}; border-left: 1px solid {line}; }}
QStatusBar QLabel#priznaky {{ color: #8A5A00; font-weight: bold; }}

QDockWidget {{ color: {ink}; font-weight: bold; }}
QDockWidget::title {{ background: {chrome}; padding: 8px 10px; border-bottom: 1px solid {line}; text-align: left; }}
QMainWindow::separator {{ background: {line}; width: 1px; height: 1px; }}
QTabWidget#panel::pane {{ border: 0; }}
QTreeView, QTableView, QListWidget, QListView {{ background: {paper}; border: 0; alternate-background-color: #F7F8FA; outline: 0; }}
QTreeView::item, QListWidget::item {{ padding: 3px 4px; }}
QTreeView::item:selected, QListWidget::item:selected {{ background: {accent_soft}; color: {ink}; }}
QListView#pages {{ background: {desk}; }}
QListView#pages::item {{ color: {ink2}; border-radius: 4px; }}
QListView#pages::item:selected {{ background: {accent}; color: #FFFFFF; }}
QWidget#uvod {{ background: {desk}; }}
QFrame#uvod_list {{ background: {paper}; border: 1px solid {page_edge}; border-bottom: 0; }}
QFrame#uvod_list QLabel {{ color: {ink2}; }}
QFrame#uvod_list QLabel#uvod_nadpis {{ font-size: 21pt; font-weight: bold; color: {ink}; }}
QFrame#uvod_list QLabel#uvod_oddil {{ color: {ink}; font-weight: bold; padding-bottom: 5px; border-bottom: 1px solid {line}; }}
QListWidget#uvod_seznam {{ background: {paper}; }}
QPushButton#hlavni {{ background: {accent}; color: #FFFFFF; border: 0; border-radius: 6px; padding: 7px 16px; font-weight: bold; }}
QPushButton#hlavni:hover {{ background: #1C4AA6; }}

QScrollBar:vertical {{ background: transparent; width: 13px; margin: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 13px; margin: 0; }}
QScrollBar::handle {{ background: #BBC1CA; border-radius: 4px; margin: 3px; }}
QScrollBar::handle:vertical {{ min-height: 36px; }}
QScrollBar::handle:horizontal {{ min-width: 36px; }}
QScrollBar::handle:hover {{ background: #9AA2AD; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QToolTip {{ background: {tip}; color: #FFFFFF; border: 0; padding: 4px 7px; }}
QPushButton#fkey {{ padding: 3px 6px; text-align: left; border: 1px solid {line}; border-radius: 5px; background: {paper}; }}
QPushButton#fkey:hover {{ background: {hover}; }}
QLineEdit#palette {{ font-size: 11pt; padding: 6px 8px; border: 1px solid {accent}; border-radius: 6px; background: {paper}; }}
QWidget#hledani {{ background: {chrome}; border-bottom: 1px solid {line}; }}

QTabBar#rezimy {{ background: {chrome}; }}
QTabBar#rezimy::tab {{ background: transparent; color: {ink2}; padding: 6px 14px 5px 14px; margin: 3px 1px 0 0; border: 1px solid transparent;
    border-bottom: 0; border-top-left-radius: 6px; border-top-right-radius: 6px; }}
QTabBar#rezimy::tab:hover:!selected {{ background: {hover}; color: {ink}; }}
/* vybraná záložka bez tučného: Qt počítá šířku z běžného řezu, tučná „Nápověda“ se ořízla a objevily se šipky (2026-12-10) */
QTabBar#rezimy::tab:selected {{ background: {paper}; color: {ink}; border-color: {line}; border-top: 2px solid {accent}; }}
QWidget#lista {{ background: {paper}; border-bottom: 1px solid {line}; }}
QWidget#rezimy_rada {{ background: {chrome}; border-bottom: 1px solid {line}; }}
QToolBar#lista_bar {{ background: transparent; padding: 3px 2px; }}
QWidget#lista QToolButton {{ padding: 3px 7px; }}
QWidget#plocha_hlava {{ background: {chrome}; border-bottom: 1px solid {line}; }}
QLabel#soubor {{ color: {ink}; font-size: 10pt; padding: 2px 8px; border: 1px solid {line}; border-radius: 6px;
  background: {paper}; }}
QWidget#plocha_hlava QLabel {{ color: {ink2}; padding: 3px 8px; }}
QLabel#vystup_stitek {{ color: #6B5200; font-weight: bold; }}
QWidget#panel_bok {{ background: {paper}; border-right: 1px solid {line}; }}
QProgressBar {{ border: 1px solid {line}; border-radius: 4px; background: {paper}; height: 12px; text-align: center; color: {ink2}; }}
QProgressBar::chunk {{ background: {accent}; border-radius: 3px; }}
"""

UI_FONTS = ("Segoe UI", "Selawik", "Fira Sans", "Inter", "DejaVu Sans")


def apply(app: QApplication, font_pt: int = 9) -> None:
    st = QStyleFactory.create("Fusion")
    if st:
        app.setStyle(st)
    c = theme.c
    pal = QPalette()
    for role, col in ((QPalette.ColorRole.Window, c["chrome"]), (QPalette.ColorRole.Button, c["chrome"]), (QPalette.ColorRole.Base, c["paper"]),
                      (QPalette.ColorRole.AlternateBase, "#F7F8FA"), (QPalette.ColorRole.WindowText, c["ink"]), (QPalette.ColorRole.Text, c["ink"]),
                      (QPalette.ColorRole.ButtonText, c["ink"]), (QPalette.ColorRole.Highlight, c["accent"]),
                      (QPalette.ColorRole.HighlightedText, "#FFFFFF"), (QPalette.ColorRole.PlaceholderText, c["ink3"]),
                      (QPalette.ColorRole.ToolTipBase, c["tip"]), (QPalette.ColorRole.ToolTipText, "#FFFFFF"),
                      (QPalette.ColorRole.Mid, c["line"]), (QPalette.ColorRole.Dark, c["ink3"]), (QPalette.ColorRole.Light, "#FFFFFF"),
                      (QPalette.ColorRole.Midlight, c["hover"]), (QPalette.ColorRole.Link, c["accent"])):
        pal.setColor(role, QColor(col))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText, QPalette.ColorRole.WindowText):
        pal.setColor(QPalette.ColorGroup.Disabled, role, QColor(c["ink3"]))
    app.setPalette(pal)
    app.setStyleSheet(MODERN.format(**c))
    fams = set(QFontDatabase.families())
    face = next((f for f in UI_FONTS if f in fams), None)
    if face:
        app.setFont(QFont(face, font_pt))
