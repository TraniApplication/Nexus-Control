"""Coleta periódica de métricas reais (psutil) e informações estáticas do sistema."""
import platform
import threading
import time
from collections import deque

import psutil
from PySide6.QtCore import QObject, QTimer, Signal

from .paths import IS_WIN
from .winutil import as_list, ps_json

HIST = 90


def get_os_name() -> str:
    if IS_WIN:
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as k:
                prod = winreg.QueryValueEx(k, "ProductName")[0]
                build = int(winreg.QueryValueEx(k, "CurrentBuildNumber")[0])
                try:
                    disp = winreg.QueryValueEx(k, "DisplayVersion")[0]
                except OSError:
                    disp = ""
            if build >= 22000:
                prod = prod.replace("Windows 10", "Windows 11")
            return f"{prod} {disp} (build {build})".replace("  ", " ")
        except Exception:
            pass
    return platform.platform()


def get_cpu_name() -> str:
    if IS_WIN:
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
        except Exception:
            pass
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except Exception:
        pass
    return platform.processor() or "Indisponível"


class StaticInfo:
    def __init__(self):
        self.os_name = get_os_name()
        self.cpu_name = get_cpu_name()
        self.cores = psutil.cpu_count(logical=False) or psutil.cpu_count()
        self.threads = psutil.cpu_count(logical=True)
        self.gpus = None  # None = detectando
        threading.Thread(target=self._gpu, daemon=True).start()

    def _gpu(self):
        names = ps_json("@(Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name) "
                        "| ConvertTo-Json -Compress")
        self.gpus = [str(n) for n in as_list(names)]

    @property
    def gpu_text(self) -> str:
        if self.gpus is None:
            return "Detectando…"
        return ", ".join(self.gpus) if self.gpus else "Não disponível"


class Sampler(QObject):
    updated = Signal(dict)

    def __init__(self):
        super().__init__()
        self.info = StaticInfo()
        self.hist = {k: deque([0.0] * HIST, maxlen=HIST) for k in ("cpu", "ram", "down", "up")}
        self.data = {}
        psutil.cpu_percent(None)
        self._net = psutil.net_io_counters()
        self._t = time.monotonic()
        self._drives = []
        self._tick = 0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.sample)

    def start(self, ms: int):
        self.timer.start(ms)
        self.sample()

    def set_interval(self, ms: int):
        self.timer.setInterval(ms)

    @staticmethod
    def _read_drives():
        out = []
        for p in psutil.disk_partitions(all=False):
            if "cdrom" in p.opts or not p.fstype:
                continue
            try:
                u = psutil.disk_usage(p.mountpoint)
                out.append({"mount": p.mountpoint, "total": u.total, "used": u.used, "free": u.free, "percent": u.percent})
            except OSError:
                continue
        return out

    def sample(self):
        now = time.monotonic()
        cpu = psutil.cpu_percent(None)
        vm = psutil.virtual_memory()
        net = psutil.net_io_counters()
        dt = max(now - self._t, 1e-3)
        down = max(0.0, (net.bytes_recv - self._net.bytes_recv) / dt)
        up = max(0.0, (net.bytes_sent - self._net.bytes_sent) / dt)
        self._net, self._t = net, now
        if self._tick % 10 == 0:
            self._drives = self._read_drives()
        self._tick += 1
        try:
            freq = psutil.cpu_freq()
            freq = freq.current if freq else None
        except Exception:
            freq = None
        for k, v in (("cpu", cpu), ("ram", vm.percent), ("down", down), ("up", up)):
            self.hist[k].append(v)
        self.data = dict(
            cpu=cpu, freq=freq, ram_total=vm.total, ram_used=vm.total - vm.available, ram_avail=vm.available,
            ram_percent=vm.percent, down=down, up=up, drives=self._drives,
            uptime=time.time() - psutil.boot_time(),
        )
        self.updated.emit(self.data)
