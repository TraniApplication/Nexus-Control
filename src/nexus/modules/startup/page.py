from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QHBoxLayout, QHeaderView, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from ...core.paths import IS_WIN
from ...core.winutil import is_admin, reveal
from ...ui.dialogs import confirm
from ...ui.widgets import label, page_header
from . import manager


class StartupPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx, self.items = ctx, []
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 20)
        v.setSpacing(14)
        v.addWidget(page_header("Gerenciador de inicialização",
                                "Programas que iniciam com o Windows. Desativar não exclui nada: a entrada original é preservada."))
        bar = QHBoxLayout()
        self.b_refresh = QPushButton("Atualizar")
        self.b_on, self.b_off = QPushButton("Habilitar"), QPushButton("Desabilitar")
        self.b_open = QPushButton("Abrir local do arquivo")
        self.b_on.setObjectName("Primary")
        for b in (self.b_refresh, self.b_on, self.b_off, self.b_open):
            bar.addWidget(b)
        bar.addStretch(1)
        v.addLayout(bar)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Programa", "Caminho do executável", "Origem", "Estado"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().hide()
        h = self.table.horizontalHeader()
        h.setSectionResizeMode(1, QHeaderView.Stretch)
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        v.addWidget(self.table, 1)
        self.note = label("", "Muted", True)
        v.addWidget(self.note)
        self.b_refresh.clicked.connect(self.refresh)
        self.b_on.clicked.connect(lambda: self.toggle(True))
        self.b_off.clicked.connect(lambda: self.toggle(False))
        self.b_open.clicked.connect(self.open_loc)

    def showEvent(self, e):
        super().showEvent(e)
        self.refresh()

    def refresh(self):
        if not IS_WIN:
            self.note.setText("Este recurso funciona apenas no Windows.")
            return
        self.items = manager.list_items()
        self.table.setRowCount(len(self.items))
        for r, it in enumerate(self.items):
            vals = [it.name, it.exe, it.source, "Habilitado" if it.enabled else "Desabilitado"]
            for c, t in enumerate(vals):
                cell = QTableWidgetItem(t)
                cell.setToolTip(it.command)
                if c == 3:
                    cell.setForeground(Qt.green if it.enabled else Qt.gray)
                self.table.setItem(r, c, cell)
        self.note.setText("" if is_admin() else
                          "Itens de “Todos os usuários” exigem executar o NEXUS CONTROL como administrador para serem alterados.")

    def _sel(self):
        r = self.table.currentRow()
        return self.items[r] if 0 <= r < len(self.items) else None

    def toggle(self, enable):
        it = self._sel()
        if not it:
            self.ctx.toast("Selecione um programa na lista.", "info")
            return
        if it.enabled == enable:
            self.ctx.toast("O programa já está nesse estado.", "info")
            return
        verb = "habilitar" if enable else "desabilitar"
        if not confirm(self, "Confirmar alteração", f"Deseja {verb} a inicialização de “{it.name}”?",
                       "Nenhum arquivo ou entrada será excluído."):
            return
        try:
            manager.set_enabled(it, enable)
            self.ctx.toast(f"“{it.name}” {'habilitado' if enable else 'desabilitado'}.", "ok")
        except Exception as e:  # noqa: BLE001
            self.ctx.toast(str(e), "erro")
        self.refresh()

    def open_loc(self):
        it = self._sel()
        if not it:
            self.ctx.toast("Selecione um programa na lista.", "info")
            return
        reveal(it.file or it.exe)
