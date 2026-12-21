"""Teclas de atalho globais (RegisterHotKey do Windows)."""
import ctypes

from PySide6.QtCore import QAbstractNativeEventFilter

from ...core.paths import IS_WIN

MODS = {"alt": 0x1, "ctrl": 0x2, "shift": 0x4, "meta": 0x8, "win": 0x8}
NAMED = {"space": 0x20, "return": 0x0D, "enter": 0x0D, "tab": 0x09, "esc": 0x1B, "home": 0x24, "end": 0x23,
         "ins": 0x2D, "del": 0x2E, "pgup": 0x21, "pgdown": 0x22, "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28}
MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312


def parse(seq: str):
    """'Ctrl+Alt+N' -> (modificadores, código de tecla virtual). Exige Ctrl, Alt ou Win."""
    mods, vk = 0, None
    for part in [p.strip() for p in seq.split("+") if p.strip()]:
        low = part.lower()
        if low in MODS:
            mods |= MODS[low]
        elif low in NAMED:
            vk = NAMED[low]
        elif len(part) == 1 and part.isascii() and part.isalnum():
            vk = ord(part.upper())
        elif low.startswith("f") and low[1:].isdigit() and 1 <= int(low[1:]) <= 24:
            vk = 0x70 + int(low[1:]) - 1
        else:
            raise ValueError(f"Tecla não suportada: {part}")
    if vk is None:
        raise ValueError("Informe uma tecla além dos modificadores.")
    if not mods & (0x1 | 0x2 | 0x8):
        raise ValueError("Use ao menos Ctrl, Alt ou Win na combinação.")
    return mods, vk


class HotkeyManager(QAbstractNativeEventFilter):
    def __init__(self, store, on_trigger):
        super().__init__()
        self.store, self.on_trigger, self.ids = store, on_trigger, {}

    def clear(self):
        if IS_WIN:
            for hk in self.ids:
                ctypes.windll.user32.UnregisterHotKey(None, hk)
        self.ids = {}

    def reload(self):
        """Registra todos os atalhos; devolve lista de textos com falhas."""
        self.clear()
        fails = []
        if not IS_WIN:
            return fails
        for r in self.store.all():
            if not r["hotkey"]:
                continue
            try:
                mods, vk = parse(r["hotkey"])
            except ValueError as e:
                fails.append(f"{r['name']}: {e}")
                continue
            hk = 0x1000 + r["id"]
            if ctypes.windll.user32.RegisterHotKey(None, hk, mods | MOD_NOREPEAT, vk):
                self.ids[hk] = r["id"]
            else:
                fails.append(f"{r['name']} ({r['hotkey']}) já está em uso por outro programa")
        return fails

    def nativeEventFilter(self, event_type, message):
        if IS_WIN and bytes(event_type) == b"windows_generic_MSG":
            from ctypes import wintypes
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == WM_HOTKEY and msg.wParam in self.ids:
                self.on_trigger(self.ids[msg.wParam])
                return True, 0
        return False, 0
