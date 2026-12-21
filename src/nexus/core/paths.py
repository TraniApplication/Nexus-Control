"""Caminhos da aplicação (dados do usuário e recursos empacotados)."""
import os
import sys
from pathlib import Path

APP_NAME = "NexusControl"
APP_TITLE = "NEXUS CONTROL"
APP_VERSION = "1.0.0"
IS_WIN = sys.platform == "win32"


def data_dir() -> Path:
    override = os.environ.get("NEXUS_DATA_DIR")
    if override:
        root = Path(override)
    else:
        base = os.environ.get("APPDATA") if IS_WIN else None
        root = (Path(base) if base else Path.home() / ".local" / "share") / APP_NAME
    root.mkdir(parents=True, exist_ok=True)
    return root


def resource_path(rel: str) -> Path:
    # Em build PyInstaller os recursos ficam em sys._MEIPASS
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[3]))
    return base / rel
