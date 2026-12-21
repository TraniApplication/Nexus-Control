"""Ponte simples para notificações (tray + toast) acessível por qualquer módulo."""
_handler = None


def set_handler(cb):
    global _handler
    _handler = cb


def notify(title: str, msg: str):
    if _handler:
        _handler(title, msg)
