"""Abre a janela completa (offscreen), navega por todas as telas e tira capturas. Execute: python tests/smoke_ui.py"""
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["NEXUS_DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PySide6.QtCore import QEventLoop, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from nexus.app import build_context  # noqa: E402
from nexus.core import notify  # noqa: E402
from nexus.modules.shortcuts.hotkeys import HotkeyManager  # noqa: E402
from nexus.ui.main_window import NAV, MainWindow  # noqa: E402

app = QApplication([])
ctx = build_context()
win = MainWindow(ctx)
notify.set_handler(win.notify)
ctx.hotkeys = HotkeyManager(ctx.shortcuts, lambda sid: None)
ctx.shortcuts.add("Exemplo", "Site", "example.com", favorite=True)
ctx.sampler.start(300)
win.show()


def wait(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


out = Path(tempfile.gettempdir()) / "nexus_shots"
out.mkdir(exist_ok=True)
wait(1200)
for i, (name, _, _) in enumerate(NAV):
    win.go(i, animate=False)
    wait(500)
    win.grab().save(str(out / f"{i}_{name}.png"))
    print("tela ok:", name)
win.resize(700, 600); wait(300); win.go(0, animate=False); wait(300)
win.grab().save(str(out / "compacto.png"))
ctx.settings.set("theme", "Grafite Roxo"); win.apply_theme(); wait(200)
ctx.settings.set("theme", "Claro"); win.apply_theme(); wait(200)
win.toast("Teste de mensagem", "ok")
win.close()
print("SMOKE OK ->", out)
