from PySide6.QtWidgets import (QDialog, QHBoxLayout, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout,
                               QWidget, QLabel, QGridLayout, QDialogButtonBox)
from PySide6.QtCore import Qt

from ...core.config import WIDGET_IDS
from ...core.fmt import fmt_bytes, fmt_rate, fmt_uptime
from ...ui.widgets import Card, FlowGrid, SmoothBar, Sparkline, label, page_header, scroll

WIDGET_NAMES = {"cpu": "Processador (CPU)", "ram": "Memória RAM", "disk": "Armazenamento",
                "net": "Rede", "info": "Informações do sistema", "fav": "Favoritos"}


class MetricCard(Card):
    def __init__(self, title, maxv=100.0, auto=False, spark_h=64):
        super().__init__(title)
        self.big = label("—", "Big")
        self.sub = label("", "Muted", True)
        self.spark = Sparkline(maxv=maxv, auto=auto, min_h=spark_h)
        self.body.addWidget(self.big)
        self.body.addWidget(self.sub)
        self.body.addWidget(self.spark, 1)


class CpuCard(MetricCard):
    def __init__(self, ctx, spark_h=64):
        super().__init__("Processador", spark_h=spark_h)
        self.ctx = ctx

    def update_data(self, d):
        i = self.ctx.sampler.info
        self.big.setText(f"{d['cpu']:.0f}%")
        self.sub.setText(f"{i.cpu_name}\n{i.cores} núcleos · {i.threads} threads"
                         + (f" · {d['freq'] / 1000:.2f} GHz" if d.get("freq") else ""))
        self.spark.set_series(self.ctx.sampler.hist["cpu"])


class RamCard(MetricCard):
    def __init__(self, ctx, spark_h=64):
        super().__init__("Memória RAM", spark_h=spark_h)
        self.ctx = ctx

    def update_data(self, d):
        self.big.setText(f"{d['ram_percent']:.0f}%")
        self.sub.setText(f"Em uso: {fmt_bytes(d['ram_used'])} de {fmt_bytes(d['ram_total'])}\n"
                         f"Disponível: {fmt_bytes(d['ram_avail'])}")
        self.spark.set_series(self.ctx.sampler.hist["ram"])


class NetCard(MetricCard):
    def __init__(self, ctx):
        super().__init__("Rede", auto=True)
        self.ctx = ctx
        self.big.setObjectName("Mid")

    def update_data(self, d):
        self.big.setText(f"↓ {fmt_rate(d['down'])}")
        self.sub.setText(f"↑ Envio: {fmt_rate(d['up'])}   (linha azul: download · verde: upload)")
        self.spark.set_series(self.ctx.sampler.hist["down"], self.ctx.sampler.hist["up"])


class DiskCard(Card):
    def __init__(self):
        super().__init__("Armazenamento")
        self.rows = {}
        self.box = QVBoxLayout()
        self.box.setSpacing(10)
        self.body.addLayout(self.box)
        self.body.addStretch(1)

    def update_data(self, d):
        mounts = [x["mount"] for x in d["drives"]]
        if mounts != list(self.rows):
            while self.box.count():
                w = self.box.takeAt(0).widget()
                if w:
                    w.deleteLater()
            self.rows = {}
            for x in d["drives"]:
                lab, bar = label("", wrap=True), SmoothBar()
                self.box.addWidget(lab)
                self.box.addWidget(bar)
                self.rows[x["mount"]] = (lab, bar)
        for x in d["drives"]:
            lab, bar = self.rows[x["mount"]]
            lab.setText(f"<b>{x['mount']}</b> &nbsp; {fmt_bytes(x['free'])} livres de {fmt_bytes(x['total'])} "
                        f"({x['percent']:.0f}% usado)")
            bar.set_percent(x["percent"])


class InfoCard(Card):
    def __init__(self, ctx):
        super().__init__("Sistema")
        self.ctx = ctx
        g = QGridLayout()
        g.setHorizontalSpacing(14)
        g.setColumnStretch(1, 1)
        self.vals = {}
        for r, (k, t) in enumerate((("os", "Sistema"), ("cpu", "Processador"), ("gpu", "Placa de vídeo"), ("up", "Atividade"))):
            g.addWidget(label(t, "Muted"), r, 0, Qt.AlignTop)
            v = label("", wrap=True)
            v.setTextInteractionFlags(Qt.TextSelectableByMouse)
            g.addWidget(v, r, 1)
            self.vals[k] = v
        self.body.addLayout(g)
        self.body.addStretch(1)

    def update_data(self, d):
        i = self.ctx.sampler.info
        self.vals["os"].setText(i.os_name)
        self.vals["cpu"].setText(i.cpu_name)
        self.vals["gpu"].setText(i.gpu_text)
        self.vals["up"].setText(fmt_uptime(d["uptime"]))


class FavCard(Card):
    def __init__(self, ctx):
        super().__init__("Favoritos")
        self.ctx = ctx
        self.grid = FlowGrid(170)
        self.empty = label("Nenhum favorito ainda. Marque atalhos como favoritos na tela “Atalhos”.", "Muted", True)
        self.body.addWidget(self.grid)
        self.body.addWidget(self.empty)
        self.buttons = []

    def refresh(self):
        for b in self.buttons:
            b.deleteLater()
        rows = self.ctx.shortcuts.favorites()
        self.buttons = []
        for r in rows[:12]:
            b = QPushButton(r["name"])
            b.setObjectName("Fav")
            b.clicked.connect(lambda _=False, sid=r["id"]: self.ctx.shortcuts.launch_safe(sid, self.ctx.toast))
            b.setParent(self.grid)
            self.buttons.append(b)
        self.grid.set_items(self.buttons)
        self.empty.setVisible(not rows)
        self.grid.setVisible(bool(rows))


class CustomizeDialog(QDialog):
    def __init__(self, parent, widgets):
        super().__init__(parent)
        self.setWindowTitle("Personalizar dashboard")
        self.setMinimumWidth(380)
        v = QVBoxLayout(self)
        v.addWidget(label("Marque os widgets visíveis e use os botões para mudar a ordem.", "Muted", True))
        self.list = QListWidget()
        for w in widgets:
            it = QListWidgetItem(WIDGET_NAMES[w["id"]])
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked if w["on"] else Qt.Unchecked)
            it.setData(Qt.UserRole, w["id"])
            self.list.addItem(it)
        self.list.setCurrentRow(0)
        h = QHBoxLayout()
        h.addWidget(self.list, 1)
        col = QVBoxLayout()
        up, dn = QPushButton("▲ Subir"), QPushButton("▼ Descer")
        up.clicked.connect(lambda: self._move(-1))
        dn.clicked.connect(lambda: self._move(1))
        col.addWidget(up)
        col.addWidget(dn)
        col.addStretch(1)
        h.addLayout(col)
        v.addLayout(h)
        bb = QDialogButtonBox()
        ok = bb.addButton("Salvar", QDialogButtonBox.AcceptRole)
        ok.setObjectName("Primary")
        bb.addButton("Cancelar", QDialogButtonBox.RejectRole)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)

    def _move(self, d):
        r = self.list.currentRow()
        n = r + d
        if 0 <= n < self.list.count():
            it = self.list.takeItem(r)
            self.list.insertItem(n, it)
            self.list.setCurrentRow(n)

    def result_widgets(self):
        return [{"id": self.list.item(i).data(Qt.UserRole), "on": self.list.item(i).checkState() == Qt.Checked}
                for i in range(self.list.count())]


class DashboardPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 20)
        v.setSpacing(16)
        head = QHBoxLayout()
        head.addWidget(page_header("Visão geral", "Seu computador em tempo real."), 1)
        b = QPushButton("Personalizar")
        b.setObjectName("Primary")
        b.clicked.connect(self.customize)
        head.addWidget(b, 0, Qt.AlignTop)
        v.addLayout(head)
        self.grid = FlowGrid(360)
        v.addWidget(scroll(self.grid), 1)
        self.cards = {"cpu": CpuCard(ctx), "ram": RamCard(ctx), "disk": DiskCard(), "net": NetCard(ctx),
                      "info": InfoCard(ctx), "fav": FavCard(ctx)}
        for c in self.cards.values():
            c.setParent(self.grid)
        ctx.sampler.updated.connect(self.on_data)
        self.apply_layout()

    def apply_layout(self):
        on = [w["id"] for w in self.ctx.settings.get("widgets") if w["on"]]
        for i in WIDGET_IDS:
            if i not in on:
                self.cards[i].hide()
        self.grid.set_items([self.cards[i] for i in on])

    def customize(self):
        dlg = CustomizeDialog(self, self.ctx.settings.get("widgets"))
        if dlg.exec():
            self.ctx.settings.set("widgets", dlg.result_widgets())
            self.apply_layout()
            self.ctx.toast("Dashboard atualizado.", "ok")

    def showEvent(self, e):
        super().showEvent(e)
        self.cards["fav"].refresh()
        if self.ctx.sampler.data:
            self.on_data(self.ctx.sampler.data)

    def on_data(self, d):
        if not self.isVisible():
            return
        for k, c in self.cards.items():
            if k != "fav" and c.isVisible():
                c.update_data(d)
