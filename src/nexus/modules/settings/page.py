import sys

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QCheckBox, QColorDialog, QComboBox, QPushButton, QVBoxLayout, QWidget, QHBoxLayout

from ...core import autostart
from ...core.paths import APP_TITLE, APP_VERSION, IS_WIN, data_dir
from ...core.theme import PALETTES
from ...core.winutil import app_command, is_admin, open_target, run_as_admin
from ...ui.dialogs import confirm
from ...ui.widgets import Card, label, page_header, scroll


class SettingsPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx, s = ctx, ctx.settings
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 20)
        outer.addWidget(page_header("Configurações", "Tudo é salvo automaticamente."))
        body = QWidget()
        v = QVBoxLayout(body)
        v.setSpacing(16)

        c = Card("Aparência")
        self.theme = QComboBox()
        self.theme.addItems(list(PALETTES))
        self.theme.setCurrentText(s.get("theme"))
        row = QHBoxLayout()
        row.addWidget(label("Tema"))
        row.addWidget(self.theme)
        pick, reset = QPushButton("Cor de destaque…"), QPushButton("Restaurar cor do tema")
        row.addWidget(pick)
        row.addWidget(reset)
        row.addStretch(1)
        c.body.addLayout(row)
        cust = QPushButton("Personalizar dashboard (widgets e ordem)…")
        cust.clicked.connect(lambda: ctx.open_customize())
        c.body.addWidget(cust, 0)
        v.addWidget(c)

        c = Card("Comportamento")
        self.chk = {}
        for key, text in (("start_with_windows", "Iniciar o NEXUS CONTROL com o Windows"),
                          ("start_minimized", "Iniciar minimizado na bandeja"),
                          ("minimize_to_tray", "Minimizar para a bandeja do sistema"),
                          ("close_to_tray", "Manter em execução na bandeja ao fechar a janela")):
            cb = QCheckBox(text)
            cb.setChecked(autostart.is_enabled() if key == "start_with_windows" else s.get(key))
            cb.toggled.connect(lambda on, k=key: self.toggled(k, on))
            self.chk[key] = cb
            c.body.addWidget(cb)
        self.refresh = QComboBox()
        for ms, t in ((500, "0,5 s (mais fluido)"), (1000, "1 s (recomendado)"), (2000, "2 s"), (5000, "5 s (menor consumo)")):
            self.refresh.addItem(t, ms)
        self.refresh.setCurrentIndex(max(0, self.refresh.findData(s.get("refresh_ms"))))
        r2 = QHBoxLayout()
        r2.addWidget(label("Atualização dos dados"))
        r2.addWidget(self.refresh)
        r2.addStretch(1)
        c.body.addLayout(r2)
        v.addWidget(c)

        c = Card("Sistema e dados")
        c.body.addWidget(label(f"Privilégios: {'administrador' if is_admin() else 'usuário padrão'}. "
                               "Algumas funções (temperaturas, itens de inicialização de todos os usuários) exigem administrador.", wrap=True))
        r3 = QHBoxLayout()
        b_data = QPushButton("Abrir pasta de dados")
        b_data.clicked.connect(lambda: open_target(str(data_dir())))
        r3.addWidget(b_data)
        if IS_WIN and not is_admin():
            b_adm = QPushButton("Reiniciar como administrador")
            b_adm.clicked.connect(self.restart_admin)
            r3.addWidget(b_adm)
        r3.addStretch(1)
        c.body.addLayout(r3)
        c.body.addWidget(label(f"{APP_TITLE} {APP_VERSION} · dados em {data_dir()}", "Muted", True))
        v.addWidget(c)
        v.addStretch(1)
        outer.addWidget(scroll(body), 1)

        self.theme.currentTextChanged.connect(self.on_theme)
        pick.clicked.connect(self.on_pick)
        reset.clicked.connect(self.on_reset)
        self.refresh.currentIndexChanged.connect(lambda: self.on_refresh())

    def on_theme(self, name):
        self.ctx.settings.set("theme", name)
        self.ctx.apply_theme()

    def on_pick(self):
        cur = QColor(self.ctx.settings.get("accent") or PALETTES[self.theme.currentText()]["accent"])
        col = QColorDialog.getColor(cur, self, "Cor de destaque")
        if col.isValid():
            self.ctx.settings.set("accent", col.name())
            self.ctx.apply_theme()

    def on_reset(self):
        self.ctx.settings.set("accent", None)
        self.ctx.apply_theme()

    def on_refresh(self):
        ms = self.refresh.currentData()
        self.ctx.settings.set("refresh_ms", ms)
        self.ctx.sampler.set_interval(ms)

    def toggled(self, key, on):
        if key == "start_with_windows":
            try:
                autostart.set_enabled(on)
                self.ctx.settings.set(key, on)
                self.ctx.toast("Início com o Windows " + ("ativado." if on else "desativado."), "ok")
            except Exception as e:  # noqa: BLE001
                self.chk[key].blockSignals(True)
                self.chk[key].setChecked(not on)
                self.chk[key].blockSignals(False)
                self.ctx.toast(f"Não foi possível alterar: {e}", "erro")
        else:
            self.ctx.settings.set(key, on)

    def restart_admin(self):
        if confirm(self, "Reiniciar como administrador", "Fechar e reabrir o NEXUS CONTROL com privilégios de administrador?"):
            exe = sys.executable
            params = "" if getattr(sys, "frozen", False) else f'"{app_command().split(chr(34))[3]}"'
            if run_as_admin(exe, params):
                from PySide6.QtWidgets import QApplication
                QApplication.quit()
