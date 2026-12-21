import os
import time

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QLineEdit,
                               QPushButton, QSpinBox, QTableWidget, QTableWidgetItem, QTabWidget, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QWidget)

from ...core.fmt import fmt_bytes
from ...core.winutil import reveal
from ...core.worker import Worker
from ...ui.dialogs import confirm, info
from ...ui.widgets import label, page_header
from . import engine


def _table(headers, stretch):
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.verticalHeader().hide()
    h = t.horizontalHeader()
    for c in range(len(headers)):
        h.setSectionResizeMode(c, QHeaderView.Stretch if c == stretch else QHeaderView.ResizeToContents)
    return t


class FolderBar(QWidget):
    def __init__(self, ctx, default=""):
        super().__init__()
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        self.edit = QLineEdit(default)
        self.edit.setPlaceholderText("Selecione uma pasta…")
        b = QPushButton("Escolher pasta…")
        b.clicked.connect(self.pick)
        h.addWidget(self.edit, 1)
        h.addWidget(b)

    def pick(self):
        p = QFileDialog.getExistingDirectory(self, "Escolher pasta", self.edit.text() or os.path.expanduser("~"))
        if p:
            self.edit.setText(p)

    def path(self):
        p = self.edit.text().strip()
        return p if os.path.isdir(p) else None


class OrganizeTab(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx, self.plan = ctx, []
        v = QVBoxLayout(self)
        v.setSpacing(10)
        self.folder = FolderBar(ctx, os.path.join(os.path.expanduser("~"), "Downloads"))
        v.addWidget(self.folder)
        row = QHBoxLayout()
        self.mode = QComboBox()
        self.mode.addItem("Por categoria (Imagens, Vídeos, Documentos…)", "categoria")
        self.mode.addItem("Por extensão (PDF, JPG, ZIP…)", "extensao")
        self.b_prev = QPushButton("Gerar prévia")
        self.b_apply = QPushButton("Aplicar organização")
        self.b_apply.setObjectName("Primary")
        self.b_apply.setEnabled(False)
        self.b_undo = QPushButton("Desfazer última operação")
        for w in (self.mode, self.b_prev, self.b_apply, self.b_undo):
            row.addWidget(w)
        row.addStretch(1)
        v.addLayout(row)
        self.table = _table(["Arquivo", "Pasta de destino", "Tamanho"], 0)
        v.addWidget(self.table, 1)
        self.status = label("Escolha uma pasta e gere a prévia. Nada é movido antes da sua confirmação.", "Muted", True)
        v.addWidget(self.status)
        self.b_prev.clicked.connect(self.preview)
        self.b_apply.clicked.connect(self.apply)
        self.b_undo.clicked.connect(self.undo)

    def preview(self):
        root = self.folder.path()
        if not root:
            self.ctx.toast("Selecione uma pasta válida.", "erro")
            return
        try:
            self.plan = engine.build_plan(root, self.mode.currentData())
        except OSError as e:
            self.ctx.toast(f"Não foi possível ler a pasta: {e}", "erro")
            return
        self.table.setRowCount(len(self.plan))
        for r, m in enumerate(self.plan):
            try:
                size = fmt_bytes(os.path.getsize(m.src))
            except OSError:
                size = "?"
            for c, t in enumerate([os.path.basename(m.src), os.path.relpath(m.dst, root), size]):
                self.table.setItem(r, c, QTableWidgetItem(t))
        self.b_apply.setEnabled(bool(self.plan))
        self.status.setText(f"{len(self.plan)} arquivo(s) serão movidos." if self.plan else "Nenhum arquivo a organizar nesta pasta.")

    def apply(self):
        if not self.plan:
            return
        if not confirm(self, "Aplicar organização", f"Mover {len(self.plan)} arquivo(s) conforme a prévia?",
                       "Nenhum arquivo será excluído e você poderá desfazer a operação."):
            return
        _, ok, errs = engine.apply_moves(self.ctx.db, self.plan)
        self.plan = []
        self.b_apply.setEnabled(False)
        self.table.setRowCount(0)
        self.status.setText(f"{ok} arquivo(s) movido(s)." + (f" {len(errs)} erro(s)." if errs else ""))
        self.ctx.toast(f"{ok} arquivo(s) organizado(s).", "ok" if not errs else "erro")
        if errs:
            info(self, "Alguns arquivos não foram movidos", "\n".join(errs[:15]))

    def undo(self):
        lb = engine.last_batch(self.ctx.db)
        if not lb:
            self.ctx.toast("Não há operações para desfazer.", "info")
            return
        if not confirm(self, "Desfazer", f"Devolver {lb[1]} arquivo(s) aos locais originais?"):
            return
        n, errs = engine.undo_batch(self.ctx.db, lb[0])
        self.ctx.toast(f"{n} arquivo(s) restaurado(s)." + (f" {len(errs)} aviso(s)." if errs else ""), "ok" if not errs else "erro")
        if errs:
            info(self, "Avisos ao desfazer", "\n".join(errs[:15]))


class ScanTab(QWidget):
    """Base para buscas em segundo plano (arquivos grandes / duplicados)."""

    def __init__(self, ctx):
        super().__init__()
        self.ctx, self.worker = ctx, None
        self.v = QVBoxLayout(self)
        self.v.setSpacing(10)
        self.folder = FolderBar(ctx, os.path.expanduser("~"))
        self.v.addWidget(self.folder)
        self.opts = QHBoxLayout()
        self.v.addLayout(self.opts)
        self.go = QPushButton("Buscar")
        self.go.setObjectName("Primary")
        self.stop = QPushButton("Cancelar")
        self.stop.setEnabled(False)
        self.opts.addWidget(self.go)
        self.opts.addWidget(self.stop)
        self.status = label("", "Muted", True)

    def start(self, fn):
        root = self.folder.path()
        if not root:
            self.ctx.toast("Selecione uma pasta válida.", "erro")
            return
        self.go.setEnabled(False)
        self.stop.setEnabled(True)
        self.worker = Worker(lambda cancel, prog: fn(root, cancel, prog), self)
        self.worker.progress.connect(self.status.setText)
        self.worker.done.connect(self._done)
        self.worker.failed.connect(lambda m: (self.ctx.toast(m, "erro"), self._end()))
        self.stop.clicked.connect(self.worker.cancel)
        self.status.setText("Buscando…")
        self.worker.start()

    def _end(self):
        self.go.setEnabled(True)
        self.stop.setEnabled(False)

    def _done(self, res):
        self._end()
        self.show_result(res)


class LargeTab(ScanTab):
    def __init__(self, ctx):
        super().__init__(ctx)
        self.mb = QSpinBox()
        self.mb.setRange(1, 100000)
        self.mb.setValue(100)
        self.mb.setSuffix(" MB ou mais")
        self.opts.insertWidget(0, self.mb)
        self.opts.addStretch(1)
        self.open = QPushButton("Abrir local")
        self.opts.addWidget(self.open)
        self.table = _table(["Arquivo", "Pasta", "Tamanho"], 1)
        self.v.addWidget(self.table, 1)
        self.v.addWidget(self.status)
        self.go.clicked.connect(lambda: self.start(lambda root, c, p: engine.find_large(root, self.mb.value() * 1024 ** 2, 300, c, p)))
        self.open.clicked.connect(self.reveal)
        self.paths = []

    def show_result(self, res):
        self.paths = [p for _, p in res]
        self.table.setRowCount(len(res))
        for r, (s, p) in enumerate(res):
            for c, t in enumerate([os.path.basename(p), os.path.dirname(p), fmt_bytes(s)]):
                self.table.setItem(r, c, QTableWidgetItem(t))
        self.status.setText(f"{len(res)} arquivo(s) encontrado(s)." if res else "Nenhum arquivo desse tamanho.")

    def reveal(self):
        r = self.table.currentRow()
        if 0 <= r < len(self.paths):
            reveal(self.paths[r])


class DupTab(ScanTab):
    def __init__(self, ctx):
        super().__init__(ctx)
        self.kb = QSpinBox()
        self.kb.setRange(1, 10 ** 7)
        self.kb.setValue(1)
        self.kb.setSuffix(" KB ou mais")
        self.opts.insertWidget(0, self.kb)
        self.opts.addStretch(1)
        self.open = QPushButton("Abrir local")
        self.trash = QPushButton("Enviar marcados para a Lixeira")
        self.trash.setObjectName("Danger")
        self.opts.addWidget(self.open)
        self.opts.addWidget(self.trash)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Arquivo (marque as cópias a remover)", "Tamanho"])
        self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.v.addWidget(self.tree, 1)
        self.v.addWidget(self.status)
        self.go.clicked.connect(lambda: self.start(lambda root, c, p: engine.find_duplicates(root, self.kb.value() * 1024, c, p)))
        self.open.clicked.connect(self.reveal)
        self.trash.clicked.connect(self.send_trash)

    def show_result(self, groups):
        self.tree.clear()
        waste = 0
        for i, (size, paths) in enumerate(groups, 1):
            top = QTreeWidgetItem([f"Grupo {i} · {len(paths)} cópias idênticas", fmt_bytes(size)])
            self.tree.addTopLevelItem(top)
            for p in paths:
                it = QTreeWidgetItem([p, fmt_bytes(size)])
                it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
                it.setCheckState(0, Qt.Unchecked)
                top.addChild(it)
            top.setExpanded(True)
            waste += size * (len(paths) - 1)
        self.status.setText(f"{len(groups)} grupo(s) de duplicados · espaço recuperável: {fmt_bytes(waste)}. "
                            "Nada é excluído sem a sua confirmação." if groups else "Nenhum arquivo duplicado encontrado.")

    def _checked(self):
        out = []
        for i in range(self.tree.topLevelItemCount()):
            top = self.tree.topLevelItem(i)
            kids = [top.child(j) for j in range(top.childCount())]
            marked = [k for k in kids if k.checkState(0) == Qt.Checked]
            out.append((top, kids, marked))
        return out

    def reveal(self):
        it = self.tree.currentItem()
        if it and it.parent():
            reveal(it.text(0))

    def send_trash(self):
        groups = self._checked()
        marked = [k for _, _, m in groups for k in m]
        if not marked:
            self.ctx.toast("Marque ao menos uma cópia.", "info")
            return
        for top, kids, m in groups:
            if len(m) == len(kids):
                self.ctx.toast(f"Em “{top.text(0)}” todas as cópias estão marcadas. Mantenha ao menos uma.", "erro")
                return
        if not confirm(self, "Enviar para a Lixeira", f"Enviar {len(marked)} arquivo(s) para a Lixeira do Windows?",
                       "Você poderá restaurá-los pela Lixeira.", danger=True):
            return
        try:
            from send2trash import send2trash
        except ImportError:
            self.ctx.toast("Biblioteca send2trash ausente.", "erro")
            return
        ok = 0
        for k in marked:
            try:
                send2trash(os.path.normpath(k.text(0)))
                (k.parent() or self.tree.invisibleRootItem()).removeChild(k)
                ok += 1
            except Exception as e:  # noqa: BLE001
                self.ctx.toast(f"Falha: {e}", "erro")
        self.ctx.toast(f"{ok} arquivo(s) enviado(s) para a Lixeira.", "ok")


class FilesPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 20)
        v.setSpacing(14)
        v.addWidget(page_header("Organizador de arquivos", "Prévia antes de mover, desfazer e exclusão somente com autorização."))
        tabs = QTabWidget()
        tabs.addTab(OrganizeTab(ctx), "Organizar pasta")
        tabs.addTab(LargeTab(ctx), "Arquivos grandes")
        tabs.addTab(DupTab(ctx), "Duplicados")
        v.addWidget(tabs, 1)
