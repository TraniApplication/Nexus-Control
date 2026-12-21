from PySide6.QtCore import Qt
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ...core.fmt import fmt_bytes
from ...ui.widgets import Card, FlowGrid, label, page_header, scroll
from ..dashboard.page import CpuCard, RamCard
from .sensors import UNAVAILABLE


def _t(v):
    return f"{v:.0f} °C" if v is not None else UNAVAILABLE


class HardwarePage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 20)
        v.setSpacing(16)
        v.addWidget(page_header("Monitoramento de hardware",
                                "Dados reais do sistema. Quando um sensor não existe ou não é acessível, mostramos “Sensor indisponível”."))
        self.grid = FlowGrid(400)
        v.addWidget(scroll(self.grid), 1)
        self.cpu, self.ram = CpuCard(ctx, 110), RamCard(ctx, 110)
        self.gpu = Card("Placa de vídeo (GPU)")
        self.gpu_lbl = label("Lendo sensores…", wrap=True)
        self.gpu_lbl.setTextFormat(Qt.RichText)
        self.gpu.body.addWidget(self.gpu_lbl)
        self.gpu.body.addStretch(1)
        self.temp = Card("Temperaturas")
        self.temp_lbl = label("Lendo sensores…", wrap=True)
        self.temp_lbl.setTextFormat(Qt.RichText)
        self.temp_note = label("", "Muted", True)
        self.temp.body.addWidget(self.temp_lbl)
        self.temp.body.addWidget(self.temp_note)
        self.temp.body.addStretch(1)
        self.cpu_extra = label("", "Muted", True)
        self.cpu.body.insertWidget(3, self.cpu_extra)
        for c in (self.cpu, self.ram, self.gpu, self.temp):
            c.setParent(self.grid)
        self.grid.set_items([self.cpu, self.ram, self.gpu, self.temp])
        ctx.sampler.updated.connect(self.on_data)
        from PySide6.QtCore import QTimer
        self.sensor_timer = QTimer(self)
        self.sensor_timer.timeout.connect(self.refresh_sensors)

    def showEvent(self, e):
        super().showEvent(e)
        self.ctx.sensors.active.set()
        self.sensor_timer.start(2000)

    def hideEvent(self, e):
        super().hideEvent(e)
        self.ctx.sensors.active.clear()
        self.sensor_timer.stop()

    def on_data(self, d):
        if not self.isVisible():
            return
        self.cpu.update_data(d)
        self.ram.update_data(d)

    def refresh_sensors(self):
        s = self.ctx.sensors.snapshot
        info = self.ctx.sampler.info
        if s is None:
            return
        gl = []
        for i, g in enumerate(s["gpus"] or []):
            name = g["name"] or (info.gpus[i] if info.gpus and i < len(info.gpus) else "GPU")
            vram = UNAVAILABLE
            if g["mem_used"] is not None:
                vram = fmt_bytes(g["mem_used"]) + (f" de {fmt_bytes(g['mem_total'])}" if g["mem_total"] else "")
            util = f"{g['util']:.0f}%" if g["util"] is not None else UNAVAILABLE
            gl.append(f"<b>{name}</b><br>Utilização: {util}<br>Memória de vídeo usada: {vram}<br>"
                      f"Temperatura: {_t(g['temp'])}<br><span style='opacity:.6'>Fonte: {g['source']}</span>")
        if not gl:
            gl = [f"<b>{info.gpu_text}</b><br>Utilização: {UNAVAILABLE}<br>Memória de vídeo: {UNAVAILABLE}<br>Temperatura: {UNAVAILABLE}"]
        self.gpu_lbl.setText("<br><br>".join(gl))
        tl = [f"CPU: <b>{_t(s['cpu_temp'])}</b>",
              f"GPU: <b>{_t(s['gpus'][0]['temp']) if s['gpus'] else UNAVAILABLE}</b>"]
        if s["disks"]:
            tl += [f"Disco {n}: <b>{_t(v)}</b>" for n, v in s["disks"]]
        else:
            tl.append(f"Unidades de armazenamento: <b>{UNAVAILABLE}</b>")
        if s["others"]:
            tl.append("<br>Zonas térmicas ACPI (nem sempre representam a CPU):")
            tl += [f"&nbsp;&nbsp;{n.split(chr(92))[-1]}: {_t(v)}" for n, v in s["others"]]
        self.temp_lbl.setText("<br>".join(tl))
        notes = []
        if s["cpu_temp"] is None:
            notes.append("O Windows não expõe a temperatura da CPU nativamente. Para exibi-la, mantenha o "
                         "LibreHardwareMonitor aberto (execute-o como administrador).")
        if not s["disks"]:
            notes.append("Temperatura de discos pode exigir executar o NEXUS CONTROL como administrador.")
        self.temp_note.setText(" ".join(notes))
        fr = self.ctx.sampler.data.get("freq")
        self.cpu_extra.setText("Frequência: " + (f"{fr:.0f} MHz" if fr else UNAVAILABLE))
