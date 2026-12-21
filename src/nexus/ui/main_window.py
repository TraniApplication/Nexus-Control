import time

import qtawesome as qta
from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTimer
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import (QApplication, QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QMainWindow, QMenu,
                               QPushButton, QStackedWidget, QSystemTrayIcon, QVBoxLayout, QWidget)

from ..core.paths import APP_TITLE, resource_path
from ..core.theme import build_qss, theme
from ..core.winutil import is_admin
from ..modules.dashboard.page import CustomizeDialog, DashboardPage
from ..modules.file_manager.page import FilesPage
from ..modules.hardware.page import HardwarePage
from ..modules.productivity.page import ProductivityPage
from ..modules.settings.page import SettingsPage
from ..modules.shortcuts.page import ShortcutsPage
from ..modules.startup.page import StartupPage
from ..modules.system_tools.page import ToolsPage

NAV = [
    ("Dashboard", "mdi6.view-dashboard-outline", DashboardPage),
    ("Hardware", "mdi6.chip", HardwarePage),
    ("Inicialização", "mdi6.rocket-launch-outline", StartupPage),
    ("Atalhos", "mdi6.keyboard-outline", ShortcutsPage),
    ("Arquivos", "mdi6.folder-search-outline", FilesPage),
    ("Produtividade", "mdi6.timer-outline", ProductivityPage),
    ("Ferramentas", "mdi6.tools", ToolsPage),
    ("Configurações", "mdi6.cog-outline", SettingsPage),
]
TOAST_COLORS = {"ok": "#22C55E", "erro": "#F0605D", "info": None}


class MainWindow(QMainWindow):
    def __init__(self, ctx):
        super().__init__()
        self.ctx, self._quit = ctx, False
        self.setWindowTitle(APP_TITLE)
        self.setMinimumSize(760, 520)
        self.resize(1180, 740)
        ico = resource_path("assets/icons/nexus.ico")
        self.app_icon = QIcon(str(ico)) if ico.exists() else QIcon()
        self.setWindowIcon(self.app_icon)

        ctx.toast = self.toast
        ctx.apply_theme = self.apply_theme
        ctx.open_customize = self.open_customize

        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        self.side = QFrame()
        self.side.setObjectName("Sidebar")
        sv = QVBoxLayout(self.side)
        sv.setContentsMargins(12, 18, 12, 14)
        sv.setSpacing(4)
        self.logo = QLabel("NEXUS CONTROL")
        self.logo.setObjectName("Logo")
        self.logo.setContentsMargins(8, 0, 0, 14)
        sv.addWidget(self.logo)
        self.stack = QStackedWidget()
        self.navs = []
        for i, (name, icon, cls) in enumerate(NAV):
            b = QPushButton("  " + name)
            b.setObjectName("Nav")
            b.setCheckable(True)
            b.setAutoExclusive(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip(name)
            b.clicked.connect(lambda _=False, n=i: self.go(n))
            sv.addWidget(b)
            self.navs.append((b, name, icon))
            self.stack.addWidget(cls(ctx))
        sv.addStretch(1)
        self.foot = QLabel("● Administrador" if is_admin() else "○ Usuário padrão")
        self.foot.setObjectName("Muted")
        self.foot.setContentsMargins(8, 0, 0, 0)
        sv.addWidget(self.foot)
        self.side.setFixedWidth(220)
        h.addWidget(self.side)
        h.addWidget(self.stack, 1)

        self.toast_lbl = QLabel(self)
        self.toast_lbl.setObjectName("Toast")
        self.toast_lbl.setWordWrap(True)
        self.toast_lbl.hide()
        self.toast_timer = QTimer(self, singleShot=True)
        self.toast_timer.timeout.connect(self.toast_lbl.hide)

        self.setup_tray()
        self.apply_theme()
        self.navs[0][0].setChecked(True)
        self.go(0, animate=False)

        # tempo de uso do aplicativo
        self._last = time.monotonic()
        self.usage_timer = QTimer(self)
        self.usage_timer.timeout.connect(self.flush_usage)
        self.usage_timer.start(15000)

    # ---- navegação / visual
    def go(self, i, animate=True):
        self.stack.setCurrentIndex(i)
        self.navs[i][0].setChecked(True)
        if animate:
            w = self.stack.currentWidget()
            eff = QGraphicsOpacityEffect(w)
            w.setGraphicsEffect(eff)
            a = QPropertyAnimation(eff, b"opacity", w)
            a.setDuration(220)
            a.setStartValue(0.0)
            a.setEndValue(1.0)
            a.setEasingCurve(QEasingCurve.OutCubic)
            a.finished.connect(lambda w=w: w.setGraphicsEffect(None))
            a.start(QPropertyAnimation.DeleteWhenStopped)

    def apply_theme(self):
        s = self.ctx.settings
        theme.set(s.get("theme"), s.get("accent"))
        QApplication.instance().setStyleSheet(build_qss())
        for b, _, icon in self.navs:
            b.setIcon(qta.icon(icon, color=theme.pal["muted"], color_on=theme.pal["text"]))
        for w in self.findChildren(QWidget):
            w.update()

    def open_customize(self):
        self.go(0)
        self.stack.widget(0).customize()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        compact = self.width() < 900
        self.side.setFixedWidth(68 if compact else 220)
        self.logo.setText("NX" if compact else "NEXUS CONTROL")
        self.foot.setVisible(not compact)
        for b, name, _ in self.navs:
            b.setText("" if compact else "  " + name)
        self.place_toast()

    def toast(self, msg, kind="info"):
        c = TOAST_COLORS.get(kind)
        self.toast_lbl.setStyleSheet(f"border-color:{c};" if c else "")
        self.toast_lbl.setText(msg)
        self.toast_lbl.setMaximumWidth(min(480, self.width() - 40))
        self.toast_lbl.adjustSize()
        self.place_toast()
        self.toast_lbl.show()
        self.toast_lbl.raise_()
        self.toast_timer.start(4000)

    def place_toast(self):
        self.toast_lbl.move(self.width() - self.toast_lbl.width() - 24, self.height() - self.toast_lbl.height() - 24)

    # ---- bandeja
    def setup_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(self.app_icon, self)
        self.tray.setToolTip(APP_TITLE)
        m = QMenu()
        a_open = QAction("Abrir NEXUS CONTROL", m)
        a_open.triggered.connect(self.show_normal)
        a_quit = QAction("Sair", m)
        a_quit.triggered.connect(self.quit_app)
        m.addAction(a_open)
        m.addSeparator()
        m.addAction(a_quit)
        self.tray.setContextMenu(m)
        self.tray.activated.connect(lambda r: self.show_normal() if r == QSystemTrayIcon.Trigger else None)
        self.tray.show()
        self._menu = m

    def notify(self, title, msg):
        self.toast(f"{title}: {msg}", "info")
        if self.tray:
            self.tray.showMessage(title, msg, QSystemTrayIcon.Information, 6000)

    def show_normal(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def changeEvent(self, e):
        super().changeEvent(e)
        if e.type() == e.Type.WindowStateChange and self.isMinimized() and self.tray and self.ctx.settings.get("minimize_to_tray"):
            QTimer.singleShot(0, self.hide)

    def closeEvent(self, e):
        if not self._quit and self.tray and self.ctx.settings.get("close_to_tray"):
            e.ignore()
            self.hide()
            if not self.ctx.settings.get("tray_hint_shown"):
                self.tray.showMessage(APP_TITLE, "O NEXUS CONTROL continua em execução na bandeja do sistema.",
                                      QSystemTrayIcon.Information, 5000)
                self.ctx.settings.set("tray_hint_shown", True)
            return
        self.flush_usage()
        self.ctx.sensors.stop()
        self.ctx.hotkeys.clear()
        e.accept()
        QApplication.quit()

    def quit_app(self):
        self._quit = True
        self.close()

    def flush_usage(self):
        now = time.monotonic()
        dt, self._last = now - self._last, now
        from datetime import date
        self.ctx.db.x("INSERT INTO app_usage(day,seconds) VALUES(?,?) ON CONFLICT(day) DO UPDATE SET seconds=seconds+excluded.seconds",
                      (date.today().isoformat(), dt))
