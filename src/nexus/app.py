import logging
import sys
from logging.handlers import RotatingFileHandler

from PySide6.QtCore import QLockFile
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QMessageBox

from .core import notify
from .core.config import Settings
from .core.context import Context
from .core.db import Database
from .core.paths import APP_NAME, APP_TITLE, IS_WIN, data_dir
from .core.sampler import Sampler
from .modules.hardware.sensors import SensorReader
from .modules.shortcuts.hotkeys import HotkeyManager
from .modules.shortcuts.store import ShortcutStore


def setup_logging():
    logs = data_dir() / "logs"
    logs.mkdir(exist_ok=True)
    h = RotatingFileHandler(logs / "nexus.log", maxBytes=500_000, backupCount=2, encoding="utf-8")
    logging.basicConfig(level=logging.INFO, handlers=[h], format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    def hook(t, v, tb):
        logging.getLogger("nexus").critical("Erro não tratado", exc_info=(t, v, tb))
    sys.excepthook = hook


def build_context():
    ctx = Context()
    ctx.settings = Settings()
    ctx.db = Database()
    ctx.sampler = Sampler()
    ctx.sensors = SensorReader()
    ctx.sensors.start()
    ctx.shortcuts = ShortcutStore(ctx.db)
    return ctx


def run(argv=None):
    argv = list(sys.argv if argv is None else argv)
    setup_logging()
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)
    if IS_WIN:
        app.setFont(QFont("Segoe UI", 10))
    lock = QLockFile(str(data_dir() / "app.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(200):
        QMessageBox.information(None, APP_TITLE, "O NEXUS CONTROL já está em execução (verifique a bandeja do sistema).")
        return 0

    from .ui.main_window import MainWindow  # import tardio: precisa do QApplication
    ctx = build_context()
    win = MainWindow(ctx)
    notify.set_handler(win.notify)
    ctx.hotkeys = HotkeyManager(ctx.shortcuts, lambda sid: ctx.shortcuts.launch_safe(sid, ctx.toast))
    app.installNativeEventFilter(ctx.hotkeys)
    fails = ctx.hotkeys.reload()
    ctx.sampler.start(ctx.settings.get("refresh_ms"))
    if "--minimized" in argv or ctx.settings.get("start_minimized"):
        if win.tray:
            win.hide()
        else:
            win.showMinimized()
    else:
        win.show()
    if fails:
        ctx.toast("Teclas de atalho não registradas: " + "; ".join(fails), "erro")
    code = app.exec()
    lock.unlock()
    return code
