from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
                               QFormLayout, QHBoxLayout, QHeaderView, QKeySequenceEdit, QLineEdit, QPushButton,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ...ui.dialogs import confirm
from ...ui.widgets import FlowGrid, Card, label, page_header
from .hotkeys import parse
from .store import KINDS


class ShortcutDialog(QDialog):
    def __init__(self, parent, row=None):
        super().__init__(parent)
        self.setWindowTitle("Editar atalho" if row else "Novo atalho")
        self.setMinimumWidth(480)
        f = QFormLayout(self)
        self.name = QLineEdit(row["name"] if row else "")
        self.kind = QComboBox()
        self.kind.addItems(KINDS)
        self.target = QLineEdit(row["target"] if row else "")
        self.args = QLineEdit(row["args"] if row else "")
        self.args.setPlaceholderText("Opcional (somente programas)")
        self.browse = QPushButton("Procurar…")
        self.hotkey = QKeySequenceEdit()
        self.fav = QCheckBox("Mostrar nos favoritos")
        if row:
            self.kind.setCurrentText(row["kind"])
            self.hotkey.setKeySequence(QKeySequence(row["hotkey"] or ""))
            self.fav.setChecked(bool(row["favorite"]))
        t = QHBoxLayout()
        t.addWidget(self.target, 1)
        t.addWidget(self.browse)
        clear = QPushButton("Limpar")
        clear.clicked.connect(self.hotkey.clear)
        hk = QHBoxLayout()
        hk.addWidget(self.hotkey, 1)
        hk.addWidget(clear)
        f.addRow("Nome", self.name)
        f.addRow("Tipo", self.kind)
        f.addRow("Destino", t)
        f.addRow("Argumentos", self.args)
        f.addRow("Tecla de atalho global", hk)
        f.addRow("", self.fav)
        f.addRow("", label("Dica: use Ctrl, Alt ou Win na combinação (ex.: Ctrl+Alt+N).", "Muted", True))
        bb = QDialogButtonBox()
        ok = bb.addButton("Salvar", QDialogButtonBox.AcceptRole)
        ok.setObjectName("Primary")
        bb.addButton("Cancelar", QDialogButtonBox.RejectRole)
        bb.accepted.connect(self._accept)
        bb.rejected.connect(self.reject)
        f.addRow(bb)
        self.browse.clicked.connect(self._browse)
        self.kind.currentTextChanged.connect(self._kind)
        self._kind(self.kind.currentText())

    def _kind(self, k):
        self.browse.setVisible(k != "Site")
        self.args.setEnabled(k == "Programa")

    def _browse(self):
        if self.kind.currentText() == "Pasta":
            p = QFileDialog.getExistingDirectory(self, "Escolher pasta")
        else:
            p, _ = QFileDialog.getOpenFileName(self, "Escolher programa", "", "Programas (*.exe *.bat *.cmd *.lnk);;Todos (*.*)")
        if p:
            self.target.setText(p)
            if not self.name.text():
                self.name.setText(p.replace("\\", "/").rstrip("/").split("/")[-1])

    def hotkey_text(self):
        return self.hotkey.keySequence().toString(QKeySequence.PortableText)

    def _accept(self):
        from .store import normalize
        err = None
        if not self.name.text().strip():
            err = "Informe um nome."
        elif not self.target.text().strip():
            err = "Informe o destino."
        elif self.hotkey_text():
            try:
                parse(self.hotkey_text())
            except ValueError as e:
                err = str(e)
        if err:
            from ...ui.dialogs import error
            error(self, "Dados inválidos", err)
            return
        self.accept()

    def values(self):
        return (self.name.text(), self.kind.currentText(), self.target.text(), self.args.text(),
                self.hotkey_text(), self.fav.isChecked())


class ShortcutsPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx, self.rows = ctx, []
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 20)
        v.setSpacing(14)
        v.addWidget(page_header("Gerenciador de atalhos", "Programas, pastas e sites com teclas de atalho globais."))
        self.fav_card = Card("Favoritos · acesso rápido")
        self.fav_grid = FlowGrid(180)
        self.fav_card.body.addWidget(self.fav_grid)
        self.fav_empty = label("Marque atalhos como favoritos para vê-los aqui.", "Muted")
        self.fav_card.body.addWidget(self.fav_empty)
        v.addWidget(self.fav_card)
        bar = QHBoxLayout()
        self.btns = {}
        for key, text in (("new", "Novo atalho"), ("run", "Executar"), ("edit", "Editar"), ("fav", "Favoritar/Desfavoritar"), ("del", "Excluir")):
            b = QPushButton(text)
            self.btns[key] = b
            bar.addWidget(b)
        self.btns["new"].setObjectName("Primary")
        self.btns["del"].setObjectName("Danger")
        bar.addStretch(1)
        v.addLayout(bar)
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Nome", "Tipo", "Destino", "Tecla", "★", "Usos"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().hide()
        h = self.table.horizontalHeader()
        h.setSectionResizeMode(2, QHeaderView.Stretch)
        for c in (0, 1, 3, 4, 5):
            h.setSectionResizeMode(c, QHeaderView.ResizeToContents)
        v.addWidget(self.table, 1)
        self.fav_buttons = []
        self.btns["new"].clicked.connect(self.new)
        self.btns["edit"].clicked.connect(self.edit)
        self.btns["del"].clicked.connect(self.delete)
        self.btns["run"].clicked.connect(self.run)
        self.btns["fav"].clicked.connect(self.toggle_fav)
        self.table.doubleClicked.connect(lambda: self.run())
        self.refresh()

    def showEvent(self, e):
        super().showEvent(e)
        self.refresh()

    def refresh(self):
        self.rows = self.ctx.shortcuts.all()
        self.table.setRowCount(len(self.rows))
        for r, row in enumerate(self.rows):
            vals = [row["name"], row["kind"], row["target"], row["hotkey"] or "—", "★" if row["favorite"] else "", str(row["launches"])]
            for c, t in enumerate(vals):
                self.table.setItem(r, c, QTableWidgetItem(t))
        for b in self.fav_buttons:
            b.deleteLater()
        favs = self.ctx.shortcuts.favorites()
        self.fav_buttons = []
        for f in favs:
            b = QPushButton(f["name"])
            b.setObjectName("Fav")
            b.setParent(self.fav_grid)
            b.clicked.connect(lambda _=False, sid=f["id"]: self.run_id(sid))
            self.fav_buttons.append(b)
        self.fav_grid.set_items(self.fav_buttons)
        self.fav_grid.setVisible(bool(favs))
        self.fav_empty.setVisible(not favs)

    def _sel(self):
        r = self.table.currentRow()
        return self.rows[r] if 0 <= r < len(self.rows) else None

    def _need(self):
        s = self._sel()
        if not s:
            self.ctx.toast("Selecione um atalho na lista.", "info")
        return s

    def _reload_hotkeys(self):
        fails = self.ctx.hotkeys.reload()
        if fails:
            self.ctx.toast("Teclas não registradas: " + "; ".join(fails), "erro")

    def new(self):
        d = ShortcutDialog(self)
        if d.exec():
            self.ctx.shortcuts.add(*d.values())
            self.refresh()
            self._reload_hotkeys()
            self.ctx.toast("Atalho criado.", "ok")

    def edit(self):
        s = self._need()
        if s:
            d = ShortcutDialog(self, s)
            if d.exec():
                self.ctx.shortcuts.update(s["id"], *d.values())
                self.refresh()
                self._reload_hotkeys()
                self.ctx.toast("Atalho atualizado.", "ok")

    def delete(self):
        s = self._need()
        if s and confirm(self, "Excluir atalho", f"Excluir o atalho “{s['name']}”?",
                         "Somente o atalho do painel é removido; o programa/pasta/site não é afetado.", danger=True):
            self.ctx.shortcuts.delete(s["id"])
            self.refresh()
            self._reload_hotkeys()
            self.ctx.toast("Atalho excluído.", "ok")

    def toggle_fav(self):
        s = self._need()
        if s:
            self.ctx.shortcuts.set_favorite(s["id"], not s["favorite"])
            self.refresh()

    def run(self):
        s = self._need()
        if s:
            self.run_id(s["id"])

    def run_id(self, sid):
        self.ctx.shortcuts.launch_safe(sid, self.ctx.toast)
        self.refresh()
