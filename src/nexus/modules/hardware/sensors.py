"""Leitura de sensores reais. Nada é inventado: sem fonte => None => "Sensor indisponível".

Fontes (nesta ordem):
  * LibreHardwareMonitor / OpenHardwareMonitor via WMI (se o programa estiver em execução)
  * nvidia-smi (GPUs NVIDIA: uso, VRAM, temperatura)
  * Contadores WMI de GPU do Windows (uso e VRAM de qualquer GPU)
  * Get-StorageReliabilityCounter (temperatura de discos; pode exigir administrador)
  * Zonas térmicas ACPI (listadas à parte; nem sempre representam a CPU)
"""
import shutil
import subprocess
import threading

from ...core.paths import IS_WIN
from ...core.winutil import CREATE_NO_WINDOW, as_list, ps_json

UNAVAILABLE = "Sensor indisponível"

PS_SCRIPT = r"""
$ErrorActionPreference='SilentlyContinue'
$r=@{}
foreach($ns in 'root/LibreHardwareMonitor','root/OpenHardwareMonitor'){
  $s=Get-CimInstance -Namespace $ns -ClassName Sensor | Where-Object {$_.SensorType -eq 'Temperature'} | Select-Object Name,Value,Identifier
  if($s){$r.lhm=@($s);break}
}
$r.disks=@(Get-PhysicalDisk | ForEach-Object { $c=$_ | Get-StorageReliabilityCounter; [pscustomobject]@{Name=$_.FriendlyName;Temp=$c.Temperature} })
$r.acpi=@(Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature | ForEach-Object {[pscustomobject]@{Name=$_.InstanceName;Temp=($_.CurrentTemperature/10)-273.15}})
$g=Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine | Where-Object {$_.Name -like '*engtype_3D*'} | Measure-Object UtilizationPercentage -Sum
$m=Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUAdapterMemory | Measure-Object DedicatedUsage -Sum
$r.gpuutil=$g.Sum; $r.gpumem=$m.Sum
$r | ConvertTo-Json -Depth 4 -Compress
"""


def _num(s):
    try:
        return float(str(s).strip())
    except (ValueError, TypeError):
        return None


def parse_nvidia(text: str):
    gpus = []
    for line in text.strip().splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 5:
            continue
        gpus.append(dict(name=parts[0], util=_num(parts[1]), mem_used=_num(parts[2]) and _num(parts[2]) * 1024 ** 2,
                         mem_total=_num(parts[3]) and _num(parts[3]) * 1024 ** 2, temp=_num(parts[4]), source="nvidia-smi"))
    return gpus


def read_nvidia():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return []
    try:
        cp = subprocess.run(
            [exe, "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=8, creationflags=CREATE_NO_WINDOW if IS_WIN else 0)
        return parse_nvidia(cp.stdout) if cp.returncode == 0 else []
    except Exception:
        return []


def parse_lhm(sensors):
    cpu, gpu, disks = [], [], []
    for s in as_list(sensors):
        ident, val, name = str(s.get("Identifier", "")).lower(), _num(s.get("Value")), s.get("Name", "")
        if val is None or val <= 0:
            continue
        if ident.startswith(("/intelcpu", "/amdcpu", "/cpu")):
            cpu.append((name, val))
        elif ident.startswith("/gpu"):
            gpu.append((name, val))
        elif ident.startswith(("/nvme", "/hdd", "/ssd")):
            disks.append((name, val))
    cpu_temp = None
    if cpu:
        pref = [v for n, v in cpu if "package" in n.lower() or "tdie" in n.lower() or "tctl" in n.lower()]
        cpu_temp = pref[0] if pref else max(v for _, v in cpu)
    return cpu_temp, (max(v for _, v in gpu) if gpu else None), disks


class SensorReader(threading.Thread):
    """Thread que só consulta os sensores enquanto a tela de hardware está visível."""

    def __init__(self):
        super().__init__(daemon=True)
        self.active = threading.Event()
        self._stop = threading.Event()
        self.snapshot = None

    def stop(self):
        self._stop.set()
        self.active.set()

    def run(self):
        while not self._stop.is_set():
            if self.active.wait(1.0) and not self._stop.is_set():
                try:
                    self.snapshot = self.read_all()
                except Exception:
                    pass
                self._stop.wait(5)

    def read_all(self):
        res = dict(cpu_temp=None, gpus=[], disks=[], others=[], sources=[])
        if not IS_WIN:
            return res
        raw = ps_json(PS_SCRIPT, timeout=25) or {}
        gpus = read_nvidia()
        if raw.get("lhm"):
            res["sources"].append("LibreHardwareMonitor/OpenHardwareMonitor")
            cpu_t, gpu_t, lhm_disks = parse_lhm(raw["lhm"])
            res["cpu_temp"] = cpu_t
            res["disks"] += [(n, v) for n, v in lhm_disks]
            if gpu_t is not None:
                if gpus and gpus[0]["temp"] is None:
                    gpus[0]["temp"] = gpu_t
                elif not gpus:
                    gpus = [dict(name=None, util=None, mem_used=None, mem_total=None, temp=gpu_t, source="LHM")]
        if gpus:
            res["sources"].append("nvidia-smi")
        elif raw.get("gpuutil") is not None or raw.get("gpumem"):
            util = raw.get("gpuutil")
            gpus = [dict(name=None, util=min(100.0, float(util)) if util is not None else None,
                         mem_used=float(raw["gpumem"]) if raw.get("gpumem") else None, mem_total=None,
                         temp=None, source="contadores do Windows")]
            res["sources"].append("contadores de GPU do Windows")
        res["gpus"] = gpus
        have = {n for n, _ in res["disks"]}
        for d in as_list(raw.get("disks")):
            t = _num(d.get("Temp"))
            if t and t > 0 and d.get("Name") not in have:
                res["disks"].append((d.get("Name"), t))
        for z in as_list(raw.get("acpi")):
            t = _num(z.get("Temp"))
            if t is not None and -20 < t < 130:
                res["others"].append((z.get("Name", "ACPI"), t))
        return res
