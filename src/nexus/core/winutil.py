"""Utilidades específicas do Windows (com fallback seguro em outros SOs)."""
import ctypes
import json
import os
import subprocess
import sys

from .paths import IS_WIN

CREATE_NO_WINDOW = 0x08000000
CREATE_NEW_CONSOLE = 0x00000010


def is_admin() -> bool:
    if IS_WIN:
        try:
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            return False
    return hasattr(os, "geteuid") and os.geteuid() == 0


def open_target(target: str):
    if IS_WIN:
        os.startfile(target)  # noqa: S606 - abre programa/pasta/URL com o shell
    else:
        subprocess.Popen(["xdg-open", target])


def open_console(exe: str):
    subprocess.Popen([exe], creationflags=CREATE_NEW_CONSOLE if IS_WIN else 0)


def run_as_admin(exe: str, params: str = "") -> bool:
    if not IS_WIN:
        return False
    return ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, None, 1) > 32


def reveal(path: str):
    if not IS_WIN:
        return
    if os.path.exists(path):
        subprocess.Popen(f'explorer /select,"{path}"')
    else:
        parent = os.path.dirname(path)
        if parent and os.path.isdir(parent):
            os.startfile(parent)  # noqa: S606


def ps_json(script: str, timeout: int = 20):
    """Executa PowerShell e devolve o JSON impresso (ou None)."""
    if not IS_WIN:
        return None
    try:
        cp = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script],
            capture_output=True, text=True, timeout=timeout, creationflags=CREATE_NO_WINDOW,
            encoding="utf-8", errors="replace",
        )
        out = cp.stdout.strip()
        return json.loads(out) if out else None
    except Exception:
        return None


def as_list(v):
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def app_command(extra: str = "") -> str:
    """Comando que relança este aplicativo (usado no início com o Windows)."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"{" " + extra if extra else ""}'
    py = sys.executable
    if py.lower().endswith("python.exe"):
        py = py[:-10] + "pythonw.exe"
    from pathlib import Path
    script = Path(__file__).resolve().parents[2] / "main.py"
    return f'"{py}" "{script}"{" " + extra if extra else ""}'
