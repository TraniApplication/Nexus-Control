"""Temas e folha de estilo (QSS) do aplicativo."""
from string import Template

from PySide6.QtGui import QColor

PALETTES = {
    "Grafite Azul": dict(bg="#0F1115", side="#14171D", card="#1B1F27", border="#2A2F3A",
                         text="#E8EAF0", muted="#8A92A6", accent="#3D7BFF"),
    "Grafite Roxo": dict(bg="#100F14", side="#15141B", card="#1D1B26", border="#2E2B3B",
                         text="#EAE8F0", muted="#9390A6", accent="#8B5CF6"),
    "Claro": dict(bg="#F3F4F8", side="#FFFFFF", card="#FFFFFF", border="#DDE0E8",
                  text="#1B1F27", muted="#6B7280", accent="#2F6BFF"),
}


class Theme:
    def __init__(self):
        self.name = "Grafite Azul"
        self.pal = dict(PALETTES[self.name])

    def set(self, name, accent=None):
        self.name = name if name in PALETTES else "Grafite Azul"
        self.pal = dict(PALETTES[self.name])
        if accent:
            self.pal["accent"] = accent


theme = Theme()

QSS = Template("""
* { font-family: "Segoe UI Variable", "Segoe UI", "Noto Sans", sans-serif; font-size: 10pt; }
QWidget { color: $text; }
QMainWindow, QDialog, QMessageBox, QWidget#Root { background: $bg; }
QToolTip { background: $card; color: $text; border: 1px solid $border; padding: 4px; }
QFrame#Card { background: $card; border: 1px solid $border; border-radius: 14px; }
QFrame#Sidebar { background: $side; border-right: 1px solid $border; }
QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
QLabel { background: transparent; }
QLabel#Big { font-size: 30pt; font-weight: 600; }
QLabel#Mid { font-size: 22pt; font-weight: 600; }
QLabel#CardTitle { color: $muted; font-size: 8.5pt; font-weight: 600; }
QLabel#Muted { color: $muted; }
QLabel#H1 { font-size: 20pt; font-weight: 600; }
QLabel#Logo { font-size: 13pt; font-weight: 700; letter-spacing: 2px; }
QLabel#Toast { background: $card; border: 1px solid $accent; border-radius: 10px; padding: 10px 16px; }
QPushButton { background: $card; border: 1px solid $border; border-radius: 8px; padding: 7px 14px; }
QPushButton:hover { border-color: $accent; }
QPushButton:pressed { background: $accent_soft; }
QPushButton:disabled { color: $muted; border-color: $border; }
QPushButton#Primary { background: $accent; border-color: $accent; color: #FFFFFF; font-weight: 600; }
QPushButton#Primary:hover { background: $hover; }
QPushButton#Danger { color: #F0605D; border-color: #F0605D; }
QPushButton#Fav { padding: 10px 14px; text-align: left; }
QPushButton#Nav { text-align: left; border: none; background: transparent; padding: 11px 14px;
                  border-radius: 10px; color: $muted; }
QPushButton#Nav:hover { background: $card; color: $text; }
QPushButton#Nav:checked { background: $accent_soft; color: $text; font-weight: 600; }
QLineEdit, QSpinBox, QComboBox, QDateTimeEdit, QKeySequenceEdit, QPlainTextEdit, QDoubleSpinBox {
  background: $card; border: 1px solid $border; border-radius: 8px; padding: 6px 8px; selection-background-color: $accent; }
QLineEdit:focus, QSpinBox:focus, QComboBox:focus, QDateTimeEdit:focus { border-color: $accent; }
QComboBox QAbstractItemView, QMenu { background: $card; border: 1px solid $border; selection-background-color: $accent; }
QMenu::item { padding: 7px 22px; }
QMenu::item:selected { background: $accent; color: #FFFFFF; }
QTableWidget, QTreeWidget, QListWidget { background: $card; border: 1px solid $border; border-radius: 10px;
  gridline-color: $border; selection-background-color: $accent_soft; selection-color: $text; outline: 0; }
QTableWidget::item, QTreeWidget::item, QListWidget::item { padding: 5px; }
QHeaderView::section { background: $side; color: $muted; border: none; padding: 8px; font-weight: 600; }
QTabWidget::pane { border: none; }
QTabBar::tab { background: transparent; padding: 9px 16px; color: $muted; border-bottom: 2px solid transparent; }
QTabBar::tab:selected { color: $text; border-bottom: 2px solid $accent; }
QTabBar::tab:hover { color: $text; }
QProgressBar { background: $border; border: none; border-radius: 5px; max-height: 10px; min-height: 10px; }
QProgressBar::chunk { background: $accent; border-radius: 5px; }
QCheckBox { spacing: 8px; background: transparent; }
QCheckBox::indicator, QListWidget::indicator, QTreeView::indicator {
  width: 16px; height: 16px; border: 1px solid $border; border-radius: 4px; background: $card; }
QCheckBox::indicator:checked, QListWidget::indicator:checked, QTreeView::indicator:checked {
  background: $accent; border-color: $accent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: $border; border-radius: 4px; min-height: 30px; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: $border; border-radius: 4px; min-width: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
""")


def build_qss(p=None) -> str:
    p = p or theme.pal
    c = QColor(p["accent"])
    return QSS.substitute(
        p,
        hover=c.lighter(118).name(),
        accent_soft=f"rgba({c.red()},{c.green()},{c.blue()},60)",
    )
