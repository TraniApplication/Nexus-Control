"""Programas de inicialização do Windows (Registro + pastas Inicializar).

Habilitar/desabilitar usa o mesmo mecanismo do Gerenciador de Tarefas (chaves StartupApproved),
portanto NADA é excluído: a entrada original permanece intacta.
"""
import os
import re
import time
from dataclasses import dataclass

from ...core.paths import IS_WIN

RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
APPROVED = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved"
REG_SOURCES = [
    ("HKCU", RUN, "Registro · Usuário atual", "Run"),
    ("HKLM", RUN, "Registro · Todos os usuários", "Run"),
    ("HKLM", r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Run", "Registro · Todos (32 bits)", "Run32"),
]


@dataclass
class StartupItem:
    name: str
    command: str
    exe: str
    source: str
    hive: str
    approved: str   # subchave de StartupApproved
    enabled: bool
    file: str = ""  # caminho do arquivo (pastas Inicializar)


def extract_exe(cmd: str) -> str:
    cmd = os.path.expandvars(cmd.strip())
    if cmd.startswith('"'):
        end = cmd.find('"', 1)
        return cmd[1:end] if end > 0 else cmd[1:]
    m = re.match(r"(.+?\.(?:exe|bat|cmd|com|lnk|msc))(\s|$)", cmd, re.I)
    return m.group(1) if m else cmd.split(" ")[0]


def _hive(name):
    import winreg
    return winreg.HKEY_CURRENT_USER if name == "HKCU" else winreg.HKEY_LOCAL_MACHINE


def _is_enabled(hive, sub, name) -> bool:
    import winreg
    try:
        with winreg.OpenKey(_hive(hive), f"{APPROVED}\\{sub}") as k:
            data, _ = winreg.QueryValueEx(k, name)
            return not (data and data[0] & 1)   # bit 0 ligado (3, 7...) = desabilitado
    except OSError:
        return True


def folders():
    out = []
    ad, pd = os.environ.get("APPDATA"), os.environ.get("PROGRAMDATA")
    if ad:
        out.append(("HKCU", os.path.join(ad, r"Microsoft\Windows\Start Menu\Programs\Startup"), "Pasta Inicializar · Usuário"))
    if pd:
        out.append(("HKLM", os.path.join(pd, r"Microsoft\Windows\Start Menu\Programs\StartUp"), "Pasta Inicializar · Todos"))
    return out


def list_items():
    if not IS_WIN:
        return []
    import winreg
    items = []
    for hive, sub, label, appr in REG_SOURCES:
        try:
            with winreg.OpenKey(_hive(hive), sub) as k:
                i = 0
                while True:
                    try:
                        name, val, _ = winreg.EnumValue(k, i)
                    except OSError:
                        break
                    i += 1
                    if isinstance(val, str):
                        items.append(StartupItem(name, val, extract_exe(val), label, hive, appr,
                                                 _is_enabled(hive, appr, name)))
        except OSError:
            continue
    for hive, path, label in folders():
        if os.path.isdir(path):
            for f in sorted(os.listdir(path)):
                if f.lower() == "desktop.ini":
                    continue
                full = os.path.join(path, f)
                items.append(StartupItem(f, full, full, label, hive, "StartupFolder", _is_enabled(hive, "StartupFolder", f), full))
    return items


def set_enabled(item: StartupItem, enabled: bool):
    import winreg
    data = b"\x02" + bytes(11) if enabled else b"\x03\x00\x00\x00" + int((time.time() + 11644473600) * 1e7).to_bytes(8, "little")
    try:
        with winreg.CreateKeyEx(_hive(item.hive), f"{APPROVED}\\{item.approved}", 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, item.name, 0, winreg.REG_BINARY, data)
    except PermissionError as e:
        raise PermissionError("Esta entrada é de todos os usuários e exige executar o NEXUS CONTROL como administrador.") from e
    item.enabled = enabled
