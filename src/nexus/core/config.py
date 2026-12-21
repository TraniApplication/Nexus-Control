"""Configurações do usuário em JSON (salvas automaticamente)."""
import copy
import json
import logging
import os

from .paths import data_dir

log = logging.getLogger("nexus.config")

WIDGET_IDS = ["cpu", "ram", "disk", "net", "info", "fav"]

DEFAULTS = {
    "theme": "Grafite Azul",
    "accent": None,
    "widgets": [{"id": i, "on": True} for i in WIDGET_IDS],
    "start_with_windows": False,
    "minimize_to_tray": True,
    "close_to_tray": True,
    "start_minimized": False,
    "refresh_ms": 1000,
    "tray_hint_shown": False,
    "geometry": None,
}


class Settings:
    def __init__(self, path=None):
        self.path = path or data_dir() / "config.json"
        self.data = copy.deepcopy(DEFAULTS)
        try:
            loaded = json.loads(self.path.read_text("utf-8"))
            for k, v in loaded.items():
                if k in DEFAULTS:
                    self.data[k] = v
        except FileNotFoundError:
            pass
        except Exception:
            log.exception("Configuração inválida; usando padrões")
        self._normalize_widgets()

    def _normalize_widgets(self):
        seen, out = set(), []
        for w in self.data["widgets"]:
            if isinstance(w, dict) and w.get("id") in WIDGET_IDS and w["id"] not in seen:
                seen.add(w["id"])
                out.append({"id": w["id"], "on": bool(w.get("on", True))})
        out += [{"id": i, "on": True} for i in WIDGET_IDS if i not in seen]
        self.data["widgets"] = out

    def get(self, key):
        return self.data[key]

    def set(self, key, value):
        self.data[key] = value
        self.save()

    def save(self):
        try:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), "utf-8")
            os.replace(tmp, self.path)
        except Exception:
            log.exception("Falha ao salvar configurações")
