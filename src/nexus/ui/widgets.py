"""Componentes visuais reutilizáveis."""
from PySide6.QtCore import QEasingCurve, QPointF, QPropertyAnimation, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QProgressBar, QScrollArea,
                               QSizePolicy, QVBoxLayout, QWidget)

from ..core.theme import theme

SECOND = "#22D3A6"


class Sparkline(QWidget):
    def __init__(self, maxv=100.0, auto=False, min_h=64, colors=None):
        super().__init__()
        self.maxv, self.auto, self.colors = maxv, auto, colors
        self.series = []
        self.setMinimumHeight(min_h)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_series(self, *series):
        self.series = [list(s) for s in series]
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect().adjusted(0, 4, 0, -2)
        pal = theme.pal
        p.setPen(QPen(QColor(pal["border"]), 1))
        for f in (0, 0.5, 1):
            y = r.top() + r.height() * f
            p.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))
        if not self.series:
            return
        top = self.maxv
        if self.auto:
            top = max(1.0, max((max(s) if s else 0) for s in self.series) * 1.2)
        colors = self.colors or [pal["accent"], SECOND]
        for i, s in enumerate(self.series):
            n = len(s)
            if n < 2:
                continue
            step = r.width() / (n - 1)
            path = QPainterPath()
            for j, v in enumerate(s):
                x, y = r.left() + j * step, r.bottom() - min(v, top) / top * r.height()
                path.moveTo(x, y) if j == 0 else path.lineTo(x, y)
            c = QColor(colors[i % len(colors)])
            if i == 0:
                fill = QPainterPath(path)
                fill.lineTo(r.right(), r.bottom())
                fill.lineTo(r.left(), r.bottom())
                fill.closeSubpath()
                g = QLinearGradient(0, r.top(), 0, r.bottom())
                c1, c2 = QColor(c), QColor(c)
                c1.setAlpha(90)
                c2.setAlpha(0)
                g.setColorAt(0, c1)
                g.setColorAt(1, c2)
                p.fillPath(fill, g)
            p.setPen(QPen(c, 2))
            p.drawPath(path)
        p.end()


class SmoothBar(QProgressBar):
    def __init__(self):
        super().__init__()
        self.setRange(0, 1000)
        self.setTextVisible(False)
        self._anim = QPropertyAnimation(self, b"value", self)
        self._anim.setDuration(350)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def set_percent(self, v):
        self._anim.stop()
        self._anim.setStartValue(self.value())
        self._anim.setEndValue(int(max(0, min(100, v)) * 10))
        self._anim.start()


class Card(QFrame):
    def __init__(self, title=""):
        super().__init__()
        self.setObjectName("Card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(18, 16, 18, 16)
        self.body.setSpacing(8)
        if title:
            t = QLabel(title.upper())
            t.setObjectName("CardTitle")
            self.body.addWidget(t)


def label(text="", obj=None, wrap=False):
    l = QLabel(text)
    if obj:
        l.setObjectName(obj)
    l.setWordWrap(wrap)
    return l


def page_header(title, subtitle=""):
    w = QWidget()
    v = QVBoxLayout(w)
    v.setContentsMargins(0, 0, 0, 0)
    v.setSpacing(2)
    v.addWidget(label(title, "H1"))
    if subtitle:
        v.addWidget(label(subtitle, "Muted", True))
    return w


class FlowGrid(QWidget):
    """Grade responsiva: o número de colunas se adapta à largura da janela."""

    def __init__(self, min_w=340):
        super().__init__()
        self.min_w, self.items, self._cols = min_w, [], 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(16)

    def set_items(self, widgets):
        for w in self.items:
            self.grid.removeWidget(w)
            w.hide()
        self.items = list(widgets)
        self._cols = 0
        self.relayout()

    def relayout(self):
        cols = max(1, min(len(self.items) or 1, self.width() // self.min_w))
        if cols == self._cols and self.grid.count() == len(self.items):
            return
        self._cols = cols
        for w in self.items:
            self.grid.removeWidget(w)
        for c in range(8):
            self.grid.setColumnStretch(c, 0)
        for i, w in enumerate(self.items):
            self.grid.addWidget(w, i // cols, i % cols)
            w.show()
        for c in range(cols):
            self.grid.setColumnStretch(c, 1)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.relayout()


def scroll(widget):
    s = QScrollArea()
    s.setWidgetResizable(True)
    s.setFrameShape(QFrame.NoFrame)
    s.setWidget(widget)
    return s


def hbox(*widgets, stretch_last=False):
    w = QWidget()
    h = QHBoxLayout(w)
    h.setContentsMargins(0, 0, 0, 0)
    for x in widgets:
        h.addWidget(x)
    if stretch_last:
        h.addStretch(1)
    return w
